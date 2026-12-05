(() => {
  'use strict';
  const grid = document.querySelector('#arcade-grid');
  const controls = document.querySelector('.catalogue-controls');
  const search = document.querySelector('#arcade-search');
  const category = document.querySelector('#arcade-category');
  const count = document.querySelector('#arcade-count');
  const empty = document.querySelector('#arcade-empty');
  const reset = document.querySelector('#arcade-reset');
  if (!grid || !controls || !search || !category || !count || !empty) return;
  const i18n = window.Game9KI18n;
  const FALLBACK = {
    'catalogue.game': 'game',
    'catalogue.games': 'games',
    'catalogue.toExplore': 'to explore',
    'catalogue.of': 'of {total}'
  };
  function t(key, vars) {
    if (i18n) return i18n.t(key, vars);
    let text = FALLBACK[key] || key;
    if (vars) for (const [name, value] of Object.entries(vars)) text = text.split('{' + name + '}').join(String(value));
    return text;
  }
  function gameUnit(n) {
    const lang = i18n ? i18n.lang : 'en';
    const singularLangs = ['en', 'fr', 'es', 'de', 'pt'];
    return (n === 1 && singularLangs.includes(lang)) ? t('catalogue.game') : t('catalogue.games');
  }
  const cards = [...grid.querySelectorAll('.arcade-card')];
  [...new Set(cards.map(card => card.dataset.category))].sort().forEach(value => {
    const option = document.createElement('option');
    option.value = value;
    option.textContent = value;
    category.append(option);
  });
  const normalize = value => value.normalize('NFKD').replace(/[\u0300-\u036f’']/g, '').toLowerCase();
  function update() {
    const terms = normalize(search.value).trim().split(/\s+/).filter(Boolean);
    let visible = 0;
    for (const card of cards) {
      const text = normalize(card.dataset.search || '');
      const matches = (category.value === 'all' || card.dataset.category === category.value)
        && terms.every(term => text.includes(term));
      card.hidden = !matches;
      if (matches) visible++;
    }
    count.textContent = `${visible} ${gameUnit(visible)}${visible === cards.length ? ' ' + t('catalogue.toExplore') : ' ' + t('catalogue.of', { total: cards.length })}`;
    empty.hidden = visible !== 0;
    if (reset) reset.disabled = !search.value && category.value === 'all';
  }
  search.addEventListener('input', update);
  category.addEventListener('change', update);
  reset?.addEventListener('click', () => {
    search.value = '';
    category.value = 'all';
    update();
    search.focus();
  });
  document.addEventListener('game9k:languagechange', update);
  controls.hidden = false;
  update();
})();
