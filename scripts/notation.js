// Chords section of the settings menu. Chord names: English (B, Bb) or German (H, B); sets
// data-notation on <html> and fires "notationchange" on the document, transpose.js renders the
// chords. Beat bars: data-bars="hide" on <html> hides the beams above chords. Loaded without
// defer so the saved choices apply before the first paint.
(function () {
  'use strict';
  var STORE = 'notation';
  var BARS_STORE = 'bars';
  var MODES = ['auto', 'english', 'german'];
  var LABELS = { auto: 'Auto', english: 'English: B, Bb', german: 'German: H, B' };
  var GERMAN_LANGS = ['cs', 'sk', 'de'];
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
    return GERMAN_LANGS.indexOf(lang.split('-')[0]) >= 0 ? 'german' : 'english';
  }

  var mode = MODES.indexOf(get(STORE)) >= 0 ? get(STORE) : 'auto';
  var bars = get(BARS_STORE) !== 'hide';
  root.setAttribute('data-notation', effective(mode));
  if (!bars) root.setAttribute('data-bars', 'hide');

  var BARS_ICON = '<svg viewBox="0 0 24 24" width="20" height="20" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M4 6h16M4 10h7"/><path d="M5 20h5M13 20h6" stroke-width="2.5"/></svg>';

  document.addEventListener('DOMContentLoaded', function () {
    if (!window.settingItem) return;
    var names = window.settingChoices({
      value: mode,
      choices: MODES.map(function (m) {
        return { value: m, html: '<span>' + LABELS[m] + '</span>', title: m === 'auto' ? 'German for Czech, Slovak or German browsers' : '' };
      }),
      pick: function (m) {
        mode = m;
        set(STORE, mode === 'auto' ? null : mode);
        root.setAttribute('data-notation', effective(mode));
        document.dispatchEvent(new Event('notationchange'));
      }
    });
    var toggle = document.createElement('button');
    toggle.type = 'button';
    toggle.title = 'Bars above chords that show how many beats each lasts';
    toggle.innerHTML = BARS_ICON + '<span>Beat bars</span>';
    toggle.setAttribute('aria-pressed', String(bars));
    toggle.addEventListener('click', function () {
      bars = !bars;
      toggle.setAttribute('aria-pressed', String(bars));
      set(BARS_STORE, bars ? null : 'hide');
      if (bars) root.removeAttribute('data-bars');
      else root.setAttribute('data-bars', 'hide');
    });
    window.settingItem('Chords', names, toggle);
  });
})();
