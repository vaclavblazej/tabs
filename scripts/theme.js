// Light/dark toggle. Loaded without defer in <head> so the saved theme applies before the first paint.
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

  function apply(mode) {
    if (mode === 'auto') root.removeAttribute('data-theme');
    else root.setAttribute('data-theme', mode);
  }

  var mode = load();
  apply(mode);

  document.addEventListener('DOMContentLoaded', function () {
    var tools = document.querySelector('.bar .tools');
    if (!tools) return;
    var button = document.createElement('button');
    button.type = 'button';
    button.className = 'theme';
    function show() {
      button.textContent = LABELS[mode];
      button.setAttribute('aria-label', 'Theme: ' + mode);
      button.title = 'Switch theme (auto follows the system)';
    }
    button.addEventListener('click', function () {
      mode = MODES[(MODES.indexOf(mode) + 1) % MODES.length];
      apply(mode);
      save(mode);
      show();
    });
    show();
    tools.append(button);
  });
})();
