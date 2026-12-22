// Widescreen HUD.
// The game is 800x600 and Flash letterboxes it in a wide window, which leaves the HUD (name, coins,
// side buttons) in the middle of the screen. This mod pushes the HUD to the real window edges.
//
// How (no masks, nothing that can paint the screen black):
//  - build.py renames the toolbar's top-bar drawing to toolBar_mc.__bar_mc (and __bar2_mc).
//  - the mod hides __bar_mc and draws a snapshot of it in two halves at the window edges,
//    with the translucent middle column stretched between them.
//  - named HUD clips are shifted left/right; their original position is restored when the
//    HUD is hidden or when the option is off.
_global.Wide = {};
Wide.on = true;           // option (menu F8 > Graphismes > HUD sur les bords)
Wide.ex = 0;              // extra width on each side of the 800 px stage, in stage pixels
Wide.minEx = 60;          // below this the window is close to 4:3: do nothing
Wide.K = 3;               // snapshot resolution factor
Wide.n = 0;
Wide.L = "name_txt,head_mc,online_mc,chat_btn,familiar_mc,mainMenu_btn,hud2_mc,btnMyStaff,mcBtn,i,back2_btn".split(",");
Wide.R = "balance_txt,coconut_mc,volume_btn,volumeTab_mc,btnCrib,btnMap,mcBtnBg,back3_btn,__bar2_mc".split(",");

// ---- window size: Flash keeps scaling (showAll); flip to noScale for an instant to read it
Wide.measure = function () {
    if (Stage.scaleMode != "showAll") { return; }
    Stage.scaleMode = "noScale";
    var sw = Stage.width;
    var sh = Stage.height;
    Stage.scaleMode = "showAll";
    if (!(sw > 0) || !(sh > 0)) { return; }
    var s = Math.min(sw / 800, sh / 600);
    var ex = Math.max(0, (sw / s - 800) / 2);
    if (Math.abs(ex - Wide.ex) > 0.5) {
        Wide.ex = ex;
        ModAPI.ex = ex;
        ModAPI.emit("wide");
    }
};

// ---- move a clip by d from its own position; if the game moved it meanwhile, start from there
Wide.shift = function (c, d) {
    if (!c) { return; }
    if (c._wl == undefined || c._x != c._wx) { c._wl = 0; }
    if (c._wl != d) { c._x += d - c._wl; c._wl = d; }
    c._wx = c._x;
};

// ---- the replacement bar: lives on _level0 between the screens (depth 1) and the toolbar (depth 3)
Wide.build = function () {
    var K = Wide.K;
    var w = _level0.createEmptyMovieClip("__wbar", -16382);
    Wide.wb = w;
    Wide.bmL = new flash.display.BitmapData(400 * K, 127 * K, true, 0);
    Wide.bmR = new flash.display.BitmapData(400 * K, 127 * K, true, 0);
    Wide.bmM = new flash.display.BitmapData(1, 127 * K, true, 0);
    Wide.pl = w.createEmptyMovieClip("l", 1);
    Wide.pr = w.createEmptyMovieClip("r", 2);
    Wide.pm = w.createEmptyMovieClip("m", 3);
    Wide.pl.attachBitmap(Wide.bmL, 1, "auto", true);
    Wide.pr.attachBitmap(Wide.bmR, 1, "auto", true);
    Wide.pm.attachBitmap(Wide.bmM, 1, "auto", false);
    Wide.pl._xscale = 100 / K;
    Wide.pl._yscale = 100 / K;
    Wide.pr._xscale = 100 / K;
    Wide.pr._yscale = 100 / K;
    Wide.pm._yscale = 100 / K;
    // invisible click catchers under the moved ornaments (otherwise clicks walk the Funkey there)
    Wide.cl = Wide.catcher(w, "cl", 4);
    Wide.cr = Wide.catcher(w, "cr", 5);
    w._visible = false;
};
Wide.catcher = function (w, name, d) {
    var c = w.createEmptyMovieClip(name, d);
    c.beginFill(0, 0);
    c.moveTo(0, 0); c.lineTo(100, 0); c.lineTo(100, 121); c.lineTo(0, 121); c.lineTo(0, 0);
    c.endFill();
    c.onPress = function () { };
    c.useHandCursor = false;
    return c;
};
Wide.snapshot = function (bar) {
    var K = Wide.K;
    var bd = new flash.display.BitmapData(800 * K, 127 * K, true, 0);
    bar._visible = true;
    bd.draw(bar, new flash.geom.Matrix(K, 0, 0, K, 0, 0));
    Wide.bmL.copyPixels(bd, new flash.geom.Rectangle(0, 0, 400 * K, 127 * K), new flash.geom.Point(0, 0));
    Wide.bmR.copyPixels(bd, new flash.geom.Rectangle(400 * K, 0, 400 * K, 127 * K), new flash.geom.Point(0, 0));
    Wide.bmM.copyPixels(bd, new flash.geom.Rectangle(400 * K - 2, 0, 1, 127 * K), new flash.geom.Point(0, 0));
    bd.dispose();
    Wide.snapped = bar;
};

Wide.apply = function (tb, off) {
    var i = 0;
    while (i < Wide.L.length) { Wide.shift(tb[Wide.L[i]], 0 - off); i++; }
    i = 0;
    while (i < Wide.R.length) { Wide.shift(tb[Wide.R[i]], off); i++; }
    var bar = tb.__bar_mc;
    if (!bar) { Wide.wb._visible = false; return; }
    if (off > 0) {
        if (Wide.snapped != bar) { Wide.snapshot(bar); }
        bar._visible = false;
        Wide.pl._x = 0 - off;
        Wide.pr._x = 400 + off;
        Wide.pm._x = 400 - off - 0.5;
        Wide.pm._xscale = (2 * off + 1) * 100;
        Wide.cl._x = 0 - off - 40;
        Wide.cl._xscale = off + 40;
        Wide.cr._x = 800;
        Wide.cr._xscale = off + 40;
        Wide.wb._visible = true;
    } else {
        bar._visible = true;
        Wide.wb._visible = false;
    }
};

// the zone's walk-click button (Zone.swf root._btn) is 800 px wide: stretch it over the margins too
Wide.rel = function () {
    var z = this.zr;
    if (!z) { z = this._parent; }
    var x = z._xmouse;
    var y = z._ymouse;
    var c = z.container;
    var msg = "[wide] clic x=" + Math.round(x) + " y=" + Math.round(y);
    if (!c) { msg += " PAS DE CONTAINER"; }
    else {
        var bt = c.bitty_mc;
        msg += " actif=" + bt.isActive + " guide=" + bt.isGuided;
        var nd = c.grid_mc.getNodeAtCrd({ x: x, y: y });
        if (nd) { msg += " case=" + nd.x + ":" + nd.y + " libre=" + (nd.path ? "oui" : "non"); }
        else { msg += " case=aucune"; }
        c.onMouseRelease(x, y);
    }
    Wide.log(msg);
};
Wide.log = function (m) {
    if (_global.CLogger && _global.CLogger.trace) { _global.CLogger.trace(m); }
};
Wide.clickArea = function (off) {
    var sm = _level0.screenMng_mc;
    if (!sm) { return; }
    var sa = sm.screen_array;
    var i = 0;
    while (i < sa.length) {
        var b = sa[i].container._btn;
        if (b) {
            // the game reads the click in the button's own coordinates (this._xmouse): once the button
            // is stretched they are wrong, so read them in the zone's coordinates instead
            if (b.onRelease != Wide.rel) { b.onRelease = Wide.rel; b.zr = sa[i].container; Wide.log("[wide] bouton de marche pris en charge"); }
            // hit-only button: Flash reports _width = 0, its real size is 800 x 600 (Zone.swf char 48)
            var nx = 0 - off;
            var sc = (800 + 2 * off) / 800 * 100;
            if (b._x != nx || Math.abs(b._xscale - sc) > 0.01) {
                b._x = nx;
                b._xscale = sc;
            }
        }
        i++;
    }
};

// Each zone only switches its characters (bots) and objects on inside a "visible area" (Zone.visibleAreaWidth x
// visibleAreaHeight, 900 x 650 in a hall), centred on the 4:3 screen.  In a wide window the margins show more of the
// map than that, so Funkeys standing there stayed switched off (only their shadow showed).  Widen the area.
Wide.visible = function (ex) {
    var sm = _level0.screenMng_mc;
    if (!sm) { return; }
    var sa = sm.screen_array;
    var i = 0;
    while (i < sa.length) {
        var z = sa[i].container;
        if (z && z.createVisibleArea && z.visibleAreaWidth > 0) {
            if (z._vw0 == undefined) { z._vw0 = z.visibleAreaWidth; }
            var w = z._vw0 + Math.ceil(2 * ex);
            if (z.visibleAreaWidth != w) {
                z.visibleAreaWidth = w;
                z.createVisibleArea();
                z.setVisibleArea();
            }
        }
        i++;
    }
};

Wide.tick = function () {
    Wide.n++;
    if (Wide.n % 30 == 1) { Wide.measure(); }
    var tb = _level0.toolBar_mc;
    if (!tb) { if (Wide.wb) { Wide.wb._visible = false; } return; }
    if (!Wide.wb) { Wide.build(); }
    var off = 0;
    if (Wide.on && Wide.ex >= Wide.minEx && tb._visible) { off = Wide.ex; }
    Wide.apply(tb, off);
    var co = 0;
    if (Wide.on && Wide.ex >= Wide.minEx) { co = Wide.ex + 2; }
    Wide.clickArea(co);
    Wide.visible(co);
};

ModAPI.on("frame", Wide.tick);
ModAPI.register({ name: "widescreen", version: "2.1" });
