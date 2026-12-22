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
    ModAPI.top.onEnterFrame = function () { ModAPI.emit("frame"); ModAPI.updateCursor(); ModAPI.tickAnims(); };
    if (_global.CUser) {
        ModAPI.hook(_global.CUser.prototype, "setBalance", null, function (self, r, n, cur) { ModAPI.emit("balance", n, cur); });
    }
    ModAPI.loadMods();
    ModAPI.emit("ready");
    ModAPI.log("ModAPI " + ModAPI.version + " ready");
}
