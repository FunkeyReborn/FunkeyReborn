// rufflehost: the bridge between the page that runs Ruffle and the game.
// OpenFK answers the game by SetVariable("msg", xml); in Ruffle the page calls this ExternalInterface callback instead.
_global.RH = {};
RH.msg = function (x) { _level0.msg = x; return "ok"; };
flash.external.ExternalInterface.addCallback("h_msg", null, RH.msg);
// ---- AS3 bridge (player 1 side). The AS2 game talks to the AS3 wrapper (MainAS3.swf) through LocalConnection;
// the AS3 wrapper lives in a second Ruffle player, so the page relays the messages in both directions.
RH.lcIn = function (m, a) {                         // AS3 -> AS2: the page calls this
    var l = _level0.lc_recieve;
    if (l == undefined) { return "nolc"; }
    if (m == "getReady") { l.getReady(); }
    else if (m == "transferData") { l.transferData(a); }
    else if (m == "callMethodAS2") { l.callMethodAS2(a); }
    return "ok";
};
flash.external.ExternalInterface.addCallback("h_lc", null, RH.lcIn);
RH.n = 0;
ModAPI.on("frame", function () {                     // AS2 -> AS3: replace send() of the game's LocalConnection
    RH.n++;
    if (RH.n == 5) {
        var c = _level0.Comm;
        if (c.lc_send) {
            c.lc_send.send = function (ch, m, a) { flash.external.ExternalInterface.call("fk_lc_to_as3", m, a == undefined ? "" : "" + a); return true; };
            RH.patched = true;
        }
    }
});
ModAPI.register({ name: "rufflehost", version: "1.0" });
