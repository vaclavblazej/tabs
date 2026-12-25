// Settings menu with the theme (auto/light/dark), and the page links of the top bar, which move
// into the menu when the bar is too narrow. Loaded without defer in <head> so the saved theme applies before the first paint.
(function () {
  'use strict';
  var STORE = 'theme';
  var MODES = ['auto', 'light', 'dark'];
  var root = document.documentElement;
  // shown over a song (overlay.js), which has the top bar
  if (window.name === 'overlay' && window.parent !== window) root.classList.add('embedded');
  root.classList.add('fitting'); // hides the page links until fitPages() places them

  function load() {
    try {
      var mode = localStorage.getItem(STORE);
      return MODES.indexOf(mode) >= 0 ? mode : 'auto';
    } catch (e) {
      return 'auto';
    }
  }

  function save(mode) {
    try {
      if (mode === 'auto') localStorage.removeItem(STORE);
      else localStorage.setItem(STORE, mode);
    } catch (e) { /* storage unavailable */ }
  }

  // the browser bar colour: each meta names its scheme in media; a chosen
  // theme turns the matching one on for all and the other off
  var metas = document.querySelectorAll('meta[name="theme-color"]');

  function apply(mode) {
    if (mode === 'auto') root.removeAttribute('data-theme');
    else root.setAttribute('data-theme', mode);
    Array.prototype.forEach.call(metas, function (meta) {
      if (!meta.hasAttribute('data-media')) meta.setAttribute('data-media', meta.media);
      var media = meta.getAttribute('data-media');
      meta.media = mode === 'auto' ? media : media.indexOf(mode) >= 0 ? 'all' : 'not all';
    });
  }

  var mode = load();
  apply(mode);
  // over a song, follow the settings changed in its top bar
  window.addEventListener('storage', function () {
    if (root.classList.contains('embedded')) apply(load());
  });

  var ICON = '<svg class="theme-icon" viewBox="0 0 24 24" width="20" height="20" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">';
  var ICONS = {
    auto: ICON + '<circle cx="12" cy="12" r="9"/><path d="M12 3a9 9 0 0 1 0 18z" fill="currentColor"/></svg>',
    light: ICON + '<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/></svg>',
    dark: ICON + '<path d="M20 14.5A8 8 0 0 1 9.5 4a8 8 0 1 0 10.5 10.5z"/></svg>'
  };

  var GEAR = '<svg viewBox="0 0 24 24" width="20" height="20" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.7 1.7 0 0 0 .3 1.8l.1.1a2 2 0 1 1-2.8 2.8l-.1-.1a1.7 1.7 0 0 0-1.8-.3 1.7 1.7 0 0 0-1 1.5V21a2 2 0 1 1-4 0v-.1a1.7 1.7 0 0 0-1.1-1.5 1.7 1.7 0 0 0-1.8.3l-.1.1a2 2 0 1 1-2.8-2.8l.1-.1a1.7 1.7 0 0 0 .3-1.8 1.7 1.7 0 0 0-1.5-1H3a2 2 0 1 1 0-4h.1a1.7 1.7 0 0 0 1.5-1.1 1.7 1.7 0 0 0-.3-1.8l-.1-.1a2 2 0 1 1 2.8-2.8l.1.1a1.7 1.7 0 0 0 1.8.3H9a1.7 1.7 0 0 0 1-1.5V3a2 2 0 1 1 4 0v.1a1.7 1.7 0 0 0 1 1.5 1.7 1.7 0 0 0 1.8-.3l.1-.1a2 2 0 1 1 2.8 2.8l-.1.1a1.7 1.7 0 0 0-.3 1.8V9a1.7 1.7 0 0 0 1.5 1H21a2 2 0 1 1 0 4h-.1a1.7 1.7 0 0 0-1.5 1z"/></svg>';
  var list;

  // The settings menu in the top bar, made on first use.
  function settings() {
    if (list) return list;
    var tools = document.querySelector('.bar .tools');
    if (!tools) return null;
    var box = document.createElement('div');
    box.className = 'menu settings';
    var button = document.createElement('button');
    button.type = 'button';
    i18n.bind(button, 'title', 'settings.title');
    i18n.bind(button, 'aria-label', 'settings.title');
    button.setAttribute('aria-haspopup', 'true');
    button.setAttribute('aria-expanded', 'false');
    button.innerHTML = GEAR;
    list = document.createElement('div');
    list.className = 'menu-list';
    list.hidden = true;

    function items() { return Array.from(list.querySelectorAll('button:not(:disabled), a')); }
    function open() {
      list.hidden = false;
      button.setAttribute('aria-expanded', 'true');
      (list.querySelector('[aria-pressed="true"]') || items()[0]).focus();
    }
    function close() {
      list.hidden = true;
      button.setAttribute('aria-expanded', 'false');
    }

    button.addEventListener('click', function () {
      if (list.hidden) open();
      else close();
    });
    document.addEventListener('click', function (e) {
      if (!box.contains(e.target)) close();
    });
    box.addEventListener('keydown', function (e) {
      if (list.hidden) return;
      if (e.key === 'Escape') {
        close();
        button.focus();
      } else if (['ArrowDown', 'ArrowUp', 'ArrowLeft', 'ArrowRight'].indexOf(e.key) >= 0) {
        var all = items();
        var i = all.indexOf(document.activeElement);
        var step = e.key === 'ArrowDown' || e.key === 'ArrowRight' ? 1 : all.length - 1;
        all[(i + step) % all.length].focus();
        e.preventDefault();
      }
    });
    box.addEventListener('focusout', function (e) {
      if (!box.contains(e.relatedTarget)) close();
    });

    box.append(button, list);
    tools.append(box);
    return list;
  }

  // A section of the settings menu holding the nodes, titled by a string key (i18n.js); also used by offline.js.
  window.settingItem = function (title) {
    var into = settings();
    if (!into) return;
    var group = document.createElement('div');
    group.setAttribute('role', 'group');
    i18n.bind(group, 'aria-label', title);
    var heading = document.createElement('p');
    heading.className = 'menu-heading';
    heading.setAttribute('aria-hidden', 'true');
    i18n.bind(heading, 'text', title);
    group.append.apply(group, [heading].concat(Array.prototype.slice.call(arguments, 1)));
    into.append(group);
    return group;
  };

  // Buttons for one choice; o: choices [{value, html, label, title}] (html as is, label and title
  // string keys), value, pick(value), row (side by side).
  window.settingChoices = function (o) {
    var choices = document.createElement('div');
    if (o.row) choices.className = 'menu-row';
    var buttons = o.choices.map(function (c) {
      var item = document.createElement('button');
      item.type = 'button';
      if (c.html) item.innerHTML = c.html;
      if (c.label) item.append(i18n.bind(document.createElement('span'), 'text', c.label));
      if (c.title) {
        i18n.bind(item, 'title', c.title);
        if (!c.label) i18n.bind(item, 'aria-label', c.title);
      }
      item.addEventListener('click', function () {
        o.pick(c.value);
        show(c.value);
      });
      choices.append(item);
      return item;
    });
    function show(value) {
      buttons.forEach(function (item, i) {
        item.setAttribute('aria-pressed', String(o.choices[i].value === value));
      });
    }
    show(o.value);
    return choices;
  };

  // A titled section with one choice; o as for settingChoices plus title (a string key).
  window.settingGroup = function (o) {
    window.settingItem(o.title, window.settingChoices(o));
  };

  // The page links stand left of the settings button while the song name fits on one line beside
  // them, or else in the first section of the menu.
  function fitPages() {
    var bar = document.querySelector('.bar-in');
    var pages = bar && bar.querySelector('.pages');
    var tools = bar && bar.querySelector('.tools');
    if (!pages || !tools) return;
    var group = window.settingItem('nav.pages');
    list.prepend(group);
    var width;

    function place(inBar) {
      pages.classList.toggle('menu-row', !inBar);
      if (inBar) tools.before(pages);
      else group.append(pages);
      group.hidden = inBar;
    }
    function fit() {
      var focused = document.activeElement;
      place(true);
      bar.classList.add('measuring');
      var end = bar.getBoundingClientRect().right - parseFloat(getComputedStyle(bar).paddingRight);
      var fits = tools.getBoundingClientRect().right <= end + .5;
      bar.classList.remove('measuring');
      if (!fits) place(false);
      // moving a link drops its focus
      if (pages.contains(focused)) focused.focus();
    }

    new ResizeObserver(function () {
      if (bar.clientWidth === width) return;
      width = bar.clientWidth;
      fit();
    }).observe(bar);
    document.addEventListener('langchange', fit);
    fit();
  }

  document.addEventListener('DOMContentLoaded', function () {
    fitPages();
    root.classList.remove('fitting');
    window.settingGroup({
      title: 'theme.heading',
      value: mode,
      row: true,
      choices: MODES.map(function (m) {
        return { value: m, html: ICONS[m], title: 'theme.' + m };
      }),
      pick: function (m) {
        mode = m;
        apply(mode);
        save(mode);
      }
    });
  });
})();
