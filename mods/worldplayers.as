// The other players of the server, in the worlds. The game only shows them inside a crib: this sends where I stand
// (server plugin 14, server/world.py) and draws the others of the same zone, the way the game draws the guests of a crib.
_global.WorldPlayers = {};
WorldPlayers.others = {};
WorldPlayers.ids = [];
WorldPlayers.sent = "";
WorldPlayers.n = 0;
WorldPlayers.srv = null;

// the zone on screen, once my Funkey stands in it
WorldPlayers.zone = function () {
    var top = _level0.screenMng_mc.getTop();
    if (!top || top.type != "zone") { return null; }
    var z = top.container.container;
    if (!z || !z.grid_mc || !z.bitty_mc || !z.bitty_mc.node) { return null; }
    return z;
};
WorldPlayers.hide = function (o) {
    if (o.mc) { o.mc.destroy(); o.mc.removeMovieClip(); }
    o.mc = null;
    o.at = "";
};
WorldPlayers.draw = function (o, z) {
    if (!z || o.z != z.oParams.to) { WorldPlayers.hide(o); return; }
    if (!o.mc || o.mc._parent != z || o.mf != o.f) {
        WorldPlayers.hide(o);
        var d = z.BITTY_DEPTH + 60;
        var i = 0;
        while (i < 100 && z.getInstanceAtDepth(d)) { d++; i++; }
        o.mc = z.attachMovie("bot_mc", "fkw_" + o.id, d, { data: _level0.DataMng.getFunkeyData(o.f) });
        if (!o.mc) { return; }
        o.mc.isWalker = false;
        o.mf = o.f;
        _global.setTimeout(o.mc, "initGuest", 200, o.name);
        // in a zone the game loads the picture of a character only on demand (else: a shadow and nothing else)
        _global.setTimeout(o.mc, "loadAvatar", 250, _level0.DataMng.getFunkeyData(o.f).url);
    }
    var at = o.x + ":" + o.y;
    if (o.at == at) { return; }
    var node = z.grid_mc.getNodeAt({ x: o.x, y: o.y });
    if (!node) { return; }
    z.grid_mc.moveToNode(o.mc, node);
    z.grid_mc.setNodeFree(node, o.mc);          // a guest never blocks the way
    o.mc._visible = true;
    o.at = at;
};
WorldPlayers.clear = function () {
    var i = 0;
    while (i < WorldPlayers.ids.length) { WorldPlayers.hide(WorldPlayers.others[WorldPlayers.ids[i]]); i++; }
    WorldPlayers.others = {};
    WorldPlayers.ids = [];
    WorldPlayers.sent = "";
};
WorldPlayers.tick = function () {
    WorldPlayers.n++;
    if (WorldPlayers.n % 4 != 0) { return; }
    var s = ModAPI.net.service();
    if (s != WorldPlayers.srv || !ModAPI.net.logged()) {
        WorldPlayers.srv = s;
        WorldPlayers.clear();
        if (!ModAPI.net.logged()) { return; }
    }
    var z = WorldPlayers.zone();
    var msg = "";
    if (z) {
        var n = z.bitty_mc.node;
        msg = '<wp z="' + z.oParams.to + '" x="' + n.x + '" y="' + n.y + '" f="' + _level0.User.getBittyByte().id + '"/>';
    }
    if (msg != WorldPlayers.sent) {
        var m = msg;
        if (m == "") { m = "<wl/>"; }
        if (ModAPI.net.send(14, m)) { WorldPlayers.sent = msg; }
    }
    var i = 0;
    while (i < WorldPlayers.ids.length) { WorldPlayers.draw(WorldPlayers.others[WorldPlayers.ids[i]], z); i++; }
};
ModAPI.net.on(14, "wpm", function (node) {
    var a = node.attributes;
    var o = WorldPlayers.others[a.id];
    if (!o) {
        o = { id: a.id, at: "" };
        WorldPlayers.others[a.id] = o;
        WorldPlayers.ids.push(a.id);
    }
    o.name = a.n;
    o.z = a.z;
    o.f = a.f;
    o.x = Number(a.x);
    o.y = Number(a.y);
});
ModAPI.net.on(14, "wpx", function (node) {
    var o = WorldPlayers.others[node.attributes.id];
    if (o) { o.z = ""; WorldPlayers.hide(o); }
});
ModAPI.on("frame", function () { WorldPlayers.tick(); });
