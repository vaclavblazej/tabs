// Show and Chord names sections of the settings menu. Show: data-display on <html> is "text" (chords
// hidden), "chords" (no beams above them) or unset (everything). Chord names: English (B, Bb) or
// German (H, B); sets data-notation on <html> and fires "notationchange" on the document,
// transpose.js renders the chords. Auto is German when the site is in Czech (i18n.js) or the
// browser in German. Loaded without defer so the saved choices apply before the first paint.
(function () {
  'use strict';
  var STORE = 'notation';
  var DISPLAY_STORE = 'display';
  var DISPLAYS = ['text', 'chords', 'bars'];
  var MODES = ['auto', 'english', 'german'];
  var root = document.documentElement;

  function get(key) {
    try { return localStorage.getItem(key); } catch (e) { return null; }
  }

  function set(key, value) {
    try {
      if (value === null) localStorage.removeItem(key);
      else localStorage.setItem(key, value);
    } catch (e) { /* storage unavailable */ }
  }

  function effective(mode) {
    if (mode !== 'auto') return mode;
    var lang = ((navigator.languages && navigator.languages[0]) || navigator.language || '').toLowerCase();
    return i18n.lang === 'cs' || lang.split('-')[0] === 'de' ? 'german' : 'english';
  }

  function show() {
    var notation = effective(mode);
    if (root.getAttribute('data-notation') === notation) return;
    root.setAttribute('data-notation', notation);
    document.dispatchEvent(new Event('notationchange'));
  }

  function load() {
    return MODES.indexOf(get(STORE)) >= 0 ? get(STORE) : 'auto';
  }

  var mode = load();
  var display = DISPLAYS.indexOf(get(DISPLAY_STORE)) >= 0 ? get(DISPLAY_STORE) : 'bars';
  root.setAttribute('data-notation', effective(mode));
  document.addEventListener('langchange', show);
  // over a song, follow the choice made in its top bar (overlay.js)
  window.addEventListener('storage', function () {
    if (!root.classList.contains('embedded')) return;
    mode = load();
    show();
  });

  function applyDisplay(value) {
    if (value === 'bars') root.removeAttribute('data-display');
    else root.setAttribute('data-display', value);
  }
  applyDisplay(display);

  document.addEventListener('DOMContentLoaded', function () {
    if (!window.settingGroup) return;
    window.settingGroup({
      title: 'display.heading',
      value: display,
      choices: DISPLAYS.map(function (d) {
        return { value: d, html: window.settingIcon(d), label: 'display.' + d, title: 'display.' + d + 'Title' };
      }),
      pick: function (d) {
        applyDisplay(d);
        set(DISPLAY_STORE, d === 'bars' ? null : d);
      }
    });
    window.settingGroup({
      title: 'chords.heading',
      value: mode,
      choices: MODES.map(function (m) {
        return { value: m, html: window.settingIcon({ auto: 'globe', english: 'B', german: 'H' }[m]), label: 'chords.' + m, title: m === 'auto' ? 'chords.autoTitle' : '' };
      }),
      pick: function (m) {
        mode = m;
        set(STORE, mode === 'auto' ? null : mode);
        show();
      }
    });
  });
})();
