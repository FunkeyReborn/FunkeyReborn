// Chat box of the original game: it stops one line above the bottom, so the newest message only shows when the next one arrives.
_global.ChatFix = {};
ChatFix.bottom = function (board) {
    board.chat_txt.scroll = board.chat_txt.maxscroll;
};
ModAPI.hook(_global.controls.chat.CChatBoard.prototype, "addChatLine", null, function (board) {
    ChatFix.bottom(board);
    _global.setTimeout(ChatFix, "bottom", 60, board);          // once the text has its final height
});
