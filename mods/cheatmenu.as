// Mod menu - F8. Classic dark settings UI: sidebar, search, grouped rows.
_global.CheatMenu = {};
CheatMenu.lockMoney = false;
// ---- the menu remembers its own switches between sessions (SharedObject "modsdk_menu")
CheatMenu.pget = function (k, d) {
    var so = SharedObject.getLocal("modsdk_menu");
    var v = so.data[k];
    if (v == undefined) { return d; }
    return v;
};
CheatMenu.pset = function (k, v) {
    var so = SharedObject.getLocal("modsdk_menu");
    so.data[k] = v;
    so.flush();
};
// applied when the game starts (the menu window itself is only built the first time F8 is pressed)
CheatMenu.applyPrefs = function () {
    CheatMenu.lockMoney = (CheatMenu.pget("lock", 0) == 1);
    var q = CheatMenu.pget("q", -1);
    var qs = ["BEST", "HIGH", "MEDIUM", "LOW"];
    if (q >= 0) { ModAPI.setQuality(qs[q]); }
    if (CheatMenu.pget("sh", 0) == 1) { ModAPI.sharpen(true); }
    if (_global.Wide && CheatMenu.pget("wd", -1) >= 0) { Wide.on = (CheatMenu.pget("wd", 1) == 1); }
};
CheatMenu.ids = "@IDS@".split(",");
CheatMenu.amount = 100;      // x1000 (restored from the saved settings below)
CheatMenu.toastT = 0;
CheatMenu.names = ["Triche", "Funkeys", "Mondes", "Boutiques", "Actions", "Graphismes", "Ambiance", "Météo", "Confort", "Maisons", "Mods", "Journal", "Saisons", "En ligne", "Funkey Tools"];
CheatMenu.sub = ["Argent, noix de coco et objets", "Changer de Funkey en jeu", "Choisis où te téléporter", "Ouvre la boutique de n'importe quel PNJ", "Laver le Funkey", "Rendu, netteté et affichage", "Cycle jour / nuit", "Pluie, neige, orage et brouillard", "Chronomètre et raccourcis", "Plusieurs maisons (crib) par profil", "Mods chargés et raccourcis", "Derniers messages du jeu (diagnostic)", "Saisons et événements", "Serveur, amis et labo d'Angus", "Funkey Tools"];
CheatMenu.fk = "@FKG@".split(";");
CheatMenu.fkPending = [];
CheatMenu.fkQuery = "";
CheatMenu.fkPage = 0;
CheatMenu.fkView = [];
CheatMenu.fps = 0;
CheatMenu.fpsN = 0;
CheatMenu.fpsT = 0;
CheatMenu.rt = 0;

// ---- translations (mods/i18n.swf). Source strings are French; without the i18n mod the menu stays French.
CheatMenu.trList = function (a) {
    var o = [];
    var i = 0;
    while (i < a.length) { o.push(CheatMenu.tr(a[i])); i++; }
    return o;
};
CheatMenu.seNow = function () {
    if (!CheatMenu.seNowVal) { return; }
    var e = Seasons.resolve();
    if (e == 0) { CheatMenu.seNowVal.text = CheatMenu.tr("Désactivé"); }
    else { CheatMenu.seNowVal.text = CheatMenu.tr(Seasons.SCENES[e]); }
};
CheatMenu.tr = function (s) {
    if (_global.I18n) { return I18n.t(s); }
    return s;
};
CheatMenu.noMod = function (name) {
    return CheatMenu.tr("Le mod") + " « " + name + " » " + CheatMenu.tr("n'est pas chargé dans mods.txt.");
};
// stored default house names are "Maison N" (French): show them in the current language
CheatMenu.houseName = function (nm) {
    if (nm.substring(0, 7) == "Maison ") { return CheatMenu.tr("Maison ") + nm.substring(7); }
    return nm;
};
CheatMenu.purgeList = function (arr, base) {
    var out = [];
    var i = 0;
    while (i < arr.length) {
        var m = arr[i];
        var tg = m._target;
        if (m != CheatMenu.toastAnim && (tg == undefined || tg == "" || tg.indexOf(base) != 0)) { out.push(m); }
        i++;
    }
    return out;
};
// language changed: rebuild the whole window in the new language (same tab, same open / closed state)
CheatMenu.rebuild = function () {
    if (!CheatMenu.win) { return; }
    var cur = CheatMenu.cur;
    var open = CheatMenu.win.opened;
    var fv = CheatMenu.fpsBox._visible;
    var base = CheatMenu.win._target;
    ModAPI.buttons = CheatMenu.purgeList(ModAPI.buttons, base);
    ModAPI.drags = CheatMenu.purgeList(ModAPI.drags, base);
    ModAPI.captures = CheatMenu.purgeList(ModAPI.captures, base);
    ModAPI.sliders = CheatMenu.purgeList(ModAPI.sliders, base);
    ModAPI.anims = CheatMenu.purgeList(ModAPI.anims, base);
    ModAPI.modal = null;
    CheatMenu.fpsBox.removeMovieClip();
    CheatMenu.win.removeMovieClip();
    CheatMenu.win = null;
    CheatMenu.build();
    CheatMenu.updateModList();
    CheatMenu.fpsBox._visible = fv;
    CheatMenu.tab(cur);
    if (!open) { CheatMenu.win.hide(); }
};
CheatMenu.toast = function (msg, col) {
    CheatMenu.toastTf.text = msg;
    CheatMenu.toastTf.textColor = col;
    CheatMenu.toastBox._alpha = 100;
    CheatMenu.toastT = 150;
};
// a profile is loaded once User.data_xml exists (the User object itself exists from the title screen)
CheatMenu.hasUser = function () {
    var u = _level0.User;
    if (!u) { return false; }
    if (!u.data_xml) { return false; }
    return true;
};
CheatMenu.refresh = function () {
    if (!CheatMenu.win) { return; }
    CheatMenu.onRefresh();
    CheatMenu.footDot.clear();
    if (CheatMenu.hasUser()) {
        UI.dot(CheatMenu.footDot, 13, 24, 4, UI.C.ok, 100);
        CheatMenu.footT.text = CheatMenu.tr("Profil actif");
        CheatMenu.footS.text = UI.fmt(ModAPI.getMoney()) + CheatMenu.tr(" pièces");
    } else {
        UI.dot(CheatMenu.footDot, 13, 24, 4, UI.C.muted, 100);
        CheatMenu.footT.text = CheatMenu.tr("Aucun profil");
        CheatMenu.footS.text = CheatMenu.tr("F8 : ouvrir / fermer");
    }
    if (!CheatMenu.hasUser()) {
        CheatMenu.dirtVal.text = "-";
        CheatMenu.moneyVal.text = CheatMenu.tr("aucun profil");
        CheatMenu.cocoVal.text = CheatMenu.tr("aucun profil");
        return;
    }
    CheatMenu.dirtVal.text = _level0.User.getDirtLevel() + " / 5";
    CheatMenu.moneyVal.text = UI.fmt(ModAPI.getMoney());
    CheatMenu.cocoVal.text = UI.fmt(ModAPI.getCoconuts());
};
CheatMenu.tab = function (i) {
    var k = 0;
    while (k < CheatMenu.pages.length) {
        CheatMenu.pages[k]._visible = (k == i);
        CheatMenu.tabs[k].active = (k == i);
        CheatMenu.tabs[k].dirty = true;
        k++;
    }
    CheatMenu.crumb.text = CheatMenu.tr("Mod Menu   ›   ") + CheatMenu.tr(CheatMenu.names[i]);
    CheatMenu.pageTitle.text = CheatMenu.tr(CheatMenu.sub[i]);
    if (i == 11) { CheatMenu.logDirty = true; }
    CheatMenu.cur = i;
    if (i == 9) { CheatMenu.crRefresh(); }
};
CheatMenu.find = function (q) {
    q = q.toLowerCase();
    if (CheatMenu.cur == 1) {
        CheatMenu.fkQuery = q;
        CheatMenu.fkPage = 0;
        CheatMenu.fkRefresh();
        return;
    }
    if (CheatMenu.cur == 3) {
        CheatMenu.shopQuery = q;
        CheatMenu.shopPage = 0;
        CheatMenu.shopRefresh();
        return;
    }
    if (q == "") { return; }
    var k = 0;
    while (k < CheatMenu.pages.length) {
        var rows = CheatMenu.rows[k];
        var j = 0;
        while (j < rows.length) {
            if (rows[j].keys.indexOf(q) >= 0) { CheatMenu.tab(k); return; }
            j++;
        }
        k++;
    }
    CheatMenu.fkQuery = q;
    CheatMenu.fkPage = 0;
    CheatMenu.fkRefresh();
    if (CheatMenu.fkView.length > 0 && CheatMenu.fkView.length < CheatMenu.fk.length) { CheatMenu.tab(1); }
};


// ---- shops (NPC marts): any mart from marts.rdf can be opened from anywhere
CheatMenu.marts = "@MARTS@".split(";");
// ---- things added by packs (Studio): rows of the game data that are not in the lists above
CheatMenu.pkItems = [];
// places after the worlds: the two big halls of the game, then what packs add
CheatMenu.pkZones = [{ id: "ssl", name: "Angus Manor", sub: "Avec son ascenseur", from: "city", pic: true }, { id: "rib", name: "Royalton Industries", sub: "Le hall", from: "racer", pic: true }];
CheatMenu.pkOff = 0;
CheatMenu.pkDone = false;
CheatMenu.rowsOf = function (x) {
    if (!x) { return []; }
    return x.parentNode.childNodes;
};
CheatMenu.packs = function () {
    var dm = _level0.DataMng;
    if (CheatMenu.pkDone || !dm || !dm.getZoneData("city") || !dm.getFunkeyData("FFFFFFF0")) { return; }
    CheatMenu.pkDone = true;
    var c = CheatMenu.rowsOf(dm.getFunkeyData("FFFFFFF0").xmlData);
    var i = c.length - 1;
    // yours come first in the list
    while (i >= 0) {
        var a = c[i].attributes;
        if (a.mod) {
            var s = ["", "", ""];
            var r = Number(a.rarity);
            s[r] = a.id;
            // the colours of one Funkey share a card
            var old = CheatMenu.fk[0].split("|");
            if (old[0] == a.name && CheatMenu.fkMod == a.mod && old[2 + r] == "") { old[2 + r] = a.id; CheatMenu.fk[0] = old.join("|"); }
            else { CheatMenu.fk.unshift(a.name + "||" + s.join("|")); }
            CheatMenu.fkMod = a.mod;
        }
        i--;
    }
    c = CheatMenu.rowsOf(dm.getItemData("1a").xmlData);
    i = c.length - 1;
    while (i >= 0) {
        if (c[i].attributes.mod) { CheatMenu.pkItems.push(c[i].attributes.id); }
        i--;
    }
    c = CheatMenu.rowsOf(dm.getMartData("1").xmlData);
    i = 0;
    while (i < c.length) {
        var m = c[i].attributes;
        if (m.mod) {
            var nm = dm.getMessageData("mart_" + m.id).xmlData.attributes.txt;
            if (!nm) { nm = "Pack"; }
            CheatMenu.marts.unshift(m.id + "|" + nm + "|" + m.url + "|coins|" + m["show-items"]);
        }
        i++;
    }
    var known = ",city,lava,underwater,space,island,racer,stand,rib,night,day,realm,ssl,green,testzone,ashen,";
    c = CheatMenu.rowsOf(dm.getZoneData("city")._xData);
    i = 0;
    while (i < c.length) {
        var z = c[i].attributes;
        if (z.id && known.indexOf("," + z.id + ",") < 0) { var old = (z.id == "city07");
            CheatMenu.pkZones.splice(1, 0, { id: z.id, name: old ? "Funkeystown" : z.name, sub: old ? "Comme en 2007" : "", pic: old }); }
        i++;
    }
};
CheatMenu.pkGive = function () {
    if (!CheatMenu.hasUser()) { CheatMenu.toast(CheatMenu.tr("Aucun profil chargé"), UI.C.bad); return; }
    ModAPI.giveItems(CheatMenu.pkItems);
    var menu = ModAPI.child(_level0.User.data_xml, "menu");
    var c = ModAPI.child(menu, "items").childNodes;
    var ids = "," + CheatMenu.pkItems.join(",") + ",";
    var i = 0;
    while (i < c.length) {
        var a = c[i].attributes;
        if (ids.indexOf("," + a.id + ",") >= 0 && Number(a.total) < 5) { a.total = "5"; }
        i++;
    }
    ModAPI.saveProfile();
    CheatMenu.toast(CheatMenu.pkItems.length + CheatMenu.tr(" objets ajoutés"), UI.C.ok);
};
// ---- the real USB hub (launcher/hub.py, _global.FKHub)
CheatMenu.hubRefresh = function () {
    if (!CheatMenu.hubSub) { return; }
    var h = _global.FKHub;
    var s = CheatMenu.tr("Aucun portail branché");
    if (h.state == "driver") { s = CheatMenu.tr("Portail trouvé, pilote à installer (voir docs/HUB.md)"); }
    if (h.state == "denied") { s = CheatMenu.tr("Portail déjà utilisé par un autre programme"); }
    var toy = false;
    if (h.state == "on") {
        s = CheatMenu.tr("Portail prêt : pose un Funkey dessus");
        if (h.toy != "") {
            toy = true;
            var f = _level0.DataMng.getFunkeyData(h.id);
            s = CheatMenu.tr("Sur le portail : ") + (f ? f.name : CheatMenu.tr("jouet inconnu")) + "  (" + h.toy + ")";
        }
    }
    CheatMenu.hubSub.text = s;
    CheatMenu.hubLink._visible = toy && !h.linked;
    CheatMenu.hubFree._visible = toy && h.linked;
};
ModAPI.on("hub", function () { CheatMenu.hubRefresh(); });
ModAPI.on("hubunknown", function () { CheatMenu.toast(CheatMenu.tr("Ce jouet n'est pas dans le jeu : associe-le à un Funkey (F8, Actions)"), UI.C.bad); });
// two more cards on the page of the worlds
CheatMenu.pkWorlds = function () {
    var k = 0;
    while (k < 2) {
        var c = CheatMenu.pkCards[k];
        var z = CheatMenu.pkZones[CheatMenu.pkOff + k];
        c.btn._visible = (z != undefined);
        c.name.text = z ? z.name : "";
        c.sub.text = z ? CheatMenu.tr(z.sub ? z.sub : "Ajouté") : "";
        c.name._y = c.y + (z.pic ? 64 : 34);
        if (c.ph.id != z.id) {
            c.ph.id = z.id;
            c.ph.createEmptyMovieClip("pic", 1);
            var i = CheatMenu.zPending.length - 1;
            while (i >= 0) { if (CheatMenu.zPending[i] == c.ph) { CheatMenu.zPending.splice(i, 1); } i--; }
            var raw = c.ph.createEmptyMovieClip("raw", 2);
            raw._visible = false;
            if (z.pic) { raw.loadMovie("mods/icons/world_" + z.id + ".png"); CheatMenu.zPending.push(c.ph); }
        }
        CheatMenu.zIds[13 + k] = z.id;
        CheatMenu.zNames[13 + k] = z.name;
        k++;
    }
    CheatMenu.pkMore._visible = CheatMenu.pkZones.length > 2;
};
CheatMenu.shopQuery = "";
CheatMenu.shopPage = 0;
CheatMenu.shopView = [];
CheatMenu.shopRows = [];
CheatMenu.shopRefresh = function () {
    var q = CheatMenu.shopQuery;
    CheatMenu.shopView = [];
    var i = 0;
    while (i < CheatMenu.marts.length) {
        var f = CheatMenu.marts[i].split("|");
        if (q == "" || f[1].toLowerCase().indexOf(q) >= 0 || f[0] == q) { CheatMenu.shopView.push(i); }
        i++;
    }
    var pages = Math.max(1, Math.ceil(CheatMenu.shopView.length / 8));
    if (CheatMenu.shopPage >= pages) { CheatMenu.shopPage = pages - 1; }
    if (CheatMenu.shopPage < 0) { CheatMenu.shopPage = 0; }
    var s = 0;
    while (s < 8) {
        var r = CheatMenu.shopRows[s];
        var vi = CheatMenu.shopPage * 8 + s;
        var on = vi < CheatMenu.shopView.length;
        r._visible = on;
        if (on) {
            var g = CheatMenu.marts[CheatMenu.shopView[vi]].split("|");
            r.title.text = g[1];
            var cur = CheatMenu.tr("pièces");
            if (g[3] == "coconuts") { cur = "noix de coco"; }
            r.sub.text = CheatMenu.tr("Boutique ") + g[0] + "  -  " + g[4] + CheatMenu.tr(" objets  -  ") + cur;
            r.mart = g[0];
            r.url = g[2];
            r.mega = (g[1].indexOf("Mega") >= 0);
        }
        s++;
    }
    CheatMenu.shopPageTf.text = "Page " + (CheatMenu.shopPage + 1) + " / " + pages + "    (" + CheatMenu.shopView.length + CheatMenu.tr(" boutiques)");
};
CheatMenu.shopGo = function (d) {
    CheatMenu.shopPage += d;
    CheatMenu.shopRefresh();
};
CheatMenu.shopOpen = function (r) {
    var u = _level0.User;
    var sm = _level0.screenMng_mc;
    if (!u || !sm) { CheatMenu.toast(CheatMenu.tr("Lance une partie d'abord"), UI.C.bad); return; }
    var cm = u._DataMng.getMartData(r.mart);
    if (!cm) { CheatMenu.toast(CheatMenu.tr("Boutique introuvable"), UI.C.bad); return; }
    var x = cm.xmlData;
    var acc = null;
    var k = 0;
    while (k < x.childNodes.length) {
        if (x.childNodes[k].nodeName == "access") { acc = x.childNodes[k]; }
        k++;
    }
    var zid = "city";
    var zs = sm.getScreenByType("zone");
    if (zs && zs.oParams && zs.oParams.id) { zid = zs.oParams.id; }
    if (r.url == "") { sm.openCarMart(r.mart, x, acc, zid); }
    else { sm.openStore(r.mart, x, acc, zid, r.mega); }
    CheatMenu.toast(CheatMenu.tr("Boutique ouverte : ") + r.title.text, UI.C.ok);
};

// right-aligned control helpers
CheatMenu.btn = function (r, name, x, w, label, fn, kind) {
    return UI.button(r, name, x, 7, w, 28, label, fn, kind);
};

CheatMenu.zAcc = "@ZACC@".split(";");
CheatMenu.logs = [];
CheatMenu.accessList = function (z) {
    var i = 0;
    // what the game itself uses: packs add their Funkeys there
    var x = _level0.DataMng.getZoneData(z)._xData;
    if (x) {
        var c = ModAPI.child(x, "access").childNodes;
        var o = [];
        while (i < c.length) { if (c[i].attributes.id) { o.push(c[i].attributes.id); } i++; }
        return o;
    }
    while (i < CheatMenu.zAcc.length) {
        var p = CheatMenu.zAcc[i].split(":");
        if (p[0] == z) { return p[1].split(","); }
        i++;
    }
    return [];
};
CheatMenu.hasAccess = function (z, id) {
    var l = CheatMenu.accessList(z);
    var i = 0;
    while (i < l.length) { if (l[i] == id) { return true; } i++; }
    return false;
};
// close the open zone screen and open it again (the game ignores openNewScreen while a zone screen exists)
CheatMenu.reloadZone = function (params) {
    var sm = _level0.screenMng_mc;
    var cur = sm.getScreenByType("zone");
    if (cur) {
        if (!params) { params = cur.oParams; }
        CheatMenu.hallWait = null;
        var h = sm.getScreenByType("hall");
        if (h) { sm.closeScreen(h); }
        sm.closeScreen(cur);
    }
    if (!params) { return false; }
    sm.openNewScreen("zone", params);
    return true;
};
CheatMenu.goZone = function (z) {
    var u = _level0.User;
    var sm = _level0.screenMng_mc;
    if (!sm || !u) { CheatMenu.toast(CheatMenu.tr("Entre d'abord dans la partie"), UI.C.bad); return; }
    var cur = u.oBittyByte.id;
    if (!CheatMenu.hasAccess(z, cur)) {
        var l = CheatMenu.accessList(z);
        if (l.length > 0) { u.setBittyByte(l[0]); }
    }
    CheatMenu.reloadZone({ id: z, to: z, path: "" });
};

// Angus Manor and Royalton Industries are not worlds but halls: the game opens them on top of a world, and their exit goes back to it.
// So they open over the world where the player is: nothing else to load, and he comes back to the same place.
CheatMenu.hallWait = null;
CheatMenu.goHall = function (id, from) {
    var sm = _level0.screenMng_mc;
    var h = sm.getScreenByType("hall");
    if (h && h.oParams.id == id) { return; }
    if (h) { sm.closeScreen(h); }
    if (!sm.getScreenByType("zone")) { CheatMenu.goZone(from); }
    CheatMenu.hallWait = { id: id, n: 0 };
};
CheatMenu.hallTick = function () {
    var w = CheatMenu.hallWait;
    if (!w) { return; }
    var sm = _level0.screenMng_mc;
    var cur = sm.getScreenByType("zone");
    // visibleArea_mc is made when everything of the world has loaded (CZoneBasic.init): hiding it earlier upsets the game
    if (!cur || !cur.container.container.visibleArea_mc) { w.n = 0; return; }
    w.n++;
    if (w.n < 4 || (w.n < 75 && !cur.isVisible)) { return; }
    CheatMenu.hallWait = null;
    sm.openNewScreen("hall", { id: w.id, zoneid: cur.oParams.id, jammer: null, familiar: null });
};
CheatMenu.goWorld = function (i) {
    var id = CheatMenu.zIds[i];
    if (!CheatMenu.hasUser() || !_level0.screenMng_mc) { CheatMenu.toast(CheatMenu.tr("Entre d'abord dans la partie"), UI.C.bad); return; }
    if (id == "crib") { _level0.screenMng_mc.openNewScreen("crib"); }
    else if (id == "ssl") { CheatMenu.goHall(id, "city"); }
    else if (id == "rib") { CheatMenu.goHall(id, "racer"); }
    else { CheatMenu.goZone(id); }
    CheatMenu.toast(CheatMenu.tr("Direction : ") + CheatMenu.zNames[i], UI.C.ok);
};
CheatMenu.zCheck = function () {
    var i = CheatMenu.zPending.length - 1;
    while (i >= 0) {
        var ph = CheatMenu.zPending[i];
        var raw = ph.raw;
        var t = raw.getBytesTotal();
        if (t > 0 && raw.getBytesLoaded() >= t && raw._width > 0) {
            // twice the size it is shown at, for large windows
            var bd = new flash.display.BitmapData(156, 110, true, 0);
            var m = new flash.geom.Matrix();
            m.scale(156 / raw._width, 110 / raw._height);
            bd.draw(raw, m, null, null, null, true);
            ph.pic._xscale = 50;
            ph.pic._yscale = 50;
            ph.pic.attachBitmap(bd, 1, "auto", true);
            raw.removeMovieClip();
            CheatMenu.zPending.splice(i, 1);
        }
        i--;
    }
};
CheatMenu.fkRefresh = function () {
    var q = CheatMenu.fkQuery.toLowerCase();
    CheatMenu.fkView = [];
    var i = 0;
    while (i < CheatMenu.fk.length) {
        var f = CheatMenu.fk[i].split("|");
        if (q == "" || f[0].toLowerCase().indexOf(q) >= 0) { CheatMenu.fkView.push(i); }
        i++;
    }
    var pages = Math.max(1, Math.ceil(CheatMenu.fkView.length / 8));
    if (CheatMenu.fkPage >= pages) { CheatMenu.fkPage = pages - 1; }
    if (CheatMenu.fkPage < 0) { CheatMenu.fkPage = 0; }
    var s = 0;
    while (s < 8) {
        var c = CheatMenu.fkCards[s];
        var vi = CheatMenu.fkPage * 8 + s;
        var on = vi < CheatMenu.fkView.length;
        c.btn._visible = on;
        c.ph._visible = on;
        c.name._visible = on;
        var k = 0;
        while (k < 3) { c.pills[k]._visible = false; k++; }
        c.tok++;
        if (on) {
            var g = CheatMenu.fk[CheatMenu.fkView[vi]].split("|");
            c.name.text = g[0];
            k = 0;
            while (k < 3) { c.pills[k]._visible = (g[2 + k] != ""); k++; }
            var pic = c.ph.createEmptyMovieClip("pic", 1);
            var raw = c.ph.createEmptyMovieClip("raw", 2);
            raw._visible = false;
            if (g[1] != "") {
                raw.loadMovie("misc/codex/page" + g[1] + ".png");
                CheatMenu.fkPending.push({ card: c, tok: c.tok });
            } else if (g[2] != "") {
                // no codex page for this one: tools/fk_cards.py makes misc/codex/auto_<id>.png
                raw.loadMovie("misc/codex/auto_" + g[2] + ".png");
                var fd = _level0.DataMng.getFunkeyData(g[2]);
                CheatMenu.fkPending.push({ card: c, tok: c.tok, n: 0, swf: fd ? fd.xmlData.attributes.url : "" });
            }
        }
        s++;
    }
    CheatMenu.fkPageTf.text = "Page " + (CheatMenu.fkPage + 1) + " / " + pages + "    (" + CheatMenu.fkView.length + CheatMenu.tr(" Funkeys)");
};
// when a codex picture is loaded, draw it smoothed and small into the card
CheatMenu.fkCheck = function () {
    var i = CheatMenu.fkPending.length - 1;
    while (i >= 0) {
        var e = CheatMenu.fkPending[i];
        var raw = e.card.ph.raw;
        e.n++;
        if (e.tok != e.card.tok) { CheatMenu.fkPending.splice(i, 1); }
        else if (e.swf && !e.live && (e.n == 45 || (raw._width > 0 && raw._width < 8))) {
            // no picture at all: the Funkey himself
            e.live = true;
            raw = e.card.ph.createEmptyMovieClip("raw", 2);
            raw._visible = false;
            raw.loadMovie("funkeys/" + e.swf);
        }
        else if (e.live) {
            if (raw._width > 0 && raw._height > 0) {
                raw.stop();
                var k = 100 * Math.min(78 / raw._width, 96 / raw._height);
                raw._xscale = k;
                raw._yscale = k;
                var bb = raw.getBounds(e.card.ph);
                raw._x += 45 - (bb.xMin + bb.xMax) / 2;
                raw._y += 60 - (bb.yMin + bb.yMax) / 2;
                raw._visible = true;
                CheatMenu.fkPending.splice(i, 1);
            }
        }
        else {
            var t = raw.getBytesTotal();
            if (t > 0 && raw.getBytesLoaded() >= t && raw._width > 0) {
                var bd = new flash.display.BitmapData(90, 126, true, 0);
                var m = new flash.geom.Matrix();
                m.scale(90 / raw._width, 126 / raw._height);
                bd.draw(raw, m, null, null, null, true);
                e.card.ph.pic.attachBitmap(bd, 1, "auto", true);
                raw.removeMovieClip();
                CheatMenu.fkPending.splice(i, 1);
            }
        }
        i--;
    }
};
CheatMenu.fkGo = function (d) {
    CheatMenu.fkPage += d;
    CheatMenu.fkRefresh();
};
CheatMenu.pick = function (slot, rar) {
    var vi = CheatMenu.fkPage * 8 + slot;
    if (vi >= CheatMenu.fkView.length) { return; }
    var g = CheatMenu.fk[CheatMenu.fkView[vi]].split("|");
    var id = g[2 + rar];
    if (id == "") { return; }
    ModAPI.setFunkey(id);
    var lab = ["", CheatMenu.tr("  (rare)"), CheatMenu.tr("  (très rare)")];
    CheatMenu.fkCur.text = CheatMenu.tr("Funkey actuel : ") + g[0] + lab[rar];
    CheatMenu.toast(CheatMenu.tr("Funkey : ") + g[0] + lab[rar], UI.C.ok);
};

CheatMenu.build = function () {
    var win = UI.window(ModAPI.top, "cheatwin", 50, 20, 700, 550, 190);
    CheatMenu.win = win;
    CheatMenu.packs();
    win.place();
    var sd = win.side;
    var c = win.content;

    // ---- sidebar: title + nav
    var lg = ModAPI.newClip(sd, "logo", 16, 14);
    UI.fill(lg, 0, 0, 40, 40, 12, UI.C.accent, 100);
    UI.stroke(lg, 0, 0, 40, 40, 12, 1, UI.C.accent2, 100);
    lg.filters = [new flash.filters.GlowFilter(UI.C.accent, 0.55, 14, 14, 1.4, 2)];
    var lgi = ModAPI.newClip(lg, "ub", 5, 5);
    lgi._xscale = 50;
    lgi._yscale = 50;
    lgi.createEmptyMovieClip("raw", 1).loadMovie("mods/icons/ub_logo.png");
    UI.label(sd, "ttl", 64, 15, 120, "FunkeyReborn", 14, UI.C.text, true, "left");
    UI.label(sd, "ver", 64, 33, 120, CheatMenu.tr("Mod Menu") + "  ·  SDK 1.1", 10, UI.C.muted, false, "left");
    var hl = ModAPI.newClip(sd, "hl", 0, 62);
    hl.beginGradientFill("linear", [UI.C.accent, UI.C.accent, UI.C.side], [0, 70, 0], [0, 110, 255], { matrixType: "box", x: 0, y: 0, w: 190, h: 1, r: 0 });
    hl.moveTo(0, 0);
    hl.lineTo(190, 0);
    hl.lineTo(190, 1);
    hl.lineTo(0, 1);
    hl.endFill();
    UI.label(sd, "nav", 20, 76, 150, CheatMenu.tr("MENU"), 10, UI.C.muted, true, "left");
    CheatMenu.tabs = [];
    CheatMenu.pages = [];
    CheatMenu.rows = [[], [], [], [], [], [], [], [], [], [], [], [], [], [], []];
    var icons = ["coin", "bolt", "arrow", "box", "nut", "monitor", "sun", "swap", "check", "box", "gear", "search", "sun", "globe", "note"];
    var i = 0;
    while (i < 15) {
        var t = UI.button(sd, "tab" + i, 10, 93 + i * 26, 170, 25, CheatMenu.tr(CheatMenu.names[i]), function () { CheatMenu.tab(this.index); }, "tab");
        t.index = i;
        t.icon = icons[i];
        t.dirty = true;
        CheatMenu.tabs.push(t);
        CheatMenu.pages.push(ModAPI.newClip(c, "page" + i, 24, 92));
        i++;
    }
    var ft = ModAPI.newClip(sd, "foot", 12, 490);
    UI.fill(ft, 0, 0, 166, 48, 10, UI.C.card, 100);
    UI.stroke(ft, 0, 0, 166, 48, 10, 1, UI.C.line, 100);
    CheatMenu.footDot = ModAPI.newClip(ft, "dot", 0, 0);
    CheatMenu.footT = UI.label(ft, "ft", 26, 6, 136, CheatMenu.tr("Aucun profil"), 11, UI.C.text, true, "left");
    CheatMenu.footS = UI.label(ft, "fs", 26, 24, 136, CheatMenu.tr("F8 : ouvrir / fermer"), 10, UI.C.muted, false, "left");

    // ---- top bar: breadcrumb + search
    CheatMenu.crumb = UI.label(c, "crumb", 24, 18, 220, "", 12, UI.C.muted, false, "left");
    var sw = 210;
    if (_global.I18n) { sw = 128; }
    UI.search(c, "search", 240, 14, sw, 30, CheatMenu.tr("Rechercher..."), function (q) { CheatMenu.find(q); });
    if (_global.I18n) {
        var lb = UI.button(c, "lang", 376, 14, 50, 30, I18n.code(), function () { I18n.next(); }, "secondary");
        lb.dirty = true;
    }
    var ttl = UI.label(c, "pt", 24, 48, 440, "", 18, UI.C.text, true, "left");
    CheatMenu.pageTitle = ttl;
    var ul = ModAPI.newClip(c, "ul", 24, 77);
    UI.fill(ul, 0, 0, 26, 3, 1.5, UI.C.accent, 100);

    // ---- toast (bottom)
    var tb = ModAPI.newClip(c, "toast", 24, 506);
    UI.fill(tb, 0, 0, 462, 28, 9, UI.C.field, 100);
    CheatMenu.toastBox = tb;
    CheatMenu.toastTf = UI.label(tb, "tt", 12, 3, 440, CheatMenu.tr("Prêt"), 12, UI.C.muted, false, "left");
    tb._alpha = 55;
    CheatMenu.toastAnim = {};
    CheatMenu.toastAnim.tick = function () {
        if (CheatMenu.toastT > 0) { CheatMenu.toastT--; }
        else if (CheatMenu.toastBox._alpha > 55) { CheatMenu.toastBox._alpha -= 4; }
    };
    ModAPI.anims.push(CheatMenu.toastAnim);

    // ================= page 0 : TRICHE =================
    var p = CheatMenu.pages[0];
    var R = CheatMenu.rows[0];
    var g = UI.group(p, "g1", 0, 0, 462, CheatMenu.tr("ARGENT"));
    var r = g.row(CheatMenu.tr("Argent"), CheatMenu.tr("Solde actuel du profil"), "argent money balance");
    CheatMenu.moneyVal = UI.label(r, "v", 262, 9, 186, "0", 15, UI.C.accent2, true, "right");
    R.push(r);
    r = g.row(CheatMenu.tr("Montant"), CheatMenu.tr("Valeur utilisée par les boutons (en milliers)"), "montant slider");
    CheatMenu.amtVal = UI.label(r, "av", 398, 9, 50, UI.fmt(CheatMenu.amount * 1000), 12, UI.C.text, true, "right");
    UI.slider(r, "sl", 250, 21, 130, 0, 999, 1, CheatMenu.amount, function (v) { CheatMenu.amount = v; CheatMenu.pset("amt", v); CheatMenu.amtVal.text = UI.fmt(v * 1000); });
    CheatMenu.amtVal._x = 345; CheatMenu.amtVal._width = 103;
    R.push(r);
    r = g.row(CheatMenu.tr("Actions"), "", "definir ajouter max");
    CheatMenu.btn(r, "set", 188, 82, CheatMenu.tr("Définir"), function () { ModAPI.setMoney(CheatMenu.amount * 1000); CheatMenu.refresh(); CheatMenu.toast(CheatMenu.tr("Argent défini"), UI.C.ok); }, "secondary");
    CheatMenu.btn(r, "add", 276, 82, CheatMenu.tr("+ Ajouter"), function () { ModAPI.addMoney(CheatMenu.amount * 1000); CheatMenu.refresh(); CheatMenu.toast(CheatMenu.tr("Argent ajouté"), UI.C.ok); }, "secondary");
    CheatMenu.btn(r, "max", 364, 84, CheatMenu.tr("Maximum"), function () { ModAPI.setMoney(999999); CheatMenu.refresh(); CheatMenu.toast(CheatMenu.tr("Argent au maximum"), UI.C.ok); }, "primary");
    R.push(r);
    r = g.row(CheatMenu.tr("Verrouiller le solde"), CheatMenu.tr("Remet 999 999 si le jeu le modifie"), "verrouiller lock");
    UI.toggle(r, "lk", 410, 11, CheatMenu.lockMoney, function (on) {
        CheatMenu.lockMoney = on;
        CheatMenu.pset("lock", on ? 1 : 0);
        if (on) { ModAPI.setMoney(999999); CheatMenu.refresh(); }
        CheatMenu.toast(on ? CheatMenu.tr("Solde verrouillé") : CheatMenu.tr("Solde déverrouillé"), on ? UI.C.ok : UI.C.muted);
    });
    R.push(r);
    g.finish();

    var g2 = UI.group(p, "g2", 0, 208, 462, CheatMenu.tr("NOIX DE COCO"));
    r = g2.row(CheatMenu.tr("Noix de coco"), CheatMenu.tr("Solde actuel"), "noix coconuts");
    CheatMenu.cocoVal = UI.label(r, "v", 262, 9, 186, "0", 15, UI.C.accent2, true, "right");
    R.push(r);
    r = g2.row(CheatMenu.tr("Actions"), CheatMenu.tr("Utilise le même montant"), "noix");
    CheatMenu.btn(r, "set", 276, 82, CheatMenu.tr("Définir"), function () { ModAPI.setCoconuts(CheatMenu.amount * 1000); CheatMenu.refresh(); CheatMenu.toast(CheatMenu.tr("Noix de coco définies"), UI.C.ok); }, "secondary");
    CheatMenu.btn(r, "add", 364, 84, CheatMenu.tr("+ Ajouter"), function () { ModAPI.setCoconuts(ModAPI.getCoconuts() + CheatMenu.amount * 1000); CheatMenu.refresh(); CheatMenu.toast(CheatMenu.tr("Noix de coco ajoutées"), UI.C.ok); }, "secondary");
    R.push(r);
    g2.finish();

    var g3 = UI.group(p, "g3", 0, 332, 462, CheatMenu.tr("OBJETS"));
    r = g3.row(CheatMenu.tr("Débloquer tous les objets"), CheatMenu.tr("Visibles après reconnexion au profil"), "objets items unlock");
    CheatMenu.btn(r, "all", 262, 84, CheatMenu.tr("Débloquer"), function () {
        var n = ModAPI.giveItems(CheatMenu.ids);
        ModAPI.saveProfile();
        CheatMenu.toast(n + CheatMenu.tr(" objets ajoutés"), UI.C.ok);
    }, "primary");
    CheatMenu.btn(r, "save", 354, 94, CheatMenu.tr("Sauvegarder"), function () { ModAPI.saveProfile(); CheatMenu.toast(CheatMenu.tr("Profil sauvegardé"), UI.C.ok); }, "secondary");
    R.push(r);
    g3.finish();

    // ================= page 1 : FUNKEYS =================
    p = CheatMenu.pages[1];
    R = CheatMenu.rows[1];
    CheatMenu.fkCur = UI.label(p, "cur", 2, 0, 460, CheatMenu.tr("Funkey actuel : (aucun choisi)"), 12, UI.C.muted, false, "left");
    CheatMenu.fkCards = [];
    var q = 0;
    while (q < 8) {
        var cx = (q % 4) * 117;
        var cy = 22 + Math.floor(q / 4) * 176;
        var card = {};
        card.btn = UI.button(p, "c" + q, cx, cy, 110, 152, "", function () { CheatMenu.pick(this.slot, 0); }, "secondary");
        card.btn.slot = q;
        card.ph = ModAPI.newClip(p, "ph" + q, cx + 10, cy + 6);
        card.name = UI.label(p, "n" + q, cx, cy + 130, 110, "", 12, UI.C.text, true, "center");
        card.tok = 0;
        card.pills = [];
        var pr = 0;
        var pl = ["N", "R", "TR"];
        while (pr < 3) {
            var pb = UI.button(p, "p" + q + "_" + pr, cx + pr * 36, cy + 156, 32, 20, pl[pr], function () { CheatMenu.pick(this.slot, this.rar); }, "secondary");
            pb.slot = q;
            pb.rar = pr;
            card.pills.push(pb);
            pr++;
        }
        CheatMenu.fkCards.push(card);
        q++;
    }
    UI.button(p, "prev", 0, 380, 110, 28, CheatMenu.tr("‹ Précédent"), function () { CheatMenu.fkGo(-1); }, "ghost");
    UI.button(p, "next", 352, 380, 110, 28, CheatMenu.tr("Suivant ›"), function () { CheatMenu.fkGo(1); }, "ghost");
    CheatMenu.fkPageTf = UI.label(p, "pg", 120, 383, 222, "", 12, UI.C.muted, false, "center");
    r = ModAPI.newClip(p, "kw", 0, 0);
    r.keys = "funkey funkeys personnage character";
    R.push(r);
    CheatMenu.fkRefresh();

    // ================= page 2 : MONDES =================
    p = CheatMenu.pages[2];
    R = CheatMenu.rows[2];
    CheatMenu.zIds = ["city", "lava", "underwater", "space", "island", "racer", "night", "day", "realm", "green", "crib", "testzone", "ashen"];
    CheatMenu.zNames = [CheatMenu.tr("Funkeystown"), "Magma Gorge", "Kelpy Basin", "Laputta Station", "Funkiki Island", "Royalton Racing", "Nightmare Rift", "Daydream Oasis", "Hidden Realm", "Paradox Green", CheatMenu.tr("Crib"), CheatMenu.tr("Funky Park"), "Ashen Hollow"];
    CheatMenu.zSubs = [CheatMenu.tr("La ville"), CheatMenu.tr("Volcan"), CheatMenu.tr("Sous l'eau"), CheatMenu.tr("Espace"), CheatMenu.tr("Île tropicale"), CheatMenu.tr("Course"), CheatMenu.tr("Nuit"), CheatMenu.tr("Jour"), CheatMenu.tr("Royaume caché"), CheatMenu.tr("Verdure"), CheatMenu.tr("Ta maison"), CheatMenu.tr("Parc d'attractions"), CheatMenu.tr("Cendres")];
    CheatMenu.zCards = [];
    CheatMenu.zPending = [];
    UI.label(p, "zh", 2, 0, 460, CheatMenu.tr("Clique sur un monde pour t'y téléporter"), 12, UI.C.muted, false, "left");
    var wq = 0;
    while (wq < 13) {
        var wx = (wq % 5) * 93;
        var wy = 22 + Math.floor(wq / 5) * 124;
        var wb = UI.button(p, "w" + wq, wx, wy, 88, 114, "", function () { CheatMenu.goWorld(this.idx); }, "secondary");
        wb.idx = wq;
        var wph = ModAPI.newClip(p, "wph" + wq, wx + 5, wy + 5);
        wph.createEmptyMovieClip("pic", 1);
        var wraw = wph.createEmptyMovieClip("raw", 2);
        wraw._visible = false;
        wraw.loadMovie("mods/icons/world_" + CheatMenu.zIds[wq] + ".png");
        CheatMenu.zPending.push(wph);
        UI.label(p, "wn" + wq, wx, wy + 64, 88, CheatMenu.zNames[wq], 10, UI.C.text, true, "center");
        UI.label(p, "ws" + wq, wx, wy + 82, 88, CheatMenu.zSubs[wq], 9, UI.C.muted, false, "center");
        wq++;
    }
    r = ModAPI.newClip(p, "kw", 0, 0);
    // worlds made with the level editor
    CheatMenu.pkCards = [];
    while (wq < 15) {
        wx = (wq % 5) * 93;
        wy = 22 + Math.floor(wq / 5) * 124;
        var pc = {};
        pc.btn = UI.button(p, "w" + wq, wx, wy, 88, 114, "", function () { CheatMenu.goWorld(this.idx); }, "secondary");
        pc.btn.idx = wq;
        pc.y = wy;
        pc.ph = ModAPI.newClip(p, "wph" + wq, wx + 5, wy + 5);
        pc.name = UI.label(p, "wn" + wq, wx, wy + 34, 88, "", 10, UI.C.text, true, "center");
        pc.sub = UI.label(p, "ws" + wq, wx, wy + 82, 88, "", 9, UI.C.muted, false, "center");
        CheatMenu.pkCards.push(pc);
        wq++;
    }
    CheatMenu.pkMore = UI.button(p, "more", 352, -8, 110, 24, CheatMenu.tr("Suivant ›"), function () {
        CheatMenu.pkOff += 2;
        if (CheatMenu.pkOff >= CheatMenu.pkZones.length) { CheatMenu.pkOff = 0; }
        CheatMenu.pkWorlds();
    }, "ghost");
    CheatMenu.pkWorlds();
    r.keys = "monde zone world lava space island night day realm city crib maison teleport angus manor manoir hall royalton";
    R.push(r);

    // ================= page 3 : BOUTIQUES =================
    p = CheatMenu.pages[3];
    R = CheatMenu.rows[3];
    var sg = UI.group(p, "sg", 0, 0, 462, CheatMenu.tr("TOUTES LES BOUTIQUES"));
    CheatMenu.shopRows = [];
    var sq = 0;
    while (sq < 8) {
        r = sg.row(" ", " ", "boutique shop magasin pnj acheter");
        var ob = UI.button(r, "o", 352, 7, 96, 28, CheatMenu.tr("Ouvrir"), function () { CheatMenu.shopOpen(this._parent); }, "primary");
        CheatMenu.shopRows.push(r);
        R.push(r);
        sq++;
    }
    sg.finish();
    UI.button(p, "prev", 0, 380, 110, 28, CheatMenu.tr("‹ Précédent"), function () { CheatMenu.shopGo(-1); }, "ghost");
    UI.button(p, "next", 352, 380, 110, 28, CheatMenu.tr("Suivant ›"), function () { CheatMenu.shopGo(1); }, "ghost");
    CheatMenu.shopPageTf = UI.label(p, "pg", 120, 383, 222, "", 12, UI.C.muted, false, "center");
    CheatMenu.shopRefresh();

    // ================= page 4 : ACTIONS =================
    p = CheatMenu.pages[4];
    R = CheatMenu.rows[4];
    var a1 = UI.group(p, "a1", 0, 0, 462, CheatMenu.tr("ENTRETIEN DU FUNKEY"));
    r = a1.row(CheatMenu.tr("Saleté"), CheatMenu.tr("Niveau actuel (0 = propre, 5 = très sale)"), "salete dirt level");
    CheatMenu.dirtVal = UI.label(r, "v", 262, 9, 186, "-", 15, UI.C.accent2, true, "right");
    R.push(r);
    r = a1.row(CheatMenu.tr("Laver le Funkey"), CheatMenu.tr("Remet la saleté à zéro"), "laver nettoyer wash clean");
    CheatMenu.btn(r, "w", 340, 108, CheatMenu.tr("Laver"), function () {
        if (!CheatMenu.hasUser()) { CheatMenu.toast(CheatMenu.tr("Aucun profil chargé"), UI.C.bad); return; }
        _level0.User.setDirtLevel(0);
        _level0.User.forceSaveProfile();
        CheatMenu.refresh();
        CheatMenu.toast(CheatMenu.tr("Funkey lavé"), UI.C.ok);
    }, "primary");
    R.push(r);
    r = a1.row(CheatMenu.tr("Le salir"), CheatMenu.tr("Niveau de saleté au maximum"), "salir sale dirty");
    CheatMenu.btn(r, "d", 340, 108, CheatMenu.tr("Salir"), function () {
        if (!CheatMenu.hasUser()) { CheatMenu.toast(CheatMenu.tr("Aucun profil chargé"), UI.C.bad); return; }
        _level0.User.setDirtLevel(5);
        CheatMenu.refresh();
        CheatMenu.toast(CheatMenu.tr("Funkey sali"), UI.C.muted);
    }, "secondary");
    R.push(r);
    a1.finish();
    var a3 = UI.group(p, "a3", 0, 190, 462, CheatMenu.tr("PORTAIL USB"));
    r = a3.row(CheatMenu.tr("Ton vrai portail"), " ", "portail usb hub jouet toy figurine");
    CheatMenu.hubSub = r.sub;
    R.push(r);
    r = a3.row(CheatMenu.tr("Associer le jouet"), CheatMenu.tr("Le jouet posé devient ton Funkey actuel"), "associer link jouet funkey");
    CheatMenu.hubLink = CheatMenu.btn(r, "hl", 340, 108, CheatMenu.tr("Associer"), function () {
        FKHub.link(_level0.User.oBittyByte.id);
        CheatMenu.toast(CheatMenu.tr("Jouet associé à : ") + _level0.User.oBittyByte.name, UI.C.ok);
    }, "primary");
    CheatMenu.hubFree = CheatMenu.btn(r, "hf", 340, 108, CheatMenu.tr("Annuler"), function () {
        FKHub.link("");
        CheatMenu.toast(CheatMenu.tr("Le jouet redevient lui-même"), UI.C.ok);
    }, "secondary");
    R.push(r);
    a3.finish();
    CheatMenu.hubRefresh();
    if (CheatMenu.pkItems.length > 0) {
        var a2 = UI.group(p, "a2", 0, 316, 462, "PACKS");
        r = a2.row(CheatMenu.tr("Objets de tes packs"), CheatMenu.pkItems.length + CheatMenu.tr(" objets, visibles après reconnexion au profil"), "pack objets items studio");
        CheatMenu.btn(r, "pk", 340, 108, CheatMenu.tr("Recevoir"), function () { CheatMenu.pkGive(); }, "primary");
        R.push(r);
        a2.finish();
    }

    // ================= page 5 : GRAPHISMES =================
    p = CheatMenu.pages[5];
    R = CheatMenu.rows[5];
    var h = UI.group(p, "h1", 0, 0, 462, CheatMenu.tr("RENDU"));
    r = h.row(CheatMenu.tr("Qualité"), CheatMenu.tr("BEST lisse images et bords"), "qualite quality rendu");
    CheatMenu.qs = ["BEST", "HIGH", "MEDIUM", "LOW"];
    CheatMenu.ddQ = UI.dropdown(r, "dq", 328, 7, 120, 28, CheatMenu.qs, CheatMenu.pget("q", 1), function (i) { CheatMenu.pset("q", i); ModAPI.setQuality(CheatMenu.qs[i]); CheatMenu.toast(CheatMenu.tr("Qualité : ") + CheatMenu.qs[i], UI.C.ok); });
    R.push(r);
    r = h.row(CheatMenu.tr("Netteté"), CheatMenu.tr("Filtre de netteté (lourd pour le processeur)"), "nettete sharpen");
    UI.toggle(r, "sh", 410, 11, CheatMenu.pget("sh", 0) == 1, function (on) { CheatMenu.pset("sh", on ? 1 : 0); ModAPI.sharpen(on); CheatMenu.toast(on ? CheatMenu.tr("Netteté activée") : CheatMenu.tr("Netteté désactivée"), on ? UI.C.ok : UI.C.muted); });
    R.push(r);
    r = h.row(CheatMenu.tr("HUD sur les bords"), CheatMenu.tr("Écarte la barre du jeu aux côtés de la fenêtre"), "hud bords elargi widescreen cadre");
    UI.toggle(r, "wd", 410, 11, CheatMenu.pget("wd", 1) == 1, function (on) {
        CheatMenu.pset("wd", on ? 1 : 0);
        if (_global.Wide) { Wide.on = on; }
        CheatMenu.toast(on ? CheatMenu.tr("HUD placé sur les bords") : CheatMenu.tr("HUD au centre"), on ? UI.C.ok : UI.C.muted);
    });
    R.push(r);
    r = h.row(CheatMenu.tr("Compteur d'images/s"), CheatMenu.tr("Affiche la fréquence réelle en haut à gauche"), "fps compteur");
    UI.toggle(r, "fp", 410, 11, CheatMenu.pget("fp", 0) == 1, function (on) { CheatMenu.pset("fp", on ? 1 : 0); CheatMenu.fpsBox._visible = on; });
    R.push(r);
    // the languages come from the page: "fr|en=English|fr=Français"
    var lg = CheatMenu.pageCall("fk_lang").split("|");
    var lgo = 0;
    if (lg.length > 2) {
        r = h.row(CheatMenu.tr("Langue du jeu"), CheatMenu.tr("Objets, messages, histoire, quêtes : le jeu redémarre"), "langue language idioma sprache francais english traduction");
        CheatMenu.lgCodes = [];
        var lgn = [];
        var lgi = 0;
        var lgk = 1;
        while (lgk < lg.length) {
            var lgp = lg[lgk].split("=");
            if (lgp[0] == lg[0]) { lgi = lgk - 1; }
            CheatMenu.lgCodes.push(lgp[0]);
            lgn.push(lgp[1]);
            lgk++;
        }
        UI.dropdown(r, "lg", 328, 7, 120, 28, lgn, lgi, function (i) {
            CheatMenu.toast(CheatMenu.tr("Le jeu redémarre"), UI.C.ok);
            flash.external.ExternalInterface.call("fk_lang_set", CheatMenu.lgCodes[i]);
        });
        R.push(r);
        lgo = 44;
    }
    h.finish();
    var h3 = UI.group(p, "h3", 0, 204 + lgo, 462, CheatMenu.tr("MENU"));
    r = h3.row(CheatMenu.tr("Taille du menu"), CheatMenu.tr("Réduit le panneau pour libérer le jeu"), "taille menu interface");
    CheatMenu.szs = [0.6, 0.7, 0.8, 1];
    UI.dropdown(r, "dz", 328, 7, 120, 28, ["60 %", "70 %", "80 %", "100 %"], CheatMenu.pget("sz", 1), function (i) { CheatMenu.pset("sz", i); CheatMenu.win.sc = CheatMenu.szs[i]; CheatMenu.win.place(); });
    R.push(r);
    r = h3.row(CheatMenu.tr("Côté"), CheatMenu.tr("Colle le panneau à gauche ou à droite"), "cote gauche droite dock");
    UI.dropdown(r, "dd", 328, 7, 120, 28, [CheatMenu.tr("Droite"), CheatMenu.tr("Gauche")], CheatMenu.pget("dock", 0), function (i) { CheatMenu.pset("dock", i); if (i == 0) { CheatMenu.win.dock = "right"; } else { CheatMenu.win.dock = "left"; } CheatMenu.win.place(); });
    R.push(r);
    r = h3.row(CheatMenu.tr("Transparence au repos"), CheatMenu.tr("Le panneau s'efface quand la souris n'est pas dessus"), "transparence opacite");
    CheatMenu.ops = [100, 78, 55, 35];
    UI.dropdown(r, "do", 328, 7, 120, 28, [CheatMenu.tr("Aucune"), CheatMenu.tr("Légère"), CheatMenu.tr("Forte"), "Max"], CheatMenu.pget("op", 1), function (i) { CheatMenu.pset("op", i); CheatMenu.win.idle = CheatMenu.ops[i]; });
    R.push(r);
    h3.finish();
    if (lgo == 0) UI.note(p, "info", 2, 368, 460, 80, CheatMenu.tr("Le jeu est dessiné en 800x600 à 30 images/s : le plein écran agrandit simplement l'image, et passer à 60 images/s accélérerait aussi le jeu (le moteur Flash n'interpole pas). Pour un vrai gain de netteté il faudrait remplacer les images des décors par des versions agrandies."));

    // ================= page 6 : AMBIANCE =================
    p = CheatMenu.pages[6];
    R = CheatMenu.rows[6];
    if (!_global.DayNight) {
        UI.note(p, "dn0", 2, 0, 460, 60, CheatMenu.noMod("daynight"));
    } else {
        var d1 = UI.group(p, "d1", 0, 0, 462, CheatMenu.tr("CYCLE JOUR / NUIT"));
        r = d1.row(CheatMenu.tr("Mode"), CheatMenu.tr("D'où vient l'heure du jeu"), "mode jour nuit cycle ambiance heure soleil");
        CheatMenu.dnDrop = UI.dropdown(r, "dm", 308, 7, 140, 28, [CheatMenu.tr("Désactivé"), CheatMenu.tr("Heure du PC"), CheatMenu.tr("Accéléré"), CheatMenu.tr("Heure fixe")], DayNight.mode, function (i) { DayNight.setMode(i); CheatMenu.dnRefresh(); });
        R.push(r);
        r = d1.row(CheatMenu.tr("Heure fixe"), CheatMenu.tr("Pour le mode « Heure fixe »"), "heure fixe");
        CheatMenu.dnFixVal = UI.label(r, "v", 392, 9, 56, DayNight.timeStr(DayNight.fixed), 13, UI.C.accent2, true, "right");
        CheatMenu.dnFixSl = UI.slider(r, "sl", 236, 21, 140, 0, 47, 1, Math.round(DayNight.fixed * 2), function (v) { DayNight.setFixed(v / 2); CheatMenu.dnFixVal.text = DayNight.timeStr(v / 2); });
        R.push(r);
        r = d1.row(CheatMenu.tr("Durée d'une journée"), CheatMenu.tr("Pour le mode « Accéléré » (minutes réelles)"), "duree journee acceleree vitesse");
        CheatMenu.dnMinVal = UI.label(r, "v", 392, 9, 56, DayNight.minutes + CheatMenu.tr(" min"), 13, UI.C.accent2, true, "right");
        UI.slider(r, "sl", 236, 21, 140, 1, 60, 1, DayNight.minutes, function (v) { DayNight.setMinutes(v); CheatMenu.dnMinVal.text = v + CheatMenu.tr(" min"); });
        R.push(r);
        r = d1.row(CheatMenu.tr("Intensité"), CheatMenu.tr("0 = aucun effet, 100 = nuit très sombre"), "intensite force obscurite");
        CheatMenu.dnStrVal = UI.label(r, "v", 392, 9, 56, DayNight.strength + " %", 13, UI.C.accent2, true, "right");
        UI.slider(r, "sl", 236, 21, 140, 0, 100, 5, DayNight.strength, function (v) { DayNight.setStrength(v); CheatMenu.dnStrVal.text = v + " %"; CheatMenu.dnStrip(); });
        R.push(r);
        d1.finish();
        var d2 = UI.group(p, "d2", 0, 200, 462, CheatMenu.tr("EN CE MOMENT"));
        r = d2.row(CheatMenu.tr("Heure du jeu"), CheatMenu.tr("Seules les zones sont teintées"), "heure actuelle");
        CheatMenu.dnNow = UI.label(r, "v", 262, 9, 186, "", 15, UI.C.accent2, true, "right");
        R.push(r);
        d2.finish();
        var sp = ModAPI.newClip(p, "strip", 0, 272);
        UI.fill(sp, 0, 0, 462, 54, 12, UI.C.card, 100);
        UI.stroke(sp, 0, 0, 462, 54, 12, 1, UI.C.line, 100);
        CheatMenu.dnBands = ModAPI.newClip(sp, "bands", 15, 10);
        CheatMenu.dnStrip();
        var hl = 0;
        while (hl < 5) {
            UI.label(sp, "h" + hl, 15 + hl * 108 - 20, 33, 40, (hl * 6) + " h", 9, UI.C.muted, false, "center");
            hl++;
        }
        CheatMenu.dnCur = ModAPI.newClip(sp, "cur", 15, 5);
        ModAPI.rect(CheatMenu.dnCur, -1, 0, 2, 32, 0xFFFFFF, 100);
        var d3 = UI.group(p, "d3", 0, 338, 462, CheatMenu.tr("PRÉRÉGLAGES"));
        r = d3.row(CheatMenu.tr("Heure fixe rapide"), "", "prereglage aube jour soir nuit");
        CheatMenu.btn(r, "a", 150, 70, CheatMenu.tr("Aube"), function () { CheatMenu.dnPreset(6.5, "aube"); }, "secondary");
        CheatMenu.btn(r, "b", 226, 70, CheatMenu.tr("Jour"), function () { CheatMenu.dnPreset(12, "jour"); }, "secondary");
        CheatMenu.btn(r, "c", 302, 70, CheatMenu.tr("Soir"), function () { CheatMenu.dnPreset(18.5, "soir"); }, "secondary");
        CheatMenu.btn(r, "d", 378, 70, CheatMenu.tr("Nuit"), function () { CheatMenu.dnPreset(23, "nuit"); }, "secondary");
        R.push(r);
        d3.finish();
        CheatMenu.dnRefresh();
    }

    // ================= page 7 : METEO =================
    p = CheatMenu.pages[7];
    R = CheatMenu.rows[7];
    if (!_global.Weather) {
        UI.note(p, "wx0", 2, 0, 460, 60, CheatMenu.noMod("weather"));
    } else {
        var w1 = UI.group(p, "w1", 0, 0, 462, CheatMenu.tr("MÉTÉO"));
        r = w1.row(CheatMenu.tr("Temps"), CheatMenu.tr("Auto : change toutes les 20 minutes"), "meteo temps pluie neige orage brouillard auto");
        UI.dropdown(r, "wt", 308, 7, 140, 28, CheatMenu.trList(Weather.NAMES), Weather.type, function (i) { Weather.setType(i); CheatMenu.toast(CheatMenu.tr("Météo : ") + CheatMenu.tr(Weather.NAMES[i]), UI.C.ok); });
        R.push(r);
        r = w1.row(CheatMenu.tr("Intensité"), CheatMenu.tr("Nombre de gouttes / flocons et opacité"), "intensite meteo pluie force");
        CheatMenu.wxIntVal = UI.label(r, "v", 392, 9, 56, Weather.intensity + " %", 13, UI.C.accent2, true, "right");
        UI.slider(r, "sl", 236, 21, 140, 0, 100, 5, Weather.intensity, function (v) { Weather.setIntensity(v); CheatMenu.wxIntVal.text = v + " %"; });
        R.push(r);
        r = w1.row(CheatMenu.tr("Vent"), CheatMenu.tr("Négatif = vers la gauche"), "vent meteo");
        CheatMenu.wxWindVal = UI.label(r, "v", 392, 9, 56, Weather.wind + "", 13, UI.C.accent2, true, "right");
        UI.slider(r, "sl", 236, 21, 140, -100, 100, 5, Weather.wind, function (v) { Weather.setWind(v); CheatMenu.wxWindVal.text = v + ""; });
        R.push(r);
        r = w1.row(CheatMenu.tr("Assombrir la zone"), CheatMenu.tr("Un peu plus sombre sous la pluie et l'orage"), "assombrir sombre meteo");
        UI.toggle(r, "dk", 410, 11, Weather.dark, function (on) { Weather.setDark(on); });
        R.push(r);
        r = w1.row(CheatMenu.tr("Éclairs"), CheatMenu.tr("Pendant l'orage"), "eclairs orage foudre");
        UI.toggle(r, "lg", 410, 11, Weather.lightning, function (on) { Weather.setLightning(on); });
        R.push(r);
        w1.finish();
        var w2 = UI.group(p, "w2", 0, 250, 462, CheatMenu.tr("RACCOURCIS"));
        r = w2.row(CheatMenu.tr("Éclair maintenant"), CheatMenu.tr("Déclenche un flash (orage)"), "eclair flash orage");
        CheatMenu.btn(r, "bo", 346, 100, CheatMenu.tr("Éclair"), function () { Weather.setType(3); Weather.strike(); }, "secondary");
        R.push(r);
        r = w2.row(CheatMenu.tr("Beau temps"), CheatMenu.tr("Supprime la météo"), "beau temps aucune");
        CheatMenu.btn(r, "cl", 346, 100, CheatMenu.tr("Dégager"), function () { Weather.setType(0); CheatMenu.toast(CheatMenu.tr("Météo : aucune"), UI.C.muted); }, "secondary");
        R.push(r);
        w2.finish();
    }

    // ================= page 8 : CONFORT =================
    p = CheatMenu.pages[8];
    R = CheatMenu.rows[8];
    if (!_global.Comfort) {
        UI.note(p, "cf0", 2, 0, 460, 60, CheatMenu.noMod("comfort"));
    } else {
        var c1 = UI.group(p, "c1", 0, 0, 462, CheatMenu.tr("CONFORT"));
        r = c1.row(CheatMenu.tr("Chronomètre"), CheatMenu.tr("Session | temps dans ce monde (en haut)"), "chrono chronometre temps session timer");
        UI.toggle(r, "ck", 410, 11, Comfort.clock, function (on) { Comfort.setClock(on); });
        R.push(r);
        r = c1.row(CheatMenu.tr("Raccourcis mondes"), CheatMenu.tr("Page préc. / suiv. : autre monde"), "raccourci monde page precedent suivant touche");
        UI.toggle(r, "ky", 410, 11, Comfort.keys, function (on) { Comfort.setKeys(on); });
        R.push(r);
        c1.finish();
        var c2 = UI.group(p, "c2", 0, 140, 462, "ACTIONS");
        r = c2.row(CheatMenu.tr("Monde précédent"), "", "monde precedent");
        CheatMenu.btn(r, "pv", 346, 100, CheatMenu.tr("Précédent"), function () { Comfort.step(-1); }, "secondary");
        R.push(r);
        r = c2.row(CheatMenu.tr("Monde suivant"), "", "monde suivant");
        CheatMenu.btn(r, "nx", 346, 100, CheatMenu.tr("Suivant"), function () { Comfort.step(1); }, "secondary");
        R.push(r);
        c2.finish();
    }

    // ================= page 9 : MAISONS =================
    p = CheatMenu.pages[9];
    R = CheatMenu.rows[9];
    if (!_global.Cribs) {
        UI.note(p, "cr0", 2, 0, 460, 60, CheatMenu.noMod("cribs"));
    } else {
        var h1 = UI.group(p, "h1", 0, 0, 462, CheatMenu.tr("MES MAISONS"));
        CheatMenu.crRows = [];
        var hq = 0;
        while (hq < 6) {
            r = h1.row(CheatMenu.tr("Maison ") + (hq + 1), "", "maison crib maisons " + (hq + 1));
            r.slotIndex = hq;
            r.go = CheatMenu.btn(r, "go", 270, 84, CheatMenu.tr("Aller"), function () { CheatMenu.crClick(this._parent.slotIndex); }, "secondary");
            r.del = CheatMenu.btn(r, "del", 360, 88, CheatMenu.tr("Supprimer"), function () { CheatMenu.crDelete(this._parent.slotIndex); }, "secondary");
            CheatMenu.crRows.push(r);
            R.push(r);
            hq++;
        }
        h1.finish();
        var h2 = UI.group(p, "h2", 0, 280, 462, "ACTIONS");
        r = h2.row(CheatMenu.tr("Dupliquer la maison actuelle"), CheatMenu.tr("Copie dans un emplacement libre"), "dupliquer copier maison");
        CheatMenu.btn(r, "dp", 346, 100, CheatMenu.tr("Dupliquer"), function () { CheatMenu.crDup(); }, "secondary");
        R.push(r);
        h2.finish();
        CheatMenu.crSel = -1;
        CheatMenu.crRefresh();
    }

    // ================= page 10 : MODS =================
    p = CheatMenu.pages[10];
    R = CheatMenu.rows[10];
    CheatMenu.modsParent = p;
    CheatMenu.modBox = ModAPI.newClip(p, "mb", 0, 0);
    CheatMenu.modBox.keys = "mods cheatmenu charges loaded";
    R.push(CheatMenu.modBox);
    var m2 = UI.group(p, "m2", 0, 236, 462, CheatMenu.tr("RACCOURCIS"));
    r = m2.row("F8", CheatMenu.tr("Ouvrir / fermer ce menu (barre du haut : déplacer)"), "f8 raccourci");
    R.push(r);
    m2.finish();

    // ================= page 12 : SAISONS =================
    p = CheatMenu.pages[12];
    R = CheatMenu.rows[12];
    if (!_global.Seasons) {
        UI.note(p, "se0", 2, 0, 460, 60, CheatMenu.noMod("seasons"));
    } else {
        var s1 = UI.group(p, "s1", 0, 0, 462, CheatMenu.tr("SAISONS"));
        r = s1.row(CheatMenu.tr("Décor"), CheatMenu.tr("Auto : suit la date de ton PC"), "saison saisons hiver printemps ete automne halloween noel valentin nouvel an evenement season");
        UI.dropdown(r, "sm", 268, 7, 180, 28, CheatMenu.trList(Seasons.NAMES), Seasons.mode, function (i) { Seasons.setMode(i); CheatMenu.seNow(); CheatMenu.toast(CheatMenu.tr(Seasons.NAMES[i]), UI.C.ok); });
        R.push(r);
        r = s1.row(CheatMenu.tr("Quantité"), CheatMenu.tr("Feuilles, flocons, pétales, confettis..."), "quantite densite saison");
        CheatMenu.seDenVal = UI.label(r, "v", 392, 9, 56, Seasons.density + " %", 13, UI.C.accent2, true, "right");
        UI.slider(r, "sl", 236, 21, 140, 0, 100, 5, Seasons.density, function (v) { Seasons.setDensity(v); CheatMenu.seDenVal.text = v + " %"; });
        R.push(r);
        r = s1.row(CheatMenu.tr("Teinte"), CheatMenu.tr("Léger voile de couleur sur la zone"), "teinte couleur saison");
        UI.toggle(r, "st", 410, 11, Seasons.tint, function (on) { Seasons.setTint(on); });
        R.push(r);
        s1.finish();
        var s2 = UI.group(p, "s2", 0, 190, 462, CheatMenu.tr("EN CE MOMENT"));
        r = s2.row(CheatMenu.tr("Scène affichée"), CheatMenu.tr("Seules les zones sont décorées"), "scene saison actuelle");
        CheatMenu.seNowVal = UI.label(r, "v", 252, 9, 196, "", 13, UI.C.accent2, true, "right");
        R.push(r);
        s2.finish();
        CheatMenu.seNow();
    }

    // ================= page 13 : EN LIGNE =================
    p = CheatMenu.pages[13];
    R = CheatMenu.rows[13];
    var o1 = UI.group(p, "o1", 0, 0, 462, CheatMenu.tr("SERVEUR"));
    r = o1.row(CheatMenu.tr("Serveur actuel"), CheatMenu.tr("Le serveur local est intégré au jeu"), "serveur server local en ligne online multijoueur multiplayer");
    CheatMenu.onSrv = UI.label(r, "v", 228, 9, 220, "", 13, UI.C.accent2, true, "right");
    R.push(r);
    r = o1.row(CheatMenu.tr("Connexion"), CheatMenu.tr("Automatique, avec le nom de ton profil"), "connexion compte login connecte");
    CheatMenu.onSt = UI.label(r, "v", 228, 9, 220, "", 13, UI.C.text, true, "right");
    R.push(r);
    r = o1.row(CheatMenu.tr("Rejoindre un serveur"), CheatMenu.tr("Celui d'un ami ou de la communauté"), "rejoindre serveur join ami");
    CheatMenu.onJoin = CheatMenu.btn(r, "jn", 346, 100, CheatMenu.tr("Rejoindre"), function () { CheatMenu.pageCall("fk_mp_open"); }, "secondary");
    R.push(r);
    r = o1.row(CheatMenu.tr("Revenir au serveur local"), CheatMenu.tr("Recharge le jeu"), "local serveur quitter revenir");
    CheatMenu.onLocal = CheatMenu.btn(r, "lo", 346, 100, CheatMenu.tr("Local"), function () {
        if (CheatMenu.onMode() == "local") { CheatMenu.toast(CheatMenu.tr("Tu es déjà sur le serveur local"), UI.C.muted); }
        else { CheatMenu.pageCall("fk_mp_local"); }
    }, "secondary");
    R.push(r);
    r = o1.row(CheatMenu.tr("Panel admin"), CheatMenu.tr("Comptes, mini-jeux et journal du serveur local"), "admin panel comptes serveur local reglages");
    CheatMenu.btn(r, "ad", 346, 100, CheatMenu.tr("Ouvrir"), function () { CheatMenu.pageCall("fk_admin_open"); }, "secondary");
    R.push(r);
    o1.finish();
    var o2 = UI.group(p, "o2", 0, 266, 462, CheatMenu.tr("ACCÈS RAPIDE"));
    r = o2.row(CheatMenu.tr("Labo d'Angus"), CheatMenu.tr("Boutique de loot, sans inscription"), "labo angus lab loot trunk");
    CheatMenu.btn(r, "lb", 346, 100, CheatMenu.tr("Ouvrir"), function () { CheatMenu.openLab(); }, "secondary");
    R.push(r);
    o2.finish();
    CheatMenu.onRefresh();

    // ================= page 14 : FUNKEY TOOLS (mods/funkeytools.as) =================
    p = CheatMenu.pages[14];
    R = CheatMenu.rows[14];
    var t1 = UI.group(p, "t1", 0, 0, 462, CheatMenu.tr("CRÉER UN JEU"));
    r = t1.row("Organic Creations  (Mulch)", CheatMenu.tr("Jeu de plateforme : crée, teste, partage"), "mulch jeu creer createur game creator studio tools plateforme");
    CheatMenu.btn(r, "g1", 346, 100, CheatMenu.tr("Ouvrir"), function () { CheatMenu.openMaker("49"); }, "primary");
    R.push(r);
    r = t1.row("Operation: Fightplan!  (Ace)", CheatMenu.tr("Jeu d'avion : crée, teste, partage"), "ace avion jeu creer createur game creator studio tools bomber");
    CheatMenu.btn(r, "g2", 346, 100, CheatMenu.tr("Ouvrir"), function () { CheatMenu.openMaker("48"); }, "primary");
    R.push(r);
    t1.finish();
    var t2 = UI.group(p, "t2", 0, 134, 462, "IFUNK");
    r = t2.row(CheatMenu.tr("Ta musique dans le jeu"), CheatMenu.tr("Remplace la musique des mondes et de la maison"), "ifunk musique music mp3 chanson");
    CheatMenu.ifOn = CheatMenu.btn(r, "on", 346, 100, "-", function () { FunkeyTools.turn(!FunkeyTools.on); }, "secondary");
    R.push(r);
    r = t2.row(CheatMenu.tr("Mes morceaux"), CheatMenu.tr("Tes MP3, une playlist par Funkey"), "ifunk mp3 playlist morceau");
    CheatMenu.btn(r, "ls", 346, 100, CheatMenu.tr("Choisir"), function () { FunkeyTools.panel(); }, "secondary");
    R.push(r);
    r = t2.row(CheatMenu.tr("En lecture"), " ", "lecture suivant next skip");
    CheatMenu.ifNow = r.sub;
    CheatMenu.btn(r, "nx", 346, 100, CheatMenu.tr("Suivant"), function () { FunkeyTools.next(); }, "secondary");
    R.push(r);
    t2.finish();
    CheatMenu.ifRefresh();

    // fps counter
    var fb = ModAPI.newClip(ModAPI.top, "fpsbox", 8, 8);
    UI.fill(fb, 0, 0, 74, 22, 7, 0x000000, 70);
    CheatMenu.fpsTf = UI.label(fb, "f", 0, 1, 74, CheatMenu.tr("-- fps"), 11, 0xFFFFFF, true, "center");
    fb._visible = (CheatMenu.pget("fp", 0) == 1);
    CheatMenu.fpsBox = fb;
    if (CheatMenu.pget("sz", -1) >= 0) { win.sc = CheatMenu.szs[CheatMenu.pget("sz", 1)]; }
    if (CheatMenu.pget("dock", -1) >= 0) { if (CheatMenu.pget("dock", 0) == 0) { win.dock = "right"; } else { win.dock = "left"; } }
    if (CheatMenu.pget("op", -1) >= 0) { win.idle = CheatMenu.ops[CheatMenu.pget("op", 1)]; }
    win.place();

    // ================= page 11 : JOURNAL =================
    p = CheatMenu.pages[11];
    R = CheatMenu.rows[11];
    CheatMenu.logTf = UI.note(p, "log", 2, 0, 460, 380, "");
    CheatMenu.logTf.selectable = true;
    CheatMenu.logTf.textColor = UI.C.text;
    r = ModAPI.newClip(p, "kw", 0, 0);
    r.keys = "journal log diagnostic erreur";
    R.push(r);

    CheatMenu.tab(0);
    CheatMenu.refresh();
};

// ---- En ligne (server, connection) page.  The page that runs Ruffle answers these calls; elsewhere they return nothing.
CheatMenu.pageCall = function (fn) {
    var v = flash.external.ExternalInterface.call(fn);
    if (v == undefined || v == null) { return ""; }
    return "" + v;
};
// "local", or the address of the server that was joined
CheatMenu.onMode = function () {
    var m = CheatMenu.pageCall("fk_mp_mode");
    if (m == "" || m == "null" || m == "undefined") { return "local"; }
    return m;
};
CheatMenu.onRefresh = function () {
    if (!CheatMenu.onSrv) { return; }
    var m = CheatMenu.onMode();
    if (m == "local") { CheatMenu.onSrv.text = CheatMenu.tr("Local"); } else { CheatMenu.onSrv.text = m; }
    if (ModAPI.net.logged()) { CheatMenu.onSt.text = CheatMenu.tr("Connecté : ") + ModAPI.net.user().login; CheatMenu.onSt.textColor = UI.C.ok; }
    else if (!CheatMenu.hasUser()) { CheatMenu.onSt.text = CheatMenu.tr("Entre d'abord dans la partie"); CheatMenu.onSt.textColor = UI.C.muted; }
    else if (ModAPI.net.tries >= 6 || !ModAPI.net.store("server_enabled")) { CheatMenu.onSt.text = CheatMenu.tr("Hors ligne"); CheatMenu.onSt.textColor = UI.C.bad; }
    else { CheatMenu.onSt.text = CheatMenu.tr("Connexion..."); CheatMenu.onSt.textColor = UI.C.muted; }
};
CheatMenu.openMaker = function (id) {
    if (!ModAPI.net.inGame()) { CheatMenu.toast(CheatMenu.tr("Entre d'abord dans la partie"), UI.C.bad); return; }
    if (FunkeyTools.open(id) != "") { CheatMenu.toast(CheatMenu.tr("Termine d'abord ce que tu fais"), UI.C.bad); return; }
    if (CheatMenu.win.opened) { CheatMenu.win.toggle(); }
};
CheatMenu.ifRefresh = function () {
    if (!CheatMenu.ifNow || !_global.FunkeyTools) { return; }
    CheatMenu.ifOn.txt.text = FunkeyTools.on ? CheatMenu.tr("Activé") : CheatMenu.tr("Désactivé");
    var n = FunkeyTools.playing();
    if (n == "") { n = CheatMenu.tr("la musique du jeu"); }
    CheatMenu.ifNow.text = n;
};
ModAPI.on("ifunk", function () { CheatMenu.ifRefresh(); });
CheatMenu.openLab = function () {
    if (!ModAPI.net.inGame()) { CheatMenu.toast(CheatMenu.tr("Entre d'abord dans la partie"), UI.C.bad); return; }
    if (!ModAPI.net.logged()) { CheatMenu.toast(CheatMenu.tr("Connexion en cours, réessaie dans quelques secondes"), UI.C.bad); return; }
    var pm = _level0.popupMng_mc;
    if (pm.getPopupByType("wizard_lab") != null) { return; }
    if (CheatMenu.win.opened) { CheatMenu.win.toggle(); }
    pm.openSmartPopup("wizard_lab", null);
};
CheatMenu.openOnline = function () {
    if (!CheatMenu.win || !CheatMenu.win.opened) { CheatMenu.toggle(); CheatMenu.tab(13); return; }
    if (CheatMenu.cur == 13) { CheatMenu.toggle(); return; }
    CheatMenu.tab(13);
};

// ---- Maisons (several cribs) page
CheatMenu.crRefresh = function () {
    if (!_global.Cribs || !CheatMenu.crRows) { return; }
    var ready = (_level0.User && _level0.User.data_xml);
    if (ready) { Cribs.ready(); }
    var act = 0;
    if (ready) { act = Cribs.active(); }
    var i = 0;
    while (i < CheatMenu.crRows.length) {
        var r = CheatMenu.crRows[i];
        var nm = "";
        if (ready) { nm = CheatMenu.houseName(Cribs.name(i)); }
        var label = "";
        if (nm == "") { label = CheatMenu.tr("(libre)  -  emplacement ") + (i + 1); r.go.txt.text = CheatMenu.tr("Créer"); }
        else {
            label = nm;
            if (i == act) { label += CheatMenu.tr("   - active"); r.go.txt.text = CheatMenu.tr("Ici"); }
            else { r.go.txt.text = CheatMenu.tr("Aller"); }
            if (i == CheatMenu.crSel) { label += CheatMenu.tr("   [choisie]"); }
        }
        r.title.text = label;
        r.del._visible = (nm != "");
        r.go.dirty = true;
        i++;
    }
};
CheatMenu.crClick = function (i) {
    if (!CheatMenu.hasUser()) { CheatMenu.toast(CheatMenu.tr("Entre d'abord dans la partie"), UI.C.bad); return; }
    if (Cribs.name(i) == "" ) {
        if (Cribs.create(i)) { CheatMenu.toast(CheatMenu.tr("Nouvelle maison créée"), UI.C.ok); }
    } else if (i == Cribs.active()) {
        CheatMenu.crSel = -1;
        CheatMenu.toast(CheatMenu.tr("Tu es déjà dans cette maison"), UI.C.muted);
    } else {
        CheatMenu.crSel = i;
        if (Cribs.go(i)) { CheatMenu.toast(CheatMenu.tr("Maison : ") + CheatMenu.houseName(Cribs.name(i)), UI.C.ok); CheatMenu.crSel = -1; }
    }
    CheatMenu.crRefresh();
};
CheatMenu.crDup = function () {
    if (!CheatMenu.hasUser()) { CheatMenu.toast(CheatMenu.tr("Entre d'abord dans la partie"), UI.C.bad); return; }
    var n = Cribs.dup();
    if (n < 0) { CheatMenu.toast(CheatMenu.tr("Aucun emplacement libre"), UI.C.bad); }
    else { CheatMenu.toast(CheatMenu.tr("Copie créée : ") + CheatMenu.houseName(Cribs.name(n)), UI.C.ok); }
    CheatMenu.crRefresh();
};
CheatMenu.crDelete = function (i) {
    if (!CheatMenu.hasUser()) { CheatMenu.toast(CheatMenu.tr("Entre d'abord dans la partie"), UI.C.bad); return; }
    var nm = CheatMenu.houseName(Cribs.name(i));
    if (nm == "") { return; }
    if (i == Cribs.active()) { CheatMenu.toast(CheatMenu.tr("Change de maison avant de supprimer celle-ci"), UI.C.bad); return; }
    if (Cribs.count() <= 1) { CheatMenu.toast(CheatMenu.tr("Il faut garder au moins une maison"), UI.C.bad); return; }
    if (Cribs.remove(i)) { CheatMenu.toast(nm + CheatMenu.tr(" supprimée (copie gardée dans le profil)"), UI.C.ok); }
    CheatMenu.crRefresh();
};

// ---- Ambiance (day / night) page
CheatMenu.dnStrip = function () {
    var g = CheatMenu.dnBands;
    g.clear();
    var i = 0;
    while (i < 48) {
        ModAPI.rect(g, i * 9, 0, 9, 22, DayNight.sample((i + 0.5) / 2), 100);
        i++;
    }
};
CheatMenu.dnRefresh = function () {
    if (!_global.DayNight || !CheatMenu.dnNow) { return; }
    var src = [CheatMenu.tr("désactivé"), "heure du PC", CheatMenu.tr("accéléré"), "fixe"];
    CheatMenu.dnNow.text = DayNight.timeStr(DayNight.hour) + "  (" + src[DayNight.mode] + ")";
    CheatMenu.dnCur._x = 15 + DayNight.hour / 24 * 432;
};
CheatMenu.dnPreset = function (h, name) {
    DayNight.setFixed(h);
    DayNight.setMode(3);
    CheatMenu.dnDrop.sel = 3;
    CheatMenu.dnDrop.val.text = CheatMenu.tr("Heure fixe");
    CheatMenu.dnFixSl.set(Math.round(h * 2));
    CheatMenu.dnFixVal.text = DayNight.timeStr(h);
    CheatMenu.dnRefresh();
    CheatMenu.toast(CheatMenu.tr("Ambiance : ") + name + " (" + DayNight.timeStr(h) + ")", UI.C.ok);
};

CheatMenu.updateModList = function () {
    var b = CheatMenu.modBox;
    if (!b) { return; }
    b.c.removeMovieClip();
    var c = ModAPI.newClip(b, "c", 0, 0);
    var n = ModAPI.modList.length;
    var rows = Math.ceil(n / 2);
    var h = 40 + rows * 22;
    UI.dot(c, 6, 8, 2.5, UI.C.accent, 100);
    UI.label(c, "cap", 14, 0, 300, CheatMenu.tr("MODS CHARGÉS"), 11, UI.C.muted, true, "left");
    UI.fill(c, 0, 20, 462, h - 20, 12, UI.C.card, 100);
    UI.stroke(c, 0, 20, 462, h - 20, 12, 1, UI.C.line, 100);
    var i = 0;
    while (i < n) {
        var col = i % 2;
        var row = Math.floor(i / 2);
        var m = ModAPI.modList[i];
        UI.dot(c, 20 + col * 226, 40 + row * 22 + 9, 3, UI.C.ok, 100);
        UI.label(c, "m" + i, 30 + col * 226, 40 + row * 22 + 1, 150, m.name, 13, UI.C.text, false, "left");
        UI.label(c, "v" + i, 150 + col * 226, 40 + row * 22 + 3, 70, "v" + m.version, 11, UI.C.muted, false, "right");
        i++;
    }
};

CheatMenu.toggle = function () {
    if (!CheatMenu.win) { CheatMenu.build(); CheatMenu.updateModList(); return; }
    CheatMenu.win.toggle();
    if (CheatMenu.win.opened) { CheatMenu.refresh(); CheatMenu.updateModList(); }
};

CheatMenu.logPush = function (m) {
    var d = new Date();
    CheatMenu.logs.push(m);
    if (CheatMenu.logs.length > 60) { CheatMenu.logs.shift(); }
    CheatMenu.logDirty = true;
};
if (_global.CLogger) { ModAPI.hook(_global.CLogger, "trace", function (self, m) { CheatMenu.logPush("" + m); }, null); }
ModAPI.on("wide", function () {
    if (CheatMenu.win) { CheatMenu.win.place(); }
    if (CheatMenu.fpsBox) { CheatMenu.fpsBox._x = 8 - ModAPI.ex; }
});
ModAPI.on("key", function (code) { if (code == 119) { CheatMenu.toggle(); } });

// ---- left side button: opens the menu on the Funkeys tab (the "Funkey selector")
CheatMenu.sideBtn = null;
CheatMenu.openFunkeys = function () {
    if (!CheatMenu.win) { CheatMenu.toggle(); }
    else if (!CheatMenu.win.opened) { CheatMenu.toggle(); }
    CheatMenu.tab(1);
};
CheatMenu.buildSideBtn = function () {
    var b = UI.button(ModAPI.top, "fkside", 4 - ModAPI.ex, 412, 40, 40, "", function () { CheatMenu.openFunkeys(); }, "secondary");
    var lg = ModAPI.newClip(b, "lg", 8, 8);
    lg.createEmptyMovieClip("raw", 1).loadMovie("mods/icons/ub_logo.png");
    lg._xscale = 40;
    lg._yscale = 40;
    lg.raw._xscale = 100;
    CheatMenu.sideBtn = b;
    ModAPI.capture(b);
    // second button: online page, with a dot that shows the connection
    var o = UI.button(ModAPI.top, "fkonline", 4 - ModAPI.ex, 456, 40, 40, "", function () { CheatMenu.openOnline(); }, "secondary");
    var gl = ModAPI.newClip(o, "gl", 0, 0);
    UI.icon(gl, "globe", 20, 20, 10, 0xFFFFFF);
    o.st = ModAPI.newClip(o, "st", 0, 0);
    CheatMenu.netBtn = o;
    ModAPI.capture(o);
};
CheatMenu.sideN = 0;
CheatMenu.netBtn = null;
ModAPI.on("frame", function () {
    CheatMenu.sideN++;
    if (CheatMenu.sideN % 10 != 0) { return; }
    var ok = CheatMenu.hasUser() && _level0.toolBar_mc._visible && _level0.screenMng_mc.screen_array.length > 0;
    if (ok && !CheatMenu.sideBtn) { CheatMenu.buildSideBtn(); }
    var play = CheatMenu.hasUser() && _level0.screenMng_mc.screen_array.length > 0;      // also in full-screen rooms and games, where the tool bar is hidden
    if (CheatMenu.pageIn !== play) { CheatMenu.pageIn = play; flash.external.ExternalInterface.call("fk_ingame", play); }   // the page hides its own button in game
    if (CheatMenu.sideBtn) {
        CheatMenu.sideBtn._visible = ok;
        CheatMenu.sideBtn._x = 4 - ModAPI.ex;
        CheatMenu.netBtn._visible = ok;
        CheatMenu.netBtn._x = 4 - ModAPI.ex;
        var on = ModAPI.net.logged() ? 1 : 0;
        if (CheatMenu.netBtn.on !== on) {
            CheatMenu.netBtn.on = on;
            CheatMenu.netBtn.st.clear();
            UI.dot(CheatMenu.netBtn.st, 31, 31, 4, on ? UI.C.ok : UI.C.muted, 100);
        }
    }
});
ModAPI.on("lang", CheatMenu.rebuild);
ModAPI.on("balance", function (n, cur) {
    if (CheatMenu.lockMoney && cur != "coconuts" && n != 999999) { ModAPI.setMoney(999999); }
    CheatMenu.refresh();
});
ModAPI.on("frame", function () {
    CheatMenu.fkCheck();
    if (CheatMenu.zPending.length > 0) { CheatMenu.zCheck(); }
    CheatMenu.hallTick();
    if (CheatMenu.logDirty && CheatMenu.win && CheatMenu.cur == 11) { CheatMenu.logDirty = false; CheatMenu.logTf.text = CheatMenu.logs.slice(-22).join("\n"); }
    CheatMenu.rt++;
    if (CheatMenu.cur == 6 && CheatMenu.win && CheatMenu.win.opened && CheatMenu.rt % 6 == 0) { CheatMenu.dnRefresh(); }
    if (CheatMenu.rt % 20 == 0 && CheatMenu.win && CheatMenu.win.opened) { CheatMenu.refresh(); }
    CheatMenu.fpsN++;
    var dd = new Date();
    var t = dd.getTime();
    if (t - CheatMenu.fpsT >= 1000) {
        CheatMenu.fps = Math.round(CheatMenu.fpsN * 1000 / (t - CheatMenu.fpsT));
        CheatMenu.fpsN = 0;
        CheatMenu.fpsT = t;
        if (CheatMenu.fpsTf) { CheatMenu.fpsTf.text = CheatMenu.fps + CheatMenu.tr(" fps"); }
    }
});
ModAPI.register({ name: "cheatmenu", version: "3.4" });
CheatMenu.amount = CheatMenu.pget("amt", 100);
ModAPI.on("ready", CheatMenu.applyPrefs);
CheatMenu.applyPrefs();
