// The cribs of the free demo (2009): "Surprise Me" at the Grand Funkey Station shows one of them.
// In the game that button asks Mattel's server for the crib of another player. The demo had 11 pictures of cribs and a small
// viewer instead; core/demo_cribs.py puts them in the game folder. Without them this mod does nothing.
_global.DemoCribs = {};
DemoCribs.tour = false;          // the next visit is one of the demo's cribs

DemoCribs.ready = function () {
    var t = _level0.MsgMng.getMsgById("cribviewer_img0");
    return t != undefined && t != "";
};
// at the station, or from the viewer of a friend's crib: go there as if the server had answered
DemoCribs.go = function () {
    var top = _level0.screenMng_mc.getTop();
    if (top.type == "crib_v") { top.container.container.clickOnLeaveGame(); return; }
    DemoCribs.tour = true;
    top.container.container.correctOpenCrib();
};
DemoCribs.install = function () {
    var s = _level0.screenMng_mc;
    var c = _level0.Comm;
    if (DemoCribs.done || !s || !c || !s.openNewScreen || !c.sendLoadCrib) { return; }
    DemoCribs.done = true;
    c.__sendLoadCrib = c.sendLoadCrib;
    c.sendLoadCrib = function (name) {
        DemoCribs.tour = false;
        if (name == "" && DemoCribs.ready()) { _global.setTimeout(DemoCribs, "go", 600); return; }
        this.__sendLoadCrib(name);
    };
    s.__openNewScreen = s.openNewScreen;
    s.openNewScreen = function (id, params) {
        if (id != "crib_v" || !DemoCribs.tour) { return this.__openNewScreen(id, params); }
        DemoCribs.tour = false;
        var m = this.openScreen("crib_v_mc", "misc/DemoCribViewer.swf");
        m._visible = false;
        m.type = id;
        return m;
    };
};
ModAPI.on("frame", DemoCribs.install);
ModAPI.register({ name: "demo_cribs", version: "1.0" });
