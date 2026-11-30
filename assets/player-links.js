(function (global) {
  'use strict';

  const LINKABLE_SPORTS = new Set(['nba', 'wnba', 'nfl', 'mlb', 'soccer', 'ufc', 'boxing']);

  function escapeHtml(str) {
    return String(str ?? '')
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;');
  }

  function isLinkableSport(sport) {
    return LINKABLE_SPORTS.has(String(sport || '').toLowerCase());
  }

  function buildPlayerUrl(athleteId, sport, gameId) {
    const params = new URLSearchParams({
      id: String(athleteId),
      sport: String(sport).toLowerCase(),
    });
    if (gameId) params.set('gameId', String(gameId));
    return `player.html?${params.toString()}`;
  }

  function navigateToPlayer(athleteId, sport, gameId) {
    if (!athleteId || !isLinkableSport(sport)) return;
    window.location.assign(buildPlayerUrl(athleteId, sport, gameId));
  }

  function renderPlayerName(name, athleteId, sport, gameId, options) {
    const opts = options || {};
    const displayName = String(name ?? '').trim() || '—';
    const id = athleteId ? String(athleteId) : '';

    if (!id || displayName === '—' || !isLinkableSport(sport)) {
      return escapeHtml(displayName);
    }

    const extraClass = opts.extraClass ? ` ${opts.extraClass}` : '';
    const href = buildPlayerUrl(id, sport, gameId);

    return `<a class="player-profile-link${extraClass}" href="${escapeHtml(href)}">${escapeHtml(displayName)}</a>`;
  }

  function init(container) {
    return (
      container ||
      document.getElementById('game-content') ||
      document.getElementById('game-app') ||
      document.body
    );
  }

  global.PlayerLinks = {
    init,
    renderPlayerName,
    buildPlayerUrl,
    navigateToPlayer,
    isLinkableSport,
  };

  function bindOnReady() {
    init(document.getElementById('game-content') || document.getElementById('game-app'));
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', bindOnReady);
  } else {
    bindOnReady();
  }
})(window);
