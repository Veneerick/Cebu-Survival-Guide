// "Listen" buttons read the Korean text aloud with the browser's own speech voice (no data is sent anywhere).
// The buttons stay hidden when the browser has no speech support.
(function () {
    if (!('speechSynthesis' in window) || !window.SpeechSynthesisUtterance) return;
    document.querySelectorAll('.speak-btn').forEach(function (btn) {
        btn.hidden = false;
        btn.addEventListener('click', function () {
            window.speechSynthesis.cancel();
            var u = new SpeechSynthesisUtterance(btn.dataset.text);
            u.lang = 'ko-KR';
            u.rate = 0.9;
            window.speechSynthesis.speak(u);
        });
    });
})();
