(() => {
  'use strict';
  const grid = document.getElementById('game-grid');
  const dialog = document.getElementById('game-dialog');
  const container = document.getElementById('game-container');
  const title = document.getElementById('dialog-title');
  const filterNote = document.getElementById('filter-note');
  let lastTrigger;
  const i18n = window.Game9KI18n;
  const FALLBACK = {
    'app.loadError': 'The activities could not load. Please refresh and try again.',
    'app.activity': 'activity',
    'app.activities': 'activities',
    'app.savedBrowser': 'Saved picks stay in this browser',
    'app.savedVisit': 'Saved picks last for this visit',
    'app.emptyFavorites': 'Nothing saved yet. Tap the heart on an activity to keep it handy here.',
    'app.emptyOther': 'No activities in this collection yet.',
    'app.savePrefix': 'Save',
    'app.open': 'OPEN',
    'app.play': 'LET’S PLAY',
    'app.saved': 'Saved',
    'app.removed': 'Removed',
    'app.surpriseEmpty': 'Save an activity first, or choose another collection.'
  };
  function t(key, vars) {
    if (i18n) return i18n.t(key, vars);
    let text = FALLBACK[key] || key;
    if (vars) for (const [name, value] of Object.entries(vars)) text = text.split('{' + name + '}').join(String(value));
    return text;
  }
  function activityUnit(count) {
    const lang = i18n ? i18n.lang : 'en';
    const singularLangs = ['en', 'fr', 'es', 'de', 'pt'];
    return (count === 1 && singularLangs.includes(lang)) ? t('app.activity') : t('app.activities');
  }
  function savedNote() {
    return storageAvailable ? t('app.savedBrowser') : t('app.savedVisit');
  }
  if (!window.Game9KGames || !Array.isArray(window.Game9KGames.list)) {
    grid.textContent = t('app.loadError');
    return;
  }
  const games = window.Game9KGames.list;
  const storageKey = 'game9k-favorites-v1';
  let favorites = new Set();
  let storageAvailable = true;
  try {
    const saved = JSON.parse(localStorage.getItem(storageKey) || '[]');
    if (Array.isArray(saved)) favorites = new Set(saved.filter(x => typeof x === 'string'));
  } catch (_) { storageAvailable = false; }
  let selectedFilter = 'all';
  function saveFavorites() {
    try { localStorage.setItem(storageKey, JSON.stringify([...favorites])); }
    catch (_) { storageAvailable = false; }
  }
  function openGame(game, trigger) {
    window.umami?.track?.("activity-open", { activity: game.id });
    if (game.href) {
      window.location.assign(game.href);
      return;
    }
    lastTrigger = trigger || document.activeElement;
    title.textContent = game.title;
    window.Game9KGames.mount(game.id, container);
    dialog.showModal();
    document.getElementById('close-dialog').focus();
  }
  function isExploration(game) { return game.category === 'explore' || ['roadtrip', 'aurora'].includes(game.id); }
  function matches(game) {
    if (selectedFilter === 'favorites') return favorites.has(game.id);
    if (selectedFilter === 'explore') return isExploration(game);
    if (selectedFilter === 'puzzles') return !isExploration(game);
    return true;
  }
  function render() {
    const visibleGames = games.filter(matches);
    grid.replaceChildren();
    filterNote.textContent = `${visibleGames.length} ${activityUnit(visibleGames.length)} · ${savedNote()}`;
    if (!visibleGames.length) {
      const empty = document.createElement('p'); empty.className = 'empty-filter';
      empty.textContent = selectedFilter === 'favorites' ? t('app.emptyFavorites') : t('app.emptyOther');
      grid.append(empty); return;
    }
    visibleGames.forEach(game => {
      const card = document.createElement('article'); card.className = 'game-card';
      if (game.id === 'packet-trace') card.classList.add('packet-card');
      const art = document.createElement('div'); art.className = 'card-art';
      const icon = document.createElement('img');
      icon.className = 'card-symbol'; icon.src = '/icons/' + game.id + '.png';
      icon.alt = ''; icon.width = 84; icon.height = 84; icon.loading = 'lazy';
      const favorite = document.createElement('button'); favorite.type = 'button'; favorite.className = 'card-favorite';
      const active = favorites.has(game.id); favorite.setAttribute('aria-pressed', String(active)); favorite.setAttribute('aria-label', `${t('app.savePrefix')} ${game.title}`); favorite.textContent = active ? '♥' : '♡';
      favorite.addEventListener('click', () => {
        if (favorites.has(game.id)) favorites.delete(game.id); else favorites.add(game.id);
        saveFavorites();
        if (favorites.has(game.id)) window.umami?.track?.('activity-save', { activity: game.id });
        if (selectedFilter === 'favorites') {
          render(); document.querySelector('[data-filter="favorites"]').focus();
        } else {
          const saved = favorites.has(game.id); favorite.setAttribute('aria-pressed', String(saved)); favorite.textContent = saved ? '♥' : '♡';
          filterNote.textContent = `${t(saved ? 'app.saved' : 'app.removed')} ${game.title} · ${savedNote()}`;
        }
      });
      art.append(icon, favorite);
      const body = document.createElement('div'); body.className = 'card-body';
      const tag = document.createElement('span'); tag.className = 'game-tag'; tag.textContent = game.tag;
      const heading = document.createElement('h3'); heading.textContent = game.title;
      const desc = document.createElement('p'); desc.textContent = game.description;
      const button = document.createElement(game.href ? 'a' : 'button');
      const explore = isExploration(game);
      if (game.href) {
        button.href = game.href;
        button.dataset.umamiEvent = 'activity-open';
        button.dataset.umamiEventActivity = game.id;
      }
      else button.type = 'button';
      button.className = 'play-button';
      button.setAttribute('aria-label', `${t(explore ? 'app.open' : 'app.play')} ${game.title}`);
      button.innerHTML = `${t(explore ? 'app.open' : 'app.play')} <span aria-hidden="true">↗</span>`;
      if (!game.href) button.addEventListener('click', () => openGame(game, button));
      body.append(tag, heading, desc, button); card.append(art, body); grid.append(card);
    });
  }
  document.querySelectorAll('.filter-button').forEach(button => button.addEventListener('click', () => {
    selectedFilter = button.dataset.filter;
    document.querySelectorAll('.filter-button').forEach(control => { const active = control === button; control.classList.toggle('active', active); control.setAttribute('aria-pressed', String(active)); });
    render();
  }));
  render();
  document.addEventListener('game9k:languagechange', render);
  document.getElementById('surprise').addEventListener('click', event => { const pool = games.filter(matches); if (pool.length) openGame(pool[Math.floor(Math.random() * pool.length)], event.currentTarget); else filterNote.textContent = t('app.surpriseEmpty'); });
  document.getElementById('close-dialog').addEventListener('click', () => dialog.close());
  dialog.addEventListener('close', () => { window.Game9KGames.unmount(container); if (lastTrigger && lastTrigger.isConnected) lastTrigger.focus(); });
})();
