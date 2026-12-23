// Funkey Tools: the game makers of Ace and Mulch from anywhere, and iFunk (music), the Tools figure Mattel never released.
// The launcher answers the rest: shared games (launcher.py, server/levels.py), songs (ifunk.py). Notes: docs/FUNKEY_TOOLS.md
_global.FunkeyTools = { on: false, lists: {}, names: {}, at: {}, cur: null, song: "", key: "" };
FunkeyTools.tr = function (s) {
    if (_global.I18n) { return I18n.t(s); }
    return s;
};
FunkeyTools.page = function (fn, a, b, c) { return flash.external.ExternalInterface.call(fn, a, b, c); };

// ---- the game makers.  Answer: "" = opened, or the reason why not
FunkeyTools.open = function (id) {
    var g = _level0.DataMng.getGameData(id);
    var top = _level0.screenMng_mc.getTop();
    if (!g || !_level0.User.data_xml || !top) { return "game"; }
    if (top.type == "game" || _level0.popupMng_mc.getPopupByType("ug_game") != null) { return "busy"; }
    _level0.popupMng_mc.openSmartPopup("ug_game", { room: g, id: id, jammer: null, familiar: null, zoneid: top.sId, roomid: top.sId });
    return "";
};

// ---- iFunk
// which playlist: the one of the Funkey if it has one (all its colours share it), else the one of everybody
FunkeyTools.funkey = function () {
    var n = _level0.User.oBittyByte.name;
    if (!n) { return "*"; }
    return n.split("|").join(" ").split("=").join(" ").split(";").join(" ");
};
FunkeyTools.list = function () {
    var l = this.lists[this.funkey()];
    if (!l || l.length == 0) { l = this.lists["*"]; }
    if (!l) { l = []; }
    return l;
};
FunkeyTools.playing = function () {
    if (!this.on || this.song == "") { return ""; }
    return this.names[this.song];
};
// from the page: "1" or "", "name=id,id;name=id", "id=title|id=title"
FunkeyTools.set = function (on, lists, names) {
    var t = FunkeyTools;
    var was = t.list().join(",");
    var wasOn = t.on;
    t.on = (on == "1");
    t.lists = {};
    t.names = {};
    var a = lists.split(";");
    var i = 0;
    while (i < a.length) {
        var p = a[i].indexOf("=");
        if (p > 0 && a[i].length > p + 1) { t.lists[a[i].substring(0, p)] = a[i].substring(p + 1).split(","); }
        i++;
    }
    a = names.split("|");
    i = 0;
    while (i < a.length) {
        p = a[i].indexOf("=");
        t.names[a[i].substring(0, p)] = a[i].substring(p + 1);
        i++;
    }
    if (wasOn != t.on || (t.on && was != t.list().join(","))) { t.restart(); }
    ModAPI.emit("ifunk");
    return "ok";
};
// the music of the open screen starts again, with or without iFunk
FunkeyTools.restart = function () {
    this.song = "";
    var m = this.cur;
    if (m && m.fkLink && m._parent) { m.init(m.fkLink); }
};
FunkeyTools.turn = function (on) { this.page("fk_ifunk_turn", on ? "1" : ""); };
FunkeyTools.panel = function () { this.page("fk_ifunk_open", "list", this.funkey(), ""); };
FunkeyTools.next = function () { if (this.on) { this.restart(); } };
FunkeyTools.pickNext = function () {
    var l = this.list();
    if (l.length == 0) { return ""; }
    var k = l.join(",");
    var n = this.at[k];
    if (n == undefined || n >= l.length) { n = 0; }
    this.at[k] = n + 1;
    return l[n];
};
// class CMusic plays the music of the zones, the crib and the shops
FunkeyTools.patch = function () {
    var c = _global.CMusic.prototype;
    c.fkInit = c.init;
    c.fkStart = c.startMusic;
    c.init = function (link) {
        this.fkSong = "";
        this.sound_snd.onSoundComplete = null;
        // the mini-games, the fights and the short jingles keep their own music
        if (link == undefined || _level0.screenMng_mc.getTop().type == "game" || link.indexOf("henchman") == 0 || link.toLowerCase().indexOf("sting") >= 0) { this.fkInit(link); return; }
        this.fkLink = link;
        FunkeyTools.cur = this;
        var id = "";
        if (FunkeyTools.on) { id = FunkeyTools.pickNext(); }
        FunkeyTools.song = id;
        ModAPI.emit("ifunk");
        if (id == "") { this.fkInit(link); return; }
        this.fkSong = id;
        this.setVolume(0);
        this.sound_snd.loadSound("__ifunk/" + id + ".mp3");
    };
    c.startMusic = function () {
        if (!this.fkSong) { this.fkStart(); return; }
        this.bStarting = true;
        this.setVolume(this.root.User.getMusicVolume());
        this.sound_snd.stop();
        this.sound_snd.onSoundComplete = function () { this.owner.init(this.owner.fkLink); };
        this.sound_snd.start(0, 1);
        this.bStarting = false;
    };
};

// ---- a song for a game: a button on the picture of the selected game, in the workshop
FunkeyTools.sceneSong = function (level) {
    var c = level.firstChild.firstChild.childNodes;
    var i = 0;
    while (i < c.length) {
        if (c[i].nodeName == "musicSoundResourceId") { return c[i]; }
        i++;
    }
    return null;
};
FunkeyTools.workshop = function () {
    var pop = _level0.popupMng_mc.getPopupByType("ug_game").content_mc;
    var code = pop.code_mc;
    if (!code) { return; }
    // "Play games", "Share"... need Mattel's web registration in the original; here the connection to the server is enough
    if (!code.fkPatched && code.isAgoraEnabled) {
        code.fkPatched = true;
        code.isAgoraEnabled = function () { return ModAPI.net.logged(); };
        // a double click opened the game twice, and neither of them started
        code.fkOpenGame = code.openGame;
        code.openGame = function (xml, type) {
            if (this.fkLast && getTimer() - this.fkLast < 5000) { return; }
            this.fkLast = getTimer();
            this.fkOpenGame(xml, type);
        };
    }
    if (code.fkLogged != ModAPI.net.logged()) { code.fkLogged = ModAPI.net.logged(); code.setBtnEnabled(); }
    var lv = code.gamePrev_arr[code.select_num].data_xml;
    var node = null;
    if (pop._currentframe == 12 && lv && lv.attributes.n) { node = this.sceneSong(lv); }
    var b = pop.fkSong;
    if (!node) { if (b) { b._visible = false; } return; }
    if (!b) {
        b = UI.button(pop, "fkSong", 464, 266, 252, 26, "", function () {
            var n = FunkeyTools.sceneSong(FunkeyTools.lv);
            FunkeyTools.page("fk_ifunk_open", "pick", "", n.firstChild.nodeValue);
        }, "primary");
    }
    b._visible = true;
    this.lv = lv;
    var id = node.firstChild.nodeValue;
    var t = "";
    if (id.indexOf("ifunk-") == 0) { t = this.names[id.substring(6)]; }
    if (!t) { t = this.tr("celle du jeu"); }
    t = this.tr("Musique : ") + t;
    if (t.length > 34) { t = t.substring(0, 32) + "..."; }
    if (b.txt.text != t) { b.txt.text = t; }
};
FunkeyTools.pick = function (id) {
    var code = _level0.popupMng_mc.getPopupByType("ug_game").content_mc.code_mc;
    var node = FunkeyTools.sceneSong(FunkeyTools.lv);
    if (!code || !node) { return "no"; }
    if (id == "") { node.firstChild.nodeValue = "sound-music"; } else { node.firstChild.nodeValue = "ifunk-" + id; }
    // the same thing as when the game was changed in the editor: saved, and sent again if it is shared
    code.newGame_btn = false;
    code.onEditGame("save");
    return "ok";
};

// "Please wait... Loading": the answer can come before this window is loaded (Mattel's server was slower), it then stayed open for ever
FunkeyTools.loading = function () {
    var pm = _level0.popupMng_mc;
    if (!pm.closeLoadScreen) { return; }
    if (!pm.fkClose) {
        pm.fkClose = pm.closeLoadScreen;
        pm.fkOpen = pm.openLoadScreen;
        pm.openLoadScreen = function () { this.fkWait = false; this.fkOpen(); };
        pm.closeLoadScreen = function () {
            var w = this.getPopupByType("load_screen");
            this.fkWait = (w != null && !w.content_mc.code_mc.setCloseTimer);
            if (!this.fkWait) { this.fkClose(); }
        };
    }
    if (pm.fkWait) { pm.closeLoadScreen(); }
};

FunkeyTools.n = 0;
ModAPI.on("frame", function () {
    var t = FunkeyTools;
    t.n++;
    if (!t.patched && _global.CMusic.prototype.startMusic) { t.patched = true; t.patch(); }
    if (t.n % 5 == 0) { t.workshop(); t.loading(); }
    if (t.n % 20 == 0 && t.on) {
        // another Funkey with another playlist
        var k = t.list().join(",");
        if (k != t.key) { var first = (t.key == ""); t.key = k; if (!first) { t.restart(); } }
    }
});
flash.external.ExternalInterface.addCallback("h_ifunk", null, FunkeyTools.set);
flash.external.ExternalInterface.addCallback("h_ifunk_pick", null, FunkeyTools.pick);
ModAPI.register({ name: "funkeytools", version: "1.0" });
