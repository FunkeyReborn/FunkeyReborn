// harness: test hook used ONLY by the Ruffle test bench (never installed in the real game).
// It exposes JavaScript callbacks so a test script can look inside the running game.
_global.H = {};
H.res = function (p) {
    var parts = ("" + p).split(".");
    var o = _level0;
    var i = 0;
    if (parts[0] == "_global") { o = _global; i = 1; }
    while (i < parts.length) {
        if (parts[i] != "" && parts[i] != "_level0") { o = o[parts[i]]; }
        i++;
    }
    return o;
};
H.show = function (v) {
    var t = typeof v;
    if (t == "movieclip") { return "[clip " + v._target + "]"; }
    if (t == "object") { return "[object]"; }
    if (t == "function") { return "[function]"; }
    return "" + v;
};
// answer from the "host" (what OpenFK does with SetVariable("msg", ...))
H.msg = function (x) { _level0.msg = x; return "ok"; };
H.get = function (p) { return H.show(H.res(p)); };
H.set = function (p, v) {
    var i = p.lastIndexOf(".");
    var o = H.res(p.substring(0, i));
    o[p.substring(i + 1)] = v;
    return "ok";
};
// children / members:  name:type|name:type...
H.list = function (p) {
    var o = H.res(p);
    var r = "";
    for (var k in o) { r += k + ":" + typeof o[k] + "|"; }
    return r;
};
// geometry of a clip
H.info = function (p) {
    var c = H.res(p);
    return "x=" + c._x + " y=" + c._y + " w=" + c._width + " h=" + c._height + " sx=" + c._xscale + " sy=" + c._yscale + " vis=" + c._visible + " alpha=" + c._alpha + " frame=" + c._currentframe + "/" + c._totalframes + " mx=" + c._xmouse + " my=" + c._ymouse;
};
H.call = function (p, m, a, b, c) {
    var o = H.res(p);
    return H.show(o[m](a, b, c));
};
// count raw mouse events seen by Flash (to check that clicks reach the game)
H.md = 0; H.mu = 0;
Mouse.addListener({ onMouseDown: function () { H.md++; }, onMouseUp: function () { H.mu++; } });
// keys: the mod menu listens to the same event
H.key = function (code) { ModAPI.emit("key", code); return "ok"; };
flash.external.ExternalInterface.addCallback("h_msg", null, H.msg);
flash.external.ExternalInterface.addCallback("h_get", null, H.get);
flash.external.ExternalInterface.addCallback("h_set", null, H.set);
flash.external.ExternalInterface.addCallback("h_list", null, H.list);
flash.external.ExternalInterface.addCallback("h_info", null, H.info);
flash.external.ExternalInterface.addCallback("h_call", null, H.call);
flash.external.ExternalInterface.addCallback("h_key", null, H.key);
ModAPI.register({ name: "harness", version: "1.0" });
