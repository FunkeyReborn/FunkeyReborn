// UI base: palette, shapes, line icons, text helpers (global UI). Injected after core.as.
if (!_global.UI) {
    _global.UI = {};
    UI.C = { bg: 0x1A1B20, side: 0x141519, card: 0x1F2026, field: 0x25262E, hover: 0x2A2B35, line: 0x2D2F3A, text: 0xECEDF4, muted: 0x8B8FA5, accent: 0x6C5CFF, accent2: 0x8E7BFF, bad: 0xFF5D6C, ok: 0x4CD99A };
    UI.FONT = "Segoe UI";

    UI.mix = function (c1, c2, t) {
        var r1 = Math.floor(c1 / 65536) % 256;
        var g1 = Math.floor(c1 / 256) % 256;
        var b1 = c1 % 256;
        var r2 = Math.floor(c2 / 65536) % 256;
        var g2 = Math.floor(c2 / 256) % 256;
        var b2 = c2 % 256;
        return Math.round(r1 + (r2 - r1) * t) * 65536 + Math.round(g1 + (g2 - g1) * t) * 256 + Math.round(b1 + (b2 - b1) * t);
    };
    UI.fmt = function (n) {
        var s = "" + Math.abs(n);
        var out = "";
        var k = 0;
        var i = s.length - 1;
        while (i >= 0) {
            out = s.charAt(i) + out;
            k++;
            if (k % 3 == 0 && i > 0) { out = " " + out; }
            i--;
        }
        if (n < 0) { return "-" + out; }
        return out;
    };

    // ---- shapes
    UI.rrect = function (mc, x, y, w, h, r) {
        mc.moveTo(x + r, y);
        mc.lineTo(x + w - r, y);
        mc.curveTo(x + w, y, x + w, y + r);
        mc.lineTo(x + w, y + h - r);
        mc.curveTo(x + w, y + h, x + w - r, y + h);
        mc.lineTo(x + r, y + h);
        mc.curveTo(x, y + h, x, y + h - r);
        mc.lineTo(x, y + r);
        mc.curveTo(x, y, x + r, y);
    };
    UI.circle = function (mc, x, y, r) {
        var a = r * 0.4142;
        var b = r * 0.7071;
        mc.moveTo(x + r, y);
        mc.curveTo(x + r, y + a, x + b, y + b);
        mc.curveTo(x + a, y + r, x, y + r);
        mc.curveTo(x - a, y + r, x - b, y + b);
        mc.curveTo(x - r, y + a, x - r, y);
        mc.curveTo(x - r, y - a, x - b, y - b);
        mc.curveTo(x - a, y - r, x, y - r);
        mc.curveTo(x + a, y - r, x + b, y - b);
        mc.curveTo(x + r, y - a, x + r, y);
    };
    UI.fill = function (mc, x, y, w, h, r, c, a) {
        mc.beginFill(c, a);
        UI.rrect(mc, x, y, w, h, r);
        mc.endFill();
    };
    UI.grad = function (mc, x, y, w, h, r, c1, c2, a) {
        mc.beginGradientFill("linear", [c1, c2], [a, a], [0, 255], { matrixType: "box", x: x, y: y, w: w, h: h, r: 1.5708 });
        UI.rrect(mc, x, y, w, h, r);
        mc.endFill();
    };
    UI.stroke = function (mc, x, y, w, h, r, thick, c, a) {
        mc.lineStyle(thick, c, a);
        UI.rrect(mc, x, y, w, h, r);
        mc.lineStyle(0, 0, 0);
    };
    UI.dot = function (mc, x, y, r, c, a) {
        mc.beginFill(c, a);
        UI.circle(mc, x, y, r);
        mc.endFill();
    };
    UI.hline = function (mc, x, y, w, c, a) {
        mc.lineStyle(1, c, a);
        mc.moveTo(x, y);
        mc.lineTo(x + w, y);
        mc.lineStyle(0, 0, 0);
    };

    // ---- line icons, centred on cx,cy; s = half size
    UI.icon = function (mc, kind, cx, cy, s, col) {
        mc.lineStyle(1.6, col, 100);
        if (kind == "coin") {
            UI.circle(mc, cx, cy, s);
            UI.circle(mc, cx, cy, s * 0.5);
        }
        if (kind == "nut") {
            UI.circle(mc, cx, cy, s);
            mc.moveTo(cx - s * 0.4, cy - s * 0.15); mc.lineTo(cx - s * 0.4, cy - s * 0.1);
            mc.moveTo(cx + s * 0.4, cy - s * 0.15); mc.lineTo(cx + s * 0.4, cy - s * 0.1);
            mc.moveTo(cx - s * 0.1, cy + s * 0.4); mc.lineTo(cx + s * 0.1, cy + s * 0.4);
        }
        if (kind == "box") {
            UI.rrect(mc, cx - s, cy - s * 0.55, s * 2, s * 1.65, 2);
            mc.moveTo(cx - s, cy - s * 0.05); mc.lineTo(cx + s, cy - s * 0.05);
            mc.moveTo(cx, cy - s * 0.55); mc.lineTo(cx, cy + s * 1.1);
            mc.moveTo(cx, cy - s * 0.55); mc.curveTo(cx - s * 0.7, cy - s * 1.2, cx - s * 0.5, cy - s * 0.55);
            mc.moveTo(cx, cy - s * 0.55); mc.curveTo(cx + s * 0.7, cy - s * 1.2, cx + s * 0.5, cy - s * 0.55);
        }
        if (kind == "monitor") {
            UI.rrect(mc, cx - s, cy - s * 0.8, s * 2, s * 1.45, 3);
            mc.moveTo(cx - s * 0.5, cy + s * 1.0); mc.lineTo(cx + s * 0.5, cy + s * 1.0);
            mc.moveTo(cx, cy + s * 0.65); mc.lineTo(cx, cy + s * 1.0);
        }
        if (kind == "gear") {
            UI.circle(mc, cx, cy, s * 0.5);
            var k = 0;
            while (k < 8) {
                var an = k * 0.7854;
                mc.moveTo(cx + Math.cos(an) * s * 0.75, cy + Math.sin(an) * s * 0.75);
                mc.lineTo(cx + Math.cos(an) * s * 1.05, cy + Math.sin(an) * s * 1.05);
                k++;
            }
            UI.circle(mc, cx, cy, s * 0.78);
        }
        if (kind == "note") {
            UI.dot(mc, cx - s * 0.35, cy + s * 0.55, s * 0.38, col, 100);
            mc.lineStyle(2, col, 100);
            mc.moveTo(cx, cy + s * 0.55);
            mc.lineTo(cx, cy - s * 0.8);
            mc.lineTo(cx + s * 0.6, cy - s * 0.4);
            mc.lineStyle();
        }
        if (kind == "globe") {
            UI.circle(mc, cx, cy, s);
            mc.moveTo(cx - s, cy); mc.lineTo(cx + s, cy);
            mc.moveTo(cx, cy - s); mc.curveTo(cx - s * 1.1, cy, cx, cy + s);
            mc.moveTo(cx, cy - s); mc.curveTo(cx + s * 1.1, cy, cx, cy + s);
        }
        if (kind == "cross") {
            mc.moveTo(cx - s, cy - s); mc.lineTo(cx + s, cy + s);
            mc.moveTo(cx + s, cy - s); mc.lineTo(cx - s, cy + s);
        }
        if (kind == "search") {
            UI.circle(mc, cx - s * 0.15, cy - s * 0.15, s * 0.7);
            mc.moveTo(cx + s * 0.38, cy + s * 0.38); mc.lineTo(cx + s * 0.95, cy + s * 0.95);
        }
        if (kind == "chevron") {
            mc.moveTo(cx - s * 0.6, cy - s * 0.25); mc.lineTo(cx, cy + s * 0.35); mc.lineTo(cx + s * 0.6, cy - s * 0.25);
        }
        if (kind == "arrow") {
            mc.moveTo(cx - s * 0.3, cy - s * 0.6); mc.lineTo(cx + s * 0.3, cy); mc.lineTo(cx - s * 0.3, cy + s * 0.6);
        }
        if (kind == "swap") {
            mc.moveTo(cx - s, cy); mc.lineTo(cx + s, cy);
            mc.moveTo(cx - s, cy); mc.lineTo(cx - s * 0.4, cy - s * 0.55);
            mc.moveTo(cx - s, cy); mc.lineTo(cx - s * 0.4, cy + s * 0.55);
            mc.moveTo(cx + s, cy); mc.lineTo(cx + s * 0.4, cy - s * 0.55);
            mc.moveTo(cx + s, cy); mc.lineTo(cx + s * 0.4, cy + s * 0.55);
        }
        if (kind == "check") {
            mc.moveTo(cx - s * 0.7, cy); mc.lineTo(cx - s * 0.15, cy + s * 0.55); mc.lineTo(cx + s * 0.75, cy - s * 0.5);
        }
        if (kind == "sun") {
            UI.circle(mc, cx, cy, s * 0.45);
            var sq = 0;
            while (sq < 8) {
                var sa2 = sq * 0.7854;
                mc.moveTo(cx + Math.cos(sa2) * s * 0.75, cy + Math.sin(sa2) * s * 0.75);
                mc.lineTo(cx + Math.cos(sa2) * s * 1.05, cy + Math.sin(sa2) * s * 1.05);
                sq++;
            }
        }
        if (kind == "bolt") {
            mc.lineStyle(0, 0, 0);
            mc.beginFill(col, 100);
            mc.moveTo(cx + s * 0.25, cy - s);
            mc.lineTo(cx - s * 0.65, cy + s * 0.15);
            mc.lineTo(cx - s * 0.05, cy + s * 0.15);
            mc.lineTo(cx - s * 0.25, cy + s);
            mc.lineTo(cx + s * 0.65, cy - s * 0.2);
            mc.lineTo(cx + s * 0.05, cy - s * 0.2);
            mc.lineTo(cx + s * 0.25, cy - s);
            mc.endFill();
        }
        mc.lineStyle(0, 0, 0);
    };

    // ---- text
    UI.label = function (parent, name, x, y, w, str, size, color, bold, align) {
        ModAPI.depth++;
        var tf = parent.createTextField(name, ModAPI.depth, x, y, w, size * 1.8);
        var f = new TextFormat();
        f.font = UI.FONT;
        f.size = size;
        f.color = color;
        f.bold = bold;
        f.align = align ? align : "left";
        tf.selectable = false;
        tf.setNewTextFormat(f);
        tf.text = str;
        return tf;
    };
    UI.note = function (parent, name, x, y, w, h, str) {
        var tf = UI.label(parent, name, x, y, w, str, 11, UI.C.muted, false, "left");
        tf._height = h;
        tf.wordWrap = true;
        tf.multiline = true;
        return tf;
    };
    UI.baseReady = true;
}
