(function () {
  var PLAYLIST_ID = 'PLRoPrqQec5-jCNn1PsxtLHpEeDLYbnwNB';
  var player = document.getElementById('home-series-player');
  var episodes = document.querySelectorAll('.home-series-ep');
  if (!player || !episodes.length) return;

  episodes.forEach(function (btn) {
    btn.addEventListener('click', function () {
      var id = btn.getAttribute('data-video');
      var title = btn.getAttribute('data-title');
      if (!id) return;

      player.src = 'https://www.youtube.com/embed/' + id + '?list=' + PLAYLIST_ID;
      if (title) player.title = title;

      episodes.forEach(function (ep) {
        ep.classList.remove('active');
      });
      btn.classList.add('active');
    });
  });
})();
