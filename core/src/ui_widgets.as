// UI widgets: button, toggle, slider, dropdown, search, group/row layout, window.
if (!_global.UI || !UI.widgetsReady) {
    // ---- groups of settings rows: label (+ description) on the left, control on the right
    UI.group = function (parent, name, x, y, w, caption) {
        var g = ModAPI.newClip(parent, name, x, y);
        g.w = w;
        g.y = 0;
        g.rows = [];
        if (caption) {
            UI.dot(g, 6, 8, 2.5, UI.C.accent, 100);
            UI.label(g, "cap", 14, 0, w, caption, 11, UI.C.muted, true, "left");
            g.y = 20;
        }
        g.top = g.y;
        g.bg = ModAPI.newClip(g, "bg", 0, 0);
        // add a row; returns a clip placed at the row, row.W = width
        g.row = function (label, desc, keys) {
            var r = ModAPI.newClip(this, "r" + this.rows.length, 0, this.y);
            r.W = this.w;
            r.H = 42;
            r.keys = (label + " " + desc + " " + keys).toLowerCase();
            r.title = UI.label(r, "t", 14, desc ? 3 : 8, this.w * 0.5, label, 13, UI.C.text, false, "left");
            if (desc) { r.sub = UI.label(r, "d", 14, 20, this.w * 0.55, desc, 10, UI.C.muted, false, "left"); }
            this.rows.push(r);
            this.y += 42;
            return r;
        };
        // draw the card behind the rows (call after adding them)
        g.finish = function () {
            var bg = this.bg;
            bg.clear();
            UI.fill(bg, 0, this.top, this.w, this.y - this.top, 12, UI.C.card, 100);
            UI.stroke(bg, 0, this.top, this.w, this.y - this.top, 12, 1, UI.C.line, 100);
            var i = 1;
            while (i < this.rows.length) {
                UI.hline(bg, 14, this.top + i * 42, this.w - 28, UI.C.line, 100);
                i++;
            }
        };
        return g;
    };

    // ---- button: kind = primary | secondary | ghost | tab | close
    UI.button = function (parent, name, x, y, w, h, label, fn, kind) {
        var b = ModAPI.newClip(parent, name, x, y);
        b.w = w;
        b.h = h;
        b.kind = kind;
        b.fn = fn;
        b.hot = false;
        b.flash = 0;
        b.active = false;
        b.icon = null;
        b.dirty = false;
        if (kind == "tab") { b.txt = UI.label(b, "t", 40, (h - 22) / 2, w - 44, label, 13, 0xFFFFFF, false, "left"); }
        else { b.txt = UI.label(b, "t", 0, (h - 22) / 2, w, label, 12, 0xFFFFFF, true, "center"); }
        b.draw = function () {
            this.clear();
            var w = this.w;
            var h = this.h;
            var k = this.kind;
            var hot = this.hot;
            var tc = UI.C.text;
            if (k == "primary") {
                var c1 = hot ? UI.C.accent2 : UI.C.accent;
                if (this.flash > 0) { c1 = UI.mix(c1, 0xFFFFFF, 0.3); }
                UI.fill(this, 0, 0, w, h, 8, c1, 100);
                tc = 0xFFFFFF;
            }
            if (k == "secondary") {
                var c2 = hot ? UI.C.hover : UI.C.field;
                if (this.flash > 0) { c2 = UI.mix(c2, 0xFFFFFF, 0.12); }
                UI.fill(this, 0, 0, w, h, 8, c2, 100);
                UI.stroke(this, 0, 0, w, h, 8, 1, hot ? UI.C.accent : UI.C.line, 100);
            }
            if (k == "ghost") {
                if (hot) { UI.fill(this, 0, 0, w, h, 8, UI.C.hover, 100); }
                tc = hot ? 0xFFFFFF : UI.C.muted;
                if (this.icon) { UI.icon(this, this.icon, w / 2, h / 2, 6, tc); }
            }
            if (k == "tab") {
                if (this.active) {
                    UI.fill(this, 0, 0, w, h, 9, 0x2A2B3A, 100);
                    UI.fill(this, 0, 9, 3, h - 18, 1.5, UI.C.accent, 100);
                    tc = 0xFFFFFF;
                } else {
                    if (hot) { UI.fill(this, 0, 0, w, h, 9, UI.C.hover, 70); }
                    tc = hot ? UI.C.text : UI.C.muted;
                }
                if (this.icon && this.active) { UI.fill(this, 9, h / 2 - 13, 26, 26, 8, UI.C.accent, 22); }
                if (this.icon) { UI.icon(this, this.icon, 22, h / 2, 8, this.active ? UI.C.accent2 : tc); }
            }
            if (k == "close") {
                if (hot) { UI.fill(this, 0, 0, w, h, 8, UI.C.hover, 100); }
                UI.icon(this, "cross", w / 2, h / 2, 5, hot ? 0xFFFFFF : UI.C.muted);
            }
            this.txt.textColor = tc;
        };
        b.tick = function () {
            var hot = ModAPI.shown(this) && this.hitTest(_level0._xmouse, _level0._ymouse, false);
            if (hot != this.hot || this.flash > 0 || this.dirty) {
                this.hot = hot;
                if (this.flash > 0) { this.flash--; }
                this.dirty = false;
                this.draw();
            }
        };
        b.cb = function () { this.flash = 6; this.dirty = true; this.fn(); };
        ModAPI.buttons.push(b);
        ModAPI.anims.push(b);
        b.draw();
        return b;
    };

    // ---- toggle switch
    UI.toggle = function (parent, name, x, y, on, fn) {
        var t = ModAPI.newClip(parent, name, x, y);
        t.on = on;
        t.pos = on ? 1 : 0;
        t.fn = fn;
        t.hot = false;
        t.draw = function () {
            this.clear();
            UI.fill(this, 0, 0, 38, 20, 10, UI.mix(0x33343F, UI.C.accent, this.pos), 100);
            UI.dot(this, 10 + 18 * this.pos, 10, 7, 0xFFFFFF, 100);
        };
        t.tick = function () {
            var goal = this.on ? 1 : 0;
            if (this.pos != goal) {
                var d = goal - this.pos;
                if (Math.abs(d) < 0.04) { this.pos = goal; } else { this.pos += d * 0.4; }
                this.draw();
            }
        };
        t.cb = function () { this.on = !this.on; this.fn(this.on); };
        t.set = function (v) { this.on = v; };
        ModAPI.buttons.push(t);
        ModAPI.anims.push(t);
        t.draw();
        return t;
    };

    // ---- slider (integer steps). s.value, s.set(v), fn(value) on change
    UI.slider = function (parent, name, x, y, w, min, max, step, val, fn) {
        var s = ModAPI.newClip(parent, name, x, y);
        s.w = w;
        s.min = min;
        s.max = max;
        s.step = step;
        s.value = val;
        s.fn = fn;
        s.hit = ModAPI.newClip(s, "hit", -8, -9);
        s.hit.beginFill(0, 1);
        s.hit.moveTo(0, 0);
        s.hit.lineTo(w + 16, 0);
        s.hit.lineTo(w + 16, 20);
        s.hit.lineTo(0, 20);
        s.hit.endFill();
        s.gfx = ModAPI.newClip(s, "g", 0, 0);
        s.draw = function () {
            var g = this.gfx;
            g.clear();
            var t = (this.value - this.min) / (this.max - this.min);
            UI.fill(g, 0, -3, this.w, 6, 3, 0x33343F, 100);
            if (t > 0) { UI.fill(g, 0, -3, Math.max(6, this.w * t), 6, 3, UI.C.accent, 100); }
            UI.dot(g, this.w * t, 0, 8, 0x000000, 25);
            UI.dot(g, this.w * t, 0, 7, 0xFFFFFF, 100);
        };
        s.set = function (v) {
            this.value = Math.max(this.min, Math.min(this.max, v));
            this.draw();
        };
        s.fromMouse = function () {
            var t = Math.max(0, Math.min(1, this._xmouse / this.w));
            var v = this.min + Math.round(t * (this.max - this.min) / this.step) * this.step;
            if (v != this.value) { this.set(v); this.fn(v); }
        };
        ModAPI.sliders.push(s);
        s.draw();
        return s;
    };

    // ---- dropdown: options = array of strings; fn(index)
    UI.dropdown = function (parent, name, x, y, w, h, options, sel, fn) {
        var d = ModAPI.newClip(parent, name, x, y);
        d.w = w;
        d.h = h;
        d.opts = options;
        d.sel = sel;
        d.fn = fn;
        d.isOpen = false;
        d.hot = false;
        d.head = ModAPI.newClip(d, "head", 0, 0);
        d.val = UI.label(d, "v", 12, (h - 22) / 2, w - 36, options[sel], 12, UI.C.text, false, "left");
        d.list = ModAPI.newClip(d, "list", 0, h + 4);
        d.list._visible = false;
        var lh = 28;
        d.listBg = ModAPI.newClip(d.list, "bg", 0, 0);
        UI.fill(d.listBg, 0, 0, w, options.length * lh + 8, 9, UI.C.field, 100);
        UI.stroke(d.listBg, 0, 0, w, options.length * lh + 8, 9, 1, UI.C.line, 100);
        var i = 0;
        while (i < options.length) {
            var o = UI.button(d.list, "o" + i, 4, 4 + i * lh, w - 8, lh - 2, options[i], function () { this.owner.pick(this.idx); }, "ghost");
            o.owner = d;
            o.idx = i;
            o.txt._x = 8;
            o.txt.autoSize = "left";
            i++;
        }
        d.draw = function () {
            var h = this.head;
            h.clear();
            UI.fill(h, 0, 0, this.w, this.h, 8, this.hot ? UI.C.hover : UI.C.field, 100);
            UI.stroke(h, 0, 0, this.w, this.h, 8, 1, (this.hot || this.isOpen) ? UI.C.accent : UI.C.line, 100);
            UI.icon(h, "chevron", this.w - 16, this.h / 2, 5, UI.C.muted);
        };
        d.pick = function (i) {
            this.sel = i;
            this.val.text = this.opts[i];
            this.close();
            this.fn(i);
        };
        d.open = function () {
            this.isOpen = true;
            this.list._visible = true;
            var up = this;
            var k = 0;
            while (k < 4) {
                up.swapDepths(up._parent.getNextHighestDepth());
                up = up._parent;
                k++;
            }
            ModAPI.modal = this.list;
            ModAPI.modalClose = function () { UI.openDrop.close(); };
            UI.openDrop = this;
            this.draw();
        };
        d.close = function () {
            this.isOpen = false;
            this.list._visible = false;
            if (ModAPI.modal == this.list) { ModAPI.modal = null; }
            this.draw();
        };
        d.cb = function () { if (this.isOpen) { this.close(); } else { this.open(); } };
        d.tick = function () {
            var hot = ModAPI.shown(this) && this.head.hitTest(_level0._xmouse, _level0._ymouse, false);
            if (hot != this.hot) { this.hot = hot; this.draw(); }
        };
        d.headHit = ModAPI.newClip(d, "hh", 0, 0);
        d.headHit.beginFill(0, 1);
        d.headHit.moveTo(0, 0);
        d.headHit.lineTo(w, 0);
        d.headHit.lineTo(w, h);
        d.headHit.lineTo(0, h);
        d.headHit.endFill();
        d.headHit.owner = d;
        d.headHit.cb = function () { this.owner.cb(); };
        ModAPI.buttons.push(d.headHit);
        ModAPI.anims.push(d);
        d.draw();
        return d;
    };

    // ---- search box: fn(text) is called when the text changes
    UI.search = function (parent, name, x, y, w, h, placeholder, fn) {
        var c = ModAPI.newClip(parent, name, x, y);
        UI.fill(c, 0, 0, w, h, 9, UI.C.field, 100);
        UI.stroke(c, 0, 0, w, h, 9, 1, UI.C.line, 100);
        UI.icon(c, "search", 18, h / 2, 6, UI.C.muted);
        c.ph = UI.label(c, "ph", 34, (h - 22) / 2, w - 44, placeholder, 12, UI.C.muted, false, "left");
        ModAPI.depth++;
        var tf = c.createTextField("i", ModAPI.depth, 34, (h - 22) / 2, w - 44, 22);
        var f = new TextFormat();
        f.font = UI.FONT;
        f.size = 12;
        f.color = UI.C.text;
        tf.setNewTextFormat(f);
        tf.type = "input";
        tf.selectable = true;
        tf.text = "";
        c.tf = tf;
        c.last = "";
        c.fn = fn;
        c.tick = function () {
            if (this.tf.text != this.last) {
                this.last = this.tf.text;
                this.ph._visible = (this.last == "");
                this.fn(this.last);
            }
        };
        ModAPI.anims.push(c);
        return c;
    };

    // ---- window: sidebar (sideW) + content, shadowed, draggable, fades. win.side / win.content are your clips.
    UI.window = function (parent, name, x, y, w, h, sideW) {
        var win = ModAPI.newClip(parent, name, x, y);
        win.w = w;
        win.h = h;
        var sh = ModAPI.newClip(win, "shadow", 0, 10);
        UI.fill(sh, 6, 6, w - 12, h - 12, 16, 0x000000, 75);
        sh.filters = [new flash.filters.BlurFilter(26, 26, 2)];
        var bg = ModAPI.newClip(win, "bg", 0, 0);
        win.bg = bg;
        UI.fill(bg, 0, 0, w, h, 14, UI.C.bg, 100);
        bg.beginFill(UI.C.side, 100);
        bg.moveTo(14, 0);
        bg.lineTo(sideW, 0);
        bg.lineTo(sideW, h);
        bg.lineTo(14, h);
        bg.curveTo(0, h, 0, h - 14);
        bg.lineTo(0, 14);
        bg.curveTo(0, 0, 14, 0);
        bg.endFill();
        UI.hline(bg, sideW, 0, 0, 0, 0);
        bg.lineStyle(1, UI.C.line, 100);
        bg.moveTo(sideW, 6);
        bg.lineTo(sideW, h - 6);
        bg.lineStyle(0, 0, 0);
        UI.stroke(bg, 0, 0, w, h, 14, 1, UI.C.line, 100);
        var gl = ModAPI.newClip(win, "glow", sideW, 0);
        gl.beginGradientFill("linear", [UI.C.accent, UI.C.accent, UI.C.bg], [100, 60, 0], [0, 90, 255], { matrixType: "box", x: 0, y: 0, w: w - sideW, h: 3, r: 0 });
        gl.moveTo(0, 0);
        gl.lineTo(w - sideW - 14, 0);
        gl.lineTo(w - sideW - 14, 2);
        gl.lineTo(0, 2);
        gl.endFill();
        bg.onPress = function () { };
        bg.useHandCursor = false;
        win.side = ModAPI.newClip(win, "side", 0, 0);
        win.content = ModAPI.newClip(win, "content", sideW, 0);
        // drag handle = sidebar logo area + the top bar
        var hd = ModAPI.newClip(win, "hd", 0, 0);
        hd.beginFill(0, 1);
        hd.moveTo(0, 0);
        hd.lineTo(w, 0);
        hd.lineTo(w, 58);
        hd.lineTo(0, 58);
        hd.endFill();
        win.hd = hd;
        ModAPI.draggable(hd, win);
        win.closeBtn = UI.button(win, "x", w - 40, 16, 24, 24, "", function () { this.owner.hide(); }, "close");
        win.closeBtn.owner = win;
        win.dockBtn = UI.button(win, "dock", w - 70, 16, 24, 24, "", function () { this.owner.flip(); }, "ghost");
        win.dockBtn.owner = win;
        win.dockBtn.icon = "swap";
        win.dockBtn.dirty = true;
        // docking: scaled panel stuck to the left or right edge of the 800x600 stage
        win.sc = 0.75;
        win.dock = "right";
        win.idle = 78;
        win.ox = 0;
        win.vis = 0;
        win.hv = 100;
        win.blendMode = "layer";
        win.place = function () {
            this._xscale = this.sc * 100;
            this._yscale = this.sc * 100;
            var ex = 0;
            if (ModAPI.ex) { ex = ModAPI.ex; }
            var x = 8 - ex;
            if (this.dock == "right") { x = 800 + ex - this.w * this.sc - 8; }
            this._x = x + this.ox;
            this._y = Math.round((600 - this.h * this.sc) / 2);
        };
        win.flip = function () {
            if (this.dock == "right") { this.dock = "left"; } else { this.dock = "right"; }
            this.place();
        };
        win.opened = true;
        win._alpha = 0;
        win.show = function () { this.opened = true; this._visible = true; };
        win.hide = function () { this.opened = false; };
        win.toggle = function () { if (this.opened) { this.hide(); } else { this.show(); } };
        win.tick = function () {
            var gv = 0;
            if (this.opened) { gv = 100; }
            if (this.vis != gv) {
                var d = gv - this.vis;
                if (Math.abs(d) < 4) { this.vis = gv; } else { this.vis += d * 0.3; }
            }
            var over = false;
            if (this.opened) {
                over = this.bg.hitTest(_level0._xmouse, _level0._ymouse, false);
                if (ModAPI.modal || ModAPI.dragging || ModAPI.slideActive) { over = true; }
            }
            var gh = this.idle;
            if (over) { gh = 100; }
            if (this.hv != gh) {
                var e = gh - this.hv;
                if (Math.abs(e) < 3) { this.hv = gh; } else { this.hv += e * 0.25; }
            }
            this._alpha = this.vis * this.hv / 100;
            var off = (100 - this.vis) * 0.4;
            if (this.dock == "left") { off = -off; }
            if (off != this.ox) { this._x += off - this.ox; this.ox = off; }
            if (this.vis <= 0 && !this.opened) { this._visible = false; }
        };
        ModAPI.anims.push(win);
        ModAPI.capture(win);
        return win;
    };


    UI.num = function (str) {
        var n = parseInt(str);
        if (isNaN(n)) { return 0; }
        return n;
    };
    UI.widgetsReady = true;
}
