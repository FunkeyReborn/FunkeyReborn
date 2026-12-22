// i18n: language of the mod menu. English (default), French, Spanish, German.
// The menu's source strings are French; src/i18n.txt maps each one to en / es / de (one line: fr@@en@@es@@de).
// Mods call I18n.t("french text") (the menu does it through CheatMenu.tr). Change language: I18n.setLang("es").
// Event "lang" is emitted when the language changes (the menu rebuilds itself). Setting: SharedObject "modsdk_i18n".
_global.I18n = {};
I18n.list = ["en", "fr", "es", "de"];
I18n.names = ["English", "Français", "Español", "Deutsch"];
I18n.lang = "en";
I18n.raw = "@I18N@";
I18n.d = { en: {}, es: {}, de: {} };

I18n.parse = function () {
    var lines = I18n.raw.split("\n");
    var i = 0;
    while (i < lines.length) {
        var p = lines[i].split("@@");
        if (p.length >= 4) {
            I18n.d.en[p[0]] = p[1];
            I18n.d.es[p[0]] = p[2];
            I18n.d.de[p[0]] = p[3];
        }
        i++;
    }
    I18n.raw = "";
};
I18n.t = function (s) {
    if (I18n.lang == "fr") { return s; }
    var v = I18n.d[I18n.lang][s];
    if (v != undefined) { return v; }
    return s;
};
I18n.index = function () {
    var i = 0;
    while (i < I18n.list.length) {
        if (I18n.list[i] == I18n.lang) { return i; }
        i++;
    }
    return 0;
};
I18n.code = function () { return I18n.lang.toUpperCase(); };
I18n.save = function () {
    var so = SharedObject.getLocal("modsdk_i18n");
    so.data.lang = I18n.lang;
    so.flush();
};
I18n.setLang = function (code) {
    var i = 0;
    var ok = false;
    while (i < I18n.list.length) {
        if (I18n.list[i] == code) { ok = true; }
        i++;
    }
    if (!ok) { return; }
    I18n.lang = code;
    I18n.save();
    ModAPI.emit("lang");
};
I18n.next = function () {
    I18n.setLang(I18n.list[(I18n.index() + 1) % I18n.list.length]);
};

I18n.parse();
var so0 = SharedObject.getLocal("modsdk_i18n");
if (so0.data.lang != undefined) { I18n.lang = so0.data.lang; }
ModAPI.register({ name: "i18n", version: "1.0" });
ModAPI.emit("lang");
