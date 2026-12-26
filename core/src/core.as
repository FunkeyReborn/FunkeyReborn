// ModAPI core - injected into Main.swf by tools/build.py.
// Runs on the root timeline right after the game created its `User` object.
if (!_global.ModAPI) {
    _global.ModAPI = {};
    ModAPI.version = "1.0";
    ModAPI.handlers = {};
    ModAPI.mods = {};
    ModAPI.count = 0;
    ModAPI.anims = [];
    ModAPI.modList = [];
    ModAPI.depth = 10;

    ModAPI.log = function (s) { trace("[ModAPI] " + s); };

    // ---- events: ready, key(code), frame, balance(amount, currency)
    ModAPI.on = function (ev, fn) {
        if (!ModAPI.handlers[ev]) { ModAPI.handlers[ev] = []; }
        ModAPI.handlers[ev].push(fn);
    };
    ModAPI.emit = function (ev, a, b) {
        var l = ModAPI.handlers[ev];
        if (!l) { return; }
        var i = 0;
        while (i < l.length) { l[i](a, b); i++; }
    };

    // ---- wrap any method: before(self, args...) / after(self, result, args...)
    ModAPI.hook = function (obj, name, before, after) {
        var orig = obj[name];
        if (!orig) { return false; }
        obj[name] = function (a, b, c, d, e) {
            if (before) { before(this, a, b, c, d, e); }
            var r = orig.call(this, a, b, c, d, e);
            if (after) { after(this, r, a, b, c, d, e); }
            return r;
        };
        return true;
    };

    ModAPI.user = function () { return _level0.User; };

    // ---- money (coins) and coconuts
    ModAPI.getMoney = function () {
        var u = _level0.User;
        if (!u) { return 0; }
        return u.getBalance("coins");
    };
    ModAPI.setMoney = function (n) {
        var u = _level0.User;
        if (u) { u.setBalance(n, "coins"); }
    };
    ModAPI.addMoney = function (n) { ModAPI.setMoney(ModAPI.getMoney() + n); };
    ModAPI.getCoconuts = function () {
        var u = _level0.User;
        if (!u) { return 0; }
        return u.getBalance("coconuts");
    };
    ModAPI.setCoconuts = function (n) {
        var u = _level0.User;
        if (u) { u.setBalance(n, "coconuts"); }
    };
    ModAPI.saveProfile = function () {
        var u = _level0.User;
        if (u) { u.forceSaveProfile(); }
    };

    // ---- profile XML helpers
    ModAPI.child = function (node, name) {
        if (!node) { return null; }
        var c = node.childNodes;
        var i = 0;
        while (i < c.length) {
            if (c[i].nodeName == name) { return c[i]; }
            i++;
        }
        return null;
    };
    // give one item (id like "113g"); returns true if it was added
    ModAPI.giveItem = function (id) {
        var u = _level0.User;
        if (!u) { return false; }
        if (!u.data_xml) { return false; }
        var menu = ModAPI.child(u.data_xml, "menu");
        var items = ModAPI.child(menu, "items");
        if (!items) { return false; }
        var c = items.childNodes;
        var i = 0;
        while (i < c.length) {
            if (c[i].attributes.id == id) { return false; }
            i++;
        }
        var doc = new XML();
        var n = doc.createElement("item");
        n.attributes.id = id;
        n.attributes.total = "1";
        n.attributes.used = "0";
        items.appendChild(n);
        return true;
    };
    // the player becomes this Funkey (id of funkeys.rdf), in a world or in the main menu
    ModAPI.setFunkey = function (id) {
        if (_level0.User.data_xml && _level0.screenMng_mc.getTop().type != "main_menu") {
            // User.setBittyByte tells the open screens by itself
            _level0.User.setBittyByte(id);
            return;
        }
        // same message as the USB hub / OpenFK.  Main.swf puts the id read in customF.txt (another launcher's file) over it: not here
        _level0.customFunkeyCode = "00000000";
        _level0.msg = '<bitybyte id="' + id + '00000000"/>';
    };
    // give many ids (array); returns how many were added, then saves the profile
    ModAPI.giveItems = function (ids) {
        var added = 0;
        var i = 0;
        while (i < ids.length) {
            if (ModAPI.giveItem(ids[i])) { added++; }
            i++;
        }
        ModAPI.saveProfile();
        return added;
    };

    // ---- tiny UI toolkit (all clips live on one overlay clip above the game)
    ModAPI.top = _level0.createEmptyMovieClip("__modapi", 9990000);
    ModAPI.newClip = function (parent, name, x, y) {
        ModAPI.depth++;
        var mc = parent.createEmptyMovieClip(name, ModAPI.depth);
        mc._x = x;
        mc._y = y;
        return mc;
    };
    ModAPI.rect = function (mc, x, y, w, h, color, alpha) {
        mc.beginFill(color, alpha);
        mc.moveTo(x, y);
        mc.lineTo(x + w, y);
        mc.lineTo(x + w, y + h);
        mc.lineTo(x, y + h);
        mc.lineTo(x, y);
        mc.endFill();
    };
    ModAPI.text = function (parent, name, x, y, w, h, str, size, color) {
        ModAPI.depth++;
        var tf = parent.createTextField(name, ModAPI.depth, x, y, w, h);
        var f = new TextFormat();
        f.size = size;
        f.font = "_sans";
        f.color = color;
        tf.selectable = false;
        tf.setNewTextFormat(f);
        tf.text = str;
        return tf;
    };
    ModAPI.input = function (parent, name, x, y, w, h, str) {
        var tf = ModAPI.text(parent, name, x, y, w, h, str, 13, 0x000000);
        tf.selectable = true;
        tf.type = "input";
        tf.border = true;
        tf.background = true;
        tf.backgroundColor = 0xFFFFFF;
        tf.restrict = "0-9";
        return tf;
    };
    ModAPI.frame = function (mc, x, y, w, h, color, thick) {
        mc.lineStyle(thick, color, 100);
        mc.moveTo(x, y);
        mc.lineTo(x + w, y);
        mc.lineTo(x + w, y + h);
        mc.lineTo(x, y + h);
        mc.lineTo(x, y);
        mc.lineStyle(0, 0, 0);
    };
    // Clicks are handled by one global mouse listener (hit tests), not by per-clip handlers
    // and not by startDrag, so the game's own custom cursor keeps working.
    ModAPI.buttons = [];
    ModAPI.drags = [];
    ModAPI.dragging = null;
    ModAPI.shown = function (mc) {
        while (mc != undefined && mc != _level0) {
            if (!mc._visible) { return false; }
            mc = mc._parent;
        }
        return true;
    };
    ModAPI.button = function (parent, name, x, y, w, h, label, fn) {
        var b = ModAPI.newClip(parent, name, x, y);
        ModAPI.rect(b, 0, 0, w, h, 0x12301C, 100);
        ModAPI.frame(b, 0, 0, w, h, 0x00FF66, 1);
        ModAPI.text(b, "t", 3, 2, w - 6, h - 4, label, 12, 0x66FF99);
        b.cb = fn;
        ModAPI.buttons.push(b);
        return b;
    };
    // make `handle` drag `target` around
    ModAPI.draggable = function (handle, target) {
        handle.dragTarget = target;
        ModAPI.drags.push(handle);
    };
    // While the mouse is over a captured clip (a mod panel) the game's custom cursor is
    // switched off so the normal system cursor shows; it is restored when you leave.
    ModAPI.captures = [];
    ModAPI.cursorHeld = false;
    ModAPI.capture = function (mc) { ModAPI.captures.push(mc); };
    ModAPI.updateCursor = function () {
        var c = _level0.cursor_mc;
        if (!c) { return; }
        var x = _level0._xmouse;
        var y = _level0._ymouse;
        var over = false;
        var i = 0;
        while (i < ModAPI.captures.length) {
            var m = ModAPI.captures[i];
            if (ModAPI.shown(m) && m.hitTest(x, y, false)) { over = true; }
            i++;
        }
        if (over) {
            if (c.isActive == true) { c.setActive(false); ModAPI.cursorHeld = true; }
            Mouse.show();
        } else if (ModAPI.cursorHeld) {
            ModAPI.cursorHeld = false;
            c.setActive(true);
        }
    };

    ModAPI.mouseListener = {};
    ModAPI.sliders = [];
    ModAPI.slideActive = null;
    ModAPI.modal = null;        // a visible clip that swallows clicks outside it (dropdown lists)
    ModAPI.modalClose = null;
    ModAPI.hit = false;
    ModAPI.mouseListener.onMouseDown = function () {
        var x = _level0._xmouse;
        var y = _level0._ymouse;
        var i = ModAPI.buttons.length - 1;
        ModAPI.hit = false;
        if (ModAPI.modal && ModAPI.shown(ModAPI.modal)) {
            while (i >= 0) {
                var mb = ModAPI.buttons[i];
                if (mb._parent == ModAPI.modal && ModAPI.shown(mb) && mb.hitTest(x, y, false)) { ModAPI.hit = true; mb.cb(); return; }
                i--;
            }
            if (ModAPI.modalClose) { ModAPI.modalClose(); }
            return;
        }
        while (i >= 0) {
            var b = ModAPI.buttons[i];
            if (ModAPI.shown(b) && b.hitTest(x, y, false)) { ModAPI.hit = true; b.cb(); return; }
            i--;
        }
        i = ModAPI.sliders.length - 1;
        while (i >= 0) {
            var sl = ModAPI.sliders[i];
            if (ModAPI.shown(sl) && sl.hit.hitTest(x, y, false)) { ModAPI.hit = true; ModAPI.slideActive = sl; sl.fromMouse(); return; }
            i--;
        }
        i = ModAPI.drags.length - 1;
        while (i >= 0) {
            var h = ModAPI.drags[i];
            if (ModAPI.shown(h) && h.hitTest(x, y, false)) {
                ModAPI.dragging = { clip: h.dragTarget, dx: h.dragTarget._x - x, dy: h.dragTarget._y - y };
                return;
            }
            i--;
        }
    };
    ModAPI.mouseListener.onMouseMove = function () {
        if (ModAPI.slideActive) { ModAPI.slideActive.fromMouse(); }
        var d = ModAPI.dragging;
        if (d) {
            d.clip._x = _level0._xmouse + d.dx;
            d.clip._y = _level0._ymouse + d.dy;
        }
    };
    ModAPI.mouseListener.onMouseUp = function () { ModAPI.dragging = null; ModAPI.slideActive = null; };
    Mouse.addListener(ModAPI.mouseListener);

    // ---- graphics: quality, sharpen filter, scale mode
    ModAPI.gfx = {};
    ModAPI.gfx.quality = null;     // null = leave the game/host quality alone
    ModAPI.gfx.forced = false;
    ModAPI.gfx.sharp = false;
    ModAPI.setQuality = function (q) { ModAPI.gfx.quality = q; ModAPI.gfx.forced = true; _quality = q; };
    ModAPI.sharpen = function (on) {
        ModAPI.gfx.sharp = on;
        if (on) {
            _level0.filters = [new flash.filters.ConvolutionFilter(3, 3, [0, -1, 0, -1, 5, -1, 0, -1, 0], 1, 0)];
        } else {
            _level0.filters = [];
        }
    };
    ModAPI.setScale = function (m) { Stage.scaleMode = m; };

    // ---- mods
    ModAPI.register = function (info) {
        ModAPI.mods[info.name] = info;
        ModAPI.modList.push(info);
        ModAPI.log("registered " + info.name);
        if (info.onRegister) { info.onRegister(); }
    };
    ModAPI.trim = function (s) {
        while (s.length > 0 && (s.charAt(s.length - 1) == "\r" || s.charAt(s.length - 1) == " " || s.charAt(s.length - 1) == "\t")) {
            s = s.substring(0, s.length - 1);
        }
        return s;
    };
    ModAPI.loadMod = function (path) {
        ModAPI.count++;
        var mc = ModAPI.newClip(ModAPI.top, "mod_" + ModAPI.count, 0, 0);
        mc.loadMovie(path);
        ModAPI.log("loading " + path);
    };

    // ---- network: talk to server plugins (see the SDK chapter "Server plugins")
    // ModAPI.net.send(pluginId, "<tag a=\"1\"/>", bid)   ModAPI.net.on(pluginId, "tag", function (node, bid) { ... })
    ModAPI.net = {};
    ModAPI.net.hs = {};
    ModAPI.net.hooked = false;
    ModAPI.net.on = function (pid, tag, fn) {
        var k = pid + ":" + tag;
        if (!ModAPI.net.hs[k]) { ModAPI.net.hs[k] = []; }
        ModAPI.net.hs[k].push(fn);
    };
    ModAPI.net.service = function () {
        var a = _level0.ArkOne;
        if (!a || !a.aServiceList) { return null; }
        var i = 0;
        while (i < a.aServiceList.length) {
            if (a.aServiceList[i].bOnline) { return a.aServiceList[i]; }
            i++;
        }
        return null;
    };
    ModAPI.net.online = function () { return ModAPI.net.service() != null; };
    ModAPI.net.send = function (pid, msg, bid) {
        var s = ModAPI.net.service();
        if (!s) { return false; }
        if (bid == undefined) { bid = "0"; }
        s.send(msg, "" + pid, "" + bid);
        return true;
    };
    ModAPI.net.incoming = function (handler, node) {
        var p = ("" + handler).split("_");                 // "h40_0": the name of the packet
        if (p[0].charAt(0) == "h") { p[0] = p[0].substring(1); }
        var l = ModAPI.net.hs[p[0] + ":" + node.nodeName];
        if (!l) { return; }
        var i = 0;
        while (i < l.length) { l[i](node, p[1]); i++; }
    };
    // ---- automatic login: the player is online on the current server (the built-in local one by default) without any registration.
    // On its own the game only tests the server with a guest login and disconnects at once; the online screens (Angus' Lab, chat, friends,
    // multiplayer games) then ask to register a unique name. Here the profile name is used as the account; the login steps are the game's own (popup_login).
    ModAPI.net.auto = false;         // true: this session was opened by autoLogin (not by a registered account)
    ModAPI.net.next = 0;
    ModAPI.net.tries = 0;
    ModAPI.net.asGuest = false;
    ModAPI.net.store = function (k) { return utils.storages.CStaticStorage.getData(k); };
    ModAPI.net.user = function () {
        var a = _level0.ArkOne;
        if (!a) { return null; }
        return a.oUser;
    };
    ModAPI.net.logged = function () {
        var u = ModAPI.net.user();
        return (u && u.logged) ? true : false;
    };
    ModAPI.net.inGame = function () {
        return (_level0.User && _level0.User.data_xml && _level0.toolBar_mc._visible && _level0.screenMng_mc.screen_array.length > 0) ? true : false;
    };
    ModAPI.net.onLogin = function (doc) {
        var a = _level0.ArkOne;
        var code = "" + doc.attributes.r;
        ModAPI.log("net: login answer " + code + " as " + doc.attributes.n);
        if (code != "0") {
            // 1: the previous connection of this name is still closing, try again.  Else the name is taken or unknown on that server: play there as a guest
            ModAPI.net.auto = false;
            if (code != "1" || ModAPI.net.tries >= 3) { ModAPI.net.asGuest = true; }
            ModAPI.net.next = getTimer() + 2000;
            return;
        }
        ModAPI.net.auto = true;
        ModAPI.net.tries = 0;
        a.oUser.guest = 0;
        a.onAnotherLogin = _level0.onAnotherLogin;
        _level0.createUserPlugin();
        _level0.UserPlugin.sendBuddyListRequest();
        var tb = _level0.toolBar_mc;
        tb.chatMng_mc.setStatus(tb.chatMng_mc.getStatus());
        tb.online_mc._visible = true;
        tb.initChatBtn();
        ModAPI.emit("login", a.oUser.login);
    };
    // the password of the automatic login: made once, kept with the mods' settings. The server gives the name to whoever brought it first.
    ModAPI.net.key = function () {
        var so = SharedObject.getLocal("fk_account");
        if (!so.data.key) {
            var abc = "abcdefghijklmnopqrstuvwxyz0123456789";
            var k = "fk-";
            var i = 0;
            while (i < 24) { k += abc.charAt(Math.floor(Math.random() * 36)); i++; }
            so.data.key = k;
            so.flush();
        }
        return so.data.key;
    };
    ModAPI.net.autoLogin = function () {
        var a = _level0.ArkOne;
        if (!a || !a.oUser || a.oUser.logged || !ModAPI.net.inGame()) { return; }
        if (!ModAPI.net.store("server_enabled") || getTimer() < ModAPI.net.next || ModAPI.net.tries >= 6) { return; }
        ModAPI.net.tries++;
        ModAPI.net.next = getTimer() + 8000;
        a.onUserLogin = ModAPI.net.onLogin;
        if (ModAPI.net.asGuest) { _level0.connectArkone({ guest: 1 }); }
        else { _level0.connectArkone({ login: "" + _level0.User.sName, password: ModAPI.net.key(), guest: 0 }); }
    };
    // While autoLogin is in charge the profile stays a purely local save: the game must not synchronise it with the server copy.
    ModAPI.net.localSave = function (obj, name) {
        var orig = obj[name];
        if (!orig) { return; }
        obj[name] = function (x, y, z) {
            var u = ModAPI.net.user();
            var hide = ModAPI.net.auto && u && u.guest == 0;
            if (hide) { u.guest = 1; }
            var r = orig.call(this, x, y, z);
            if (hide) { u.guest = 0; }
            return r;
        };
    };
    ModAPI.net.patch = function () {
        var cu = _global.CUser.prototype;
        if (ModAPI.net.patched || !cu || !cu.checkProfileUser || !_level0.userLogout || !_level0.popupMng_mc.openSmartPopup) { return; }
        ModAPI.net.patched = true;
        ModAPI.net.localSave(cu, "checkProfileUser");
        ModAPI.net.localSave(_level0, "userLogout");
        var reg = cu.hasWebRegistration;
        cu.hasWebRegistration = function () {
            if (ModAPI.net.auto && ModAPI.net.logged()) { return true; }
            return reg.call(this);
        };
        // "Would you like to create a unique Funkey name?" at every login: answer "no" at once (registering stays possible from the options)
        var pm = _level0.popupMng_mc;
        var osp = pm.openSmartPopup;
        pm.openSmartPopup = function (type, params) {
            var ce = params.closeEvent;
            if (type == "web_registration" && ce.method == "localLogin") {
                ce.owner.localLogin(ce.args[0]);
                return null;
            }
            if (type == "web_registration" && ce.method == "openSmartPopup") { return osp.call(this, ce.args[0], ce.args[1]); }   // "create player": same question
            return osp.call(this, type, params);
        };
        var out = _level0.forceUserLogout;
        _level0.forceUserLogout = function () {
            var r = out.call(this);
            ModAPI.net.auto = false;
            ModAPI.net.asGuest = false;
            ModAPI.net.tries = 0;
            ModAPI.net.next = getTimer() + 1500;
            return r;
        };
    };
    // ---- Angus Manor: the elevator only opens with a keystone. The game gives one when the player uses a familiar together with the matching normal Funkey,
    // and never says so (the door just stays shut). Here every familiar the player owns brings its keystone when he enters the manor.
    ModAPI.keystones = {};
    ModAPI.keystones.screen = null;
    ModAPI.keystones.wait = 0;
    ModAPI.keystones.give = function () {
        var u = _level0.User;
        var x = utils.xml.CXMLUtils;                                  // <profile><trunk><familiars><familiar id=""/>
        var tr = x.findChildByName(u.data_xml, "trunk", true);
        var t = null;
        if (tr) { t = x.findChildByName(tr, "familiars", true); }
        var n = u.getArtefact("keystone").length;
        var added = 0;
        var i = 0;
        while (t && i < t.childNodes.length && n + added < 27) {      // the panel has 27 buttons
            var id = t.childNodes[i].attributes.id;
            if (id && u.getArtefact("keystone", id).length == 0) {
                u.setArtefact("keystone", id, { rid: "", a: "1" });
                if (u.getStats("keystone", { id: id }) == null) { u.addStats("keystone", { id: id, cnt: 1, used: 0 }); }
                added++;
            }
            i++;
        }
        if (added > 0) {
            u._Trunk.updateActiveObjects();          // the door listens to this
            ModAPI.log("keystones: +" + added);
        }
        return n + added;
    };
    ModAPI.keystones.tick = function () {
        if (!ModAPI.net.inGame()) { return; }
        var z = _level0.screenMng_mc.getScreenByType("hall");                                              // on foot, through the skyscraper of Funkeystown
        if (!z || z.oParams.id != "ssl") { z = _level0.screenMng_mc.getScreenByType("zone"); }             // teleported from the mod menu
        if (!z || !z.oParams || z.oParams.id != "ssl") { ModAPI.keystones.screen = null; return; }
        if (ModAPI.keystones.screen != z.oParams) { ModAPI.keystones.screen = z.oParams; ModAPI.keystones.wait = 0; }
        ModAPI.keystones.wait++;
        if (ModAPI.keystones.wait % 4 != 0) { return; }
        if (ModAPI.keystones.give() == 0 && ModAPI.keystones.wait == 12) {
            var m = "Ascenseur d'Angus : il faut un familier (en vente au labo)";
            if (_global.I18n) { m = I18n.t(m); }
            _level0.toolBar_mc.showMessage(m);
        }
    };
    // ---- gifts of the admin of the server (server/gifts.py): added to the profile, then acknowledged.  Only ever adds something.
    ModAPI.gifts = {};
    ModAPI.gifts.list = [];
    ModAPI.gifts.done = {};
    ModAPI.gifts.said = null;            // the connection that was told that gifts are welcome
    ModAPI.gifts.job = null;
    ModAPI.gifts.t = function (s) { return _global.I18n ? I18n.t(s) : s; };
    ModAPI.gifts.receive = function (node) {
        var id = node.attributes.id;
        if (ModAPI.gifts.done[id] == 2) { ModAPI.net.send(13, '<gvok id="' + id + '"/>'); return; }
        if (ModAPI.gifts.done[id]) { return; }
        ModAPI.gifts.done[id] = 1;
        ModAPI.gifts.list.push(node);
    };
    ModAPI.gifts.addItems = function (id, n) {
        var u = _level0.User;
        if (!u._DataMng.getItemData(id)) { return 0; }
        var had = u.findItem(id) != null;
        u.addItem(id, had ? n : 1);                      // the game gives one, whatever the number, when the player had none
        if (!had && n > 1) { u.addItem(id, n - 1); }
        return n;
    };
    ModAPI.gifts.open = function (node) {
        var a = node.attributes;
        var u = _level0.User;
        var j = { id: a.id, text: a.t, coins: Number(a.c), nuts: Number(a.n), ids: [], qty: [], k: 0, items: 0, fam: 0 };
        var i = 0;
        var p = null;
        if (a.i) {
            var l = a.i.split(",");
            while (i < l.length) { p = l[i].split(":"); j.ids.push(p[0]); j.qty.push(Number(p[1])); i++; }
        }
        if (a.all && _global.CheatMenu) {
            i = 0;
            while (i < CheatMenu.ids.length) {
                if (!u.findItem(CheatMenu.ids[i])) { j.ids.push(CheatMenu.ids[i]); j.qty.push(1); }
                i++;
            }
        }
        if (a.f) {
            l = a.f.split(",");
            i = 0;
            while (i < l.length) {
                p = u._DataMng.getFamiliarData(l[i]);
                if (p && !u._Trunk.findFamiliar(l[i])) { u._Trunk.addFamiliar({ id: l[i], time: 2147483647, data: p }); j.fam++; }        // for good
                i++;
            }
        }
        if (j.coins > 0) { ModAPI.addMoney(j.coins); }
        if (j.nuts > 0) { ModAPI.setCoconuts(ModAPI.getCoconuts() + j.nuts); }
        return j;
    };
    ModAPI.gifts.finish = function (j) {
        var t = [];
        ModAPI.saveProfile();
        ModAPI.gifts.done[j.id] = 2;
        ModAPI.net.send(13, '<gvok id="' + j.id + '"/>');
        if (j.coins > 0) { t.push(j.coins + ModAPI.gifts.t(" pièces")); }
        if (j.nuts > 0) { t.push(j.nuts + ModAPI.gifts.t(" noix de coco")); }
        if (j.items > 0) { t.push(j.items + ModAPI.gifts.t(" objets")); }
        if (j.fam > 0) { t.push(j.fam + ModAPI.gifts.t(" familiers")); }
        var m = "";
        if (t.length > 0) { m = ModAPI.gifts.t("Tu as reçu : ") + t.join(", "); }
        if (j.text) { m = m == "" ? j.text : m + "\n" + j.text; }
        if (m != "") { _level0.popupMng_mc.openPopup("small", m.toUpperCase(), 6); }
        ModAPI.emit("gift", j);
    };
    // ---- phones: only the shop marks the profile "has a phone", and without the mark the phone button stays grey.
    // A phone received any other way (gift of the admin, cheat menu) is marked here.
    ModAPI.phones = {};
    ModAPI.phones.tick = function () {
        var u = _level0.User;
        if (!u || !u.findItem || !u.hasPhone || u.hasPhone()) { return; }
        var ids = [349, 353, 357, 361];
        var letters = "abcdefg";
        var i = 0;
        while (i < ids.length) {
            var k = 0;
            while (k < letters.length) {
                if (u.findItem(ids[i] + letters.charAt(k)) != null) {
                    u.setPhone(true);
                    _level0.toolBar_mc.chatMng_mc.buddiesList_mc.updateButtons();
                    ModAPI.saveProfile();
                    return;
                }
                k++;
            }
            i++;
        }
    };
    ModAPI.gifts.tick = function () {
        if (!ModAPI.net.logged()) { ModAPI.gifts.said = null; return; }
        if (!ModAPI.net.inGame()) { return; }
        var s = ModAPI.net.service();
        if (s && ModAPI.gifts.said != s) { ModAPI.gifts.said = s; ModAPI.net.send(13, "<gvhi/>"); }
        if (!ModAPI.gifts.job && ModAPI.gifts.list.length > 0) { ModAPI.gifts.job = ModAPI.gifts.open(ModAPI.gifts.list.shift()); }
    };
    ModAPI.gifts.work = function () {
        var j = ModAPI.gifts.job;
        if (!j) { return; }
        var n = 0;
        while (j.k < j.ids.length && n < 25) {                 // a few at a time: "all the items" would freeze the game
            j.items += ModAPI.gifts.addItems(j.ids[j.k], j.qty[j.k]);
            j.k++;
            n++;
        }
        if (j.k >= j.ids.length) { ModAPI.gifts.job = null; ModAPI.gifts.finish(j); }
    };
    ModAPI.net.on(13, "gv", ModAPI.gifts.receive);
    ModAPI.net.n = 0;
    // ArkOne (the game's connection) is created after the mods are loaded: hook it as soon as it exists
    ModAPI.net.tick = function () {
        ModAPI.net.n++;
        ModAPI.gifts.work();
        if (ModAPI.net.n % 15 == 0) { ModAPI.net.patch(); ModAPI.net.autoLogin(); ModAPI.keystones.tick(); ModAPI.gifts.tick(); if (ModAPI.net.logged()) { ModAPI.phones.tick(); } }
        var a = _level0.ArkOne;
        if (!a || !a.send2plugin || a.fkHooked) { return; }
        a.fkHooked = true;
        ModAPI.net.hooked = true;
        var orig = a.send2plugin;
        a.send2plugin = function (handler, doc) {
            ModAPI.net.incoming(handler, doc);
            return orig.call(this, handler, doc);
        };
        ModAPI.emit("net");
    };


    // ---- promo codes: ModAPI.addCode("MyCode", 100, ["61d", "78c:2"])  then  ModAPI.redeem("mycode") -> "ok" | "used" | "unknown" | "busy"
    // The prize goes through the game's own promo-code path (popup, sounds, once per profile).
    ModAPI.codes = {};
    ModAPI.addCode = function (code, coins, items) {
        ModAPI.codes[("" + code).toLowerCase()] = { code: "" + code, coins: coins, items: items };
    };
    ModAPI.hasCode = function (code) { return ModAPI.codes[("" + code).toLowerCase()] != undefined; };
    ModAPI.codeUsed = function (code) {
        var u = _level0.User;
        if (!u || !u.getPromocode) { return false; }
        return u.getPromocode(("" + code).toLowerCase()) != null;
    };
    ModAPI.redeem = function (code) {
        var c = ModAPI.codes[("" + code).toLowerCase()];
        if (!c) { return "unknown"; }
        if (ModAPI.codeUsed(c.code)) { return "used"; }
        var st = utils.storages.CStaticStorage;
        var opt = new XML();
        opt.ignoreWhite = true;
        opt.parseXML("" + st.getData("OPTIONS"));
        var root = opt.firstChild;
        if (!root) { return "busy"; }
        var pc = null;
        var n = root.firstChild;
        while (n != null) {
            if (n.nodeName == "promocodes") { pc = n; }
            n = n.nextSibling;
        }
        if (!pc) { pc = opt.createElement("promocodes"); root.appendChild(pc); }
        var node = opt.createElement("promocode");
        node.attributes.value = c.code;
        if (c.items) {
            var i = 0;
            while (i < c.items.length) {
                var parts = ("" + c.items[i]).split(":");
                var it = opt.createElement("item");
                it.attributes.value = parts[0];
                it.attributes.cnt = (parts[1] ? parts[1] : "1");
                node.appendChild(it);
                i++;
            }
        }
        if (c.coins) {
            var co = opt.createElement("coins");
            co.attributes.value = "" + c.coins;
            node.appendChild(co);
        }
        pc.appendChild(node);
        st.setData("OPTIONS", opt.toString());
        _level0.Promotion.showPromoCodePrize(st.getData("USER_PROFILE_XML"));
        return "ok";
    };

    ModAPI.loadMods = function () {
        var lv = new LoadVars();
        lv.onData = function (src) {
            if (src == undefined) { ModAPI.log("mods/mods.txt not found"); return; }
            var lines = src.split("\n");
            var i = 0;
            while (i < lines.length) {
                var l = ModAPI.trim(lines[i]);
                if (l != "" && l.charAt(0) != "#") { ModAPI.loadMod(l); }
                i++;
            }
        };
        lv.load("mods/mods.txt");
    };

    // ---- engine hooks
    ModAPI.keyListener = {};
    ModAPI.keyListener.onKeyDown = function () { ModAPI.emit("key", Key.getCode()); };
    Key.addListener(ModAPI.keyListener);
    ModAPI.tickAnims = function () {
        var i = 0;
        while (i < ModAPI.anims.length) { ModAPI.anims[i].tick(); i++; }
    };
    ModAPI.top.onEnterFrame = function () { ModAPI.net.tick(); ModAPI.emit("frame"); ModAPI.updateCursor(); ModAPI.tickAnims(); };
    if (_global.CUser) {
        ModAPI.hook(_global.CUser.prototype, "setBalance", null, function (self, r, n, cur) { ModAPI.emit("balance", n, cur); });
    }
    ModAPI.loadMods();
    ModAPI.emit("ready");
    ModAPI.log("ModAPI " + ModAPI.version + " ready");
}
