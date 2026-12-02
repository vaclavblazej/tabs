// Stage mode on song pages: only the tab and a compact control bar.
// Loaded without defer so a saved stage mode applies before the first paint.
(function () {
  'use strict';
  var STORE = 'stage';
  var root = document.documentElement;

  function load() {
    try {
      return localStorage.getItem(STORE) === '1';
    } catch (e) {
      return false;
    }
  }

  function save(on) {
    try {
      if (on) localStorage.setItem(STORE, '1');
      else localStorage.removeItem(STORE);
    } catch (e) { /* storage unavailable */ }
  }

  var on = load();
  root.classList.toggle('stage', on);

  // keep the screen on while in stage mode; the browser drops the lock when
  // the page is hidden, so it is requested again when the page comes back
  var lock = null;
  var pending = false;
  var wanted = false;

  function wake() {
    wanted = on;
    if (lock && lock.released) lock = null;
    if (!wanted || lock || pending || !('wakeLock' in navigator) || document.visibilityState !== 'visible') return;
    pending = true;
    navigator.wakeLock.request('screen').then(function (sentinel) {
      pending = false;
      if (!wanted || lock) {
        sentinel.release();
        return;
      }
      lock = sentinel;
      sentinel.addEventListener('release', function () {
        if (lock === sentinel) lock = null;
      });
    }, function () {
      pending = false; // denied, e.g. battery saver
    });
  }

  function sleep() {
    wanted = false;
    if (lock) lock.release();
    lock = null;
  }

  var ICON = '<svg viewBox="0 0 24 24" width="20" height="20" aria-hidden="true" fill="currentColor">';
  var PLAY = ICON + '<path d="M7 4.5v15l12.5-7.5z"/></svg>';
  var STOP = ICON + '<rect x="6" y="6" width="12" height="12" rx="1.5"/></svg>';

  document.addEventListener('DOMContentLoaded', function () {
    var controls = document.querySelector('.song-controls');
    var tools = document.querySelector('.bar .tools');
    if (!controls || !tools) return;
    var button = document.createElement('button');
    button.type = 'button';
    button.className = 'stage-toggle';
    button.title = 'Stage mode: show only the tab and its controls (s)';
    button.setAttribute('aria-label', 'Stage mode');
    button.setAttribute('aria-keyshortcuts', 's');
    function show() {
      button.setAttribute('aria-pressed', String(on));
      button.innerHTML = on ? STOP : PLAY;
      if (on) controls.append(button);
      else tools.insertBefore(button, tools.querySelector('.menu'));
    }
    button.addEventListener('click', function () {
      var focused = document.activeElement === button;
      on = !on;
      root.classList.toggle('stage', on);
      save(on);
      if (on) wake();
      else sleep();
      show();
      // moving the button between the top bar and controls drops its focus
      if (focused) button.focus();
    });
    show();
    wake();
    document.addEventListener('visibilitychange', wake);
  });
})();
