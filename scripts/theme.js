// Theme menu (auto/light/dark). Loaded without defer in <head> so the saved theme applies before the first paint.
(function () {
  'use strict';
  var STORE = 'theme';
  var MODES = ['auto', 'light', 'dark'];
  var LABELS = { auto: 'Auto', light: 'Light', dark: 'Dark' };
  var root = document.documentElement;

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

  var ICON = '<svg class="theme-icon" viewBox="0 0 24 24" width="20" height="20" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">';
  var ICONS = {
    auto: ICON + '<circle cx="12" cy="12" r="9"/><path d="M12 3a9 9 0 0 1 0 18z" fill="currentColor"/></svg>',
    light: ICON + '<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/></svg>',
    dark: ICON + '<path d="M20 14.5A8 8 0 0 1 9.5 4a8 8 0 1 0 10.5 10.5z"/></svg>'
  };

  document.addEventListener('DOMContentLoaded', function () {
    var tools = document.querySelector('.bar .tools');
    if (!tools) return;
    var box = document.createElement('div');
    box.className = 'theme';
    var button = document.createElement('button');
    button.type = 'button';
    button.title = 'Theme';
    button.setAttribute('aria-haspopup', 'true');
    button.setAttribute('aria-expanded', 'false');
    var menu = document.createElement('div');
    menu.className = 'theme-menu';
    menu.hidden = true;
    var items = MODES.map(function (m) {
      var item = document.createElement('button');
      item.type = 'button';
      item.innerHTML = ICONS[m] + '<span>' + LABELS[m] + '</span>';
      if (m === 'auto') item.title = 'Follow the system';
      item.addEventListener('click', function () {
        mode = m;
        apply(mode);
        save(mode);
        show();
        close();
        button.focus();
      });
      menu.append(item);
      return item;
    });

    function show() {
      button.innerHTML = ICONS[mode];
      button.setAttribute('aria-label', 'Theme: ' + LABELS[mode]);
      items.forEach(function (item, i) {
        item.setAttribute('aria-pressed', String(MODES[i] === mode));
      });
    }
    function open() {
      menu.hidden = false;
      button.setAttribute('aria-expanded', 'true');
      items[MODES.indexOf(mode)].focus();
    }
    function close() {
      menu.hidden = true;
      button.setAttribute('aria-expanded', 'false');
    }

    button.addEventListener('click', function () {
      if (menu.hidden) open();
      else close();
    });
    document.addEventListener('click', function (e) {
      if (!box.contains(e.target)) close();
    });
    box.addEventListener('keydown', function (e) {
      if (menu.hidden) return;
      if (e.key === 'Escape') {
        close();
        button.focus();
      } else if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
        var i = items.indexOf(document.activeElement);
        var step = e.key === 'ArrowDown' ? 1 : items.length - 1;
        items[(i + step) % items.length].focus();
        e.preventDefault();
      }
    });
    box.addEventListener('focusout', function (e) {
      if (!box.contains(e.relatedTarget)) close();
    });

    show();
    box.append(button, menu);
    tools.append(box);
  });
})();
