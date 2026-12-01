/* The client clips have subtitles burned into the picture. YouTube's embedded player was also
   switching its own captions on, giving two sets. This asks each player to turn its captions off.
   YouTube documents no "captions off" switch for embeds, so this uses the player's script interface. */
(function () {
  var frames = Array.prototype.slice.call(document.querySelectorAll('.vid iframe'));
  if (!frames.length) return;
  frames.forEach(function (f, i) {
    if (!f.id) f.id = 'clip-' + i;
    if (f.src.indexOf('origin=') < 0) f.src += '&origin=' + encodeURIComponent(location.origin);
  });
  function off(player) {
    try { player.unloadModule('captions'); } catch (e) {}
    try { player.unloadModule('cc'); } catch (e) {}
    try { player.setOption('captions', 'track', {}); } catch (e) {}
  }
  window.onYouTubeIframeAPIReady = function () {
    frames.forEach(function (f) {
      new YT.Player(f.id, {
        events: {
          onReady: function (e) { off(e.target); },
          onApiChange: function (e) { off(e.target); },
          onStateChange: function (e) { if (e.data === 1 || e.data === 3) off(e.target); }
        }
      });
    });
  };
  var s = document.createElement('script');
  s.src = 'https://www.youtube.com/iframe_api';
  s.async = true;
  document.head.appendChild(s);
})();
