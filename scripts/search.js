// Search on the song list: filter by title and artist as you type and by the facets
// (the tags in data-tags); extras are listed below the other songs when few of those match.
(function () {
  'use strict';
  var FEW = 10;
  var form = document.querySelector('form.search');
  var list = document.querySelector('ul.songs:not(.more)');
  var more = document.querySelector('ul.songs.more');
  if (!form || !list || !more) return;
  var input = form.elements.q;
  var extras = form.querySelector('input[type=checkbox][data-tag]');
  var extrasTag = extras.dataset.tag;
  var rule = document.querySelector('hr.more');
  var count = document.querySelector('.count');
  var empty = document.querySelector('.empty');

  // case- and diacritics-insensitive: "Tři kříže" -> "tri krize"
  function fold(text) {
    return text.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();
  }

  // both lists in one, sorted by folded name
  var items = Array.prototype.map.call(document.querySelectorAll('ul.songs li'), function (li) {
    var tags = li.dataset.tags.split(' ');
    return { li: li, text: fold(li.textContent), tags: tags, extra: tags.indexOf(extrasTag) >= 0 };
  }).sort(function (a, b) { return a.text < b.text ? -1 : a.text > b.text ? 1 : 0; });

  function language() {
    return form.querySelector('input[name=lang]:checked').value;
  }

  function update() {
    var words = fold(input.value).split(/\s+/).filter(Boolean);
    var lang = language();
    var matching = items.filter(function (item) {
      return (!lang || item.tags.indexOf(lang) >= 0) &&
        words.every(function (word) { return item.text.indexOf(word) >= 0; });
    });
    var main = matching.filter(function (item) { return extras.checked || !item.extra; });
    var below = extras.checked || main.length >= FEW ? [] : matching.filter(function (item) { return item.extra; });
    items.forEach(function (item) { item.li.hidden = true; });
    main.forEach(function (item) { item.li.hidden = false; list.append(item.li); });
    below.forEach(function (item) { item.li.hidden = false; more.append(item.li); });
    rule.hidden = more.hidden = below.length === 0;
    count.textContent = '';
    count.append(i18n.bind(document.createElement('span'), 'text', 'list.count', { n: main.length }));
    if (below.length) {
      count.append(', ', i18n.bind(document.createElement('span'), 'text', 'list.extraCount', { n: below.length }));
    }
    empty.hidden = main.length + below.length > 0;
    return main.concat(below);
  }

  // the facets live in the address, so a link or the back button keeps them
  function save() {
    var url = new URL(location.href);
    if (extras.checked) url.searchParams.set(extras.name, '1');
    else url.searchParams.delete(extras.name);
    if (language()) url.searchParams.set('lang', language());
    else url.searchParams.delete('lang');
    history.replaceState(history.state, '', url.href);
  }

  function load() {
    var params = new URLSearchParams(location.search);
    extras.checked = params.get(extras.name) === '1';
    var radio = form.querySelector('input[name=lang][value="' + CSS.escape(params.get('lang') || '') + '"]') ||
      form.querySelector('input[name=lang][value=""]');
    radio.checked = true;
  }

  input.addEventListener('input', update);
  form.addEventListener('change', function (event) {
    if (event.target === input) return;
    save();
    update();
  });
  form.addEventListener('submit', function (event) {
    event.preventDefault();
    var shown = update();
    if (shown.length === 1) location.href = shown[0].li.querySelector('a').href;
    else input.blur();
  });
  input.addEventListener('keydown', function (event) {
    if (event.key === 'Escape' && input.value) {
      input.value = '';
      update();
    }
  });

  load();
  form.hidden = false;
  update();
  // not on touch screens, where the on-screen keyboard would cover the list
  if (matchMedia('(pointer: fine)').matches && document.activeElement === document.body) {
    input.focus({ preventScroll: true });
  }
})();
