// Chord names in the settings menu: English (B, Bb) or German (H, B). Sets data-notation on <html>
// and fires "notationchange" on the document; transpose.js renders the chords.
(function () {
  'use strict';
  var STORE = 'notation';
  var MODES = ['auto', 'english', 'german'];
  var LABELS = { auto: 'Auto', english: 'English: B, Bb', german: 'German: H, B' };
  var GERMAN_LANGS = ['cs', 'sk', 'de'];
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

  function effective(mode) {
    if (mode !== 'auto') return mode;
    var lang = ((navigator.languages && navigator.languages[0]) || navigator.language || '').toLowerCase();
    return GERMAN_LANGS.indexOf(lang.split('-')[0]) >= 0 ? 'german' : 'english';
  }

  var mode = load();
  root.setAttribute('data-notation', effective(mode));

  document.addEventListener('DOMContentLoaded', function () {
    if (!window.settingGroup) return;
    window.settingGroup({
      title: 'Chord names',
      value: mode,
      choices: MODES.map(function (m) {
        return { value: m, html: '<span>' + LABELS[m] + '</span>', title: m === 'auto' ? 'German for Czech, Slovak or German browsers' : '' };
      }),
      pick: function (m) {
        mode = m;
        save(mode);
        root.setAttribute('data-notation', effective(mode));
        document.dispatchEvent(new Event('notationchange'));
      }
    });
  });
})();
