(function () {
  var times = document.querySelectorAll('.editorial-board time[data-published]');
  if (times.length) {
    var ptFormatter = new Intl.DateTimeFormat('en-US', {
      timeZone: 'America/Los_Angeles',
      month: 'short',
      day: 'numeric',
      year: 'numeric',
      hour: 'numeric',
      minute: '2-digit',
      hour12: true,
      timeZoneName: 'short',
    });

    function parsePublished(value) {
      if (!value) return null;
      var dt = new Date(value);
      return Number.isNaN(dt.getTime()) ? null : dt;
    }

    function relativeLabel(published, now) {
      var deltaMs = now.getTime() - published.getTime();
      if (deltaMs < 0) {
        return ptFormatter.format(published);
      }
      var seconds = Math.floor(deltaMs / 1000);
      if (seconds < 60) return 'Just now';
      var minutes = Math.floor(seconds / 60);
      if (minutes < 60) {
        return minutes + ' minute' + (minutes === 1 ? '' : 's') + ' ago';
      }
      var hours = Math.floor(minutes / 60);
      if (hours < 24) {
        return hours + ' hour' + (hours === 1 ? '' : 's') + ' ago';
      }
      var days = Math.floor(hours / 24);
      if (days < 7) {
        return days + ' day' + (days === 1 ? '' : 's') + ' ago';
      }
      return ptFormatter.format(published);
    }

    function refresh() {
      var now = new Date();
      times.forEach(function (el) {
        var published = parsePublished(el.getAttribute('data-published'));
        if (!published) return;
        el.textContent = relativeLabel(published, now);
        el.setAttribute('title', ptFormatter.format(published));
      });
    }

    refresh();
    window.setInterval(refresh, 60000);
  }

  function prefersReducedMotion() {
    return window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  }

  function cardStep(viewport) {
    var card = viewport.querySelector('.sport-rail-card');
    if (!card) return Math.max(viewport.clientWidth * 0.9, 240);
    var styles = window.getComputedStyle(viewport.querySelector('.sport-rail-grid'));
    var gap = parseFloat(styles.columnGap || styles.gap || '0') || 0;
    return card.getBoundingClientRect().width + gap;
  }

  function updateRailNav(rail) {
    var viewport = rail.querySelector('.sport-rail-viewport');
    var prev = rail.querySelector('.sport-rail-nav--prev');
    var next = rail.querySelector('.sport-rail-nav--next');
    if (!viewport || !prev || !next) return;

    var maxScroll = Math.max(0, viewport.scrollWidth - viewport.clientWidth);
    var canScroll = maxScroll > 4;
    var atStart = viewport.scrollLeft <= 4;
    var atEnd = viewport.scrollLeft >= maxScroll - 4;

    prev.disabled = !canScroll || atStart;
    next.disabled = !canScroll || atEnd;
    prev.setAttribute('aria-disabled', prev.disabled ? 'true' : 'false');
    next.setAttribute('aria-disabled', next.disabled ? 'true' : 'false');
    rail.classList.toggle('sport-rail--scrollable', canScroll);
  }

  function bindRail(rail) {
    var viewport = rail.querySelector('.sport-rail-viewport');
    var prev = rail.querySelector('.sport-rail-nav--prev');
    var next = rail.querySelector('.sport-rail-nav--next');
    if (!viewport || !prev || !next) return;

    function scrollByDir(dir) {
      // Move roughly one page of visible cards (3 on desktop, 2/1 on smaller).
      var page = cardStep(viewport);
      var visible = Math.max(1, Math.round(viewport.clientWidth / page));
      viewport.scrollBy({
        left: dir * page * visible,
        behavior: prefersReducedMotion() ? 'auto' : 'smooth',
      });
    }

    prev.addEventListener('click', function () {
      scrollByDir(-1);
    });
    next.addEventListener('click', function () {
      scrollByDir(1);
    });

    viewport.addEventListener(
      'scroll',
      function () {
        window.requestAnimationFrame(function () {
          updateRailNav(rail);
        });
      },
      { passive: true }
    );

    updateRailNav(rail);
  }

  var rails = document.querySelectorAll('.sport-rail');
  if (!rails.length) return;

  rails.forEach(bindRail);
  window.addEventListener(
    'resize',
    function () {
      rails.forEach(updateRailNav);
    },
    { passive: true }
  );
})();
