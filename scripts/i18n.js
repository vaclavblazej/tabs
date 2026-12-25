// Site language, English or Czech: the Language section of the settings menu switches every
// text at once. Elements name their string with data-i18n attributes (see i18n.py); scripts
// use i18n.t() and i18n.bind(), and a "langchange" event on the document. build_site.py puts
// strings.json in place of the placeholder below. Loaded first, without defer, so a saved
// language applies before the first paint.
(function () {
  'use strict';
  var STRINGS = {} /* STRINGS */;
  var STORE = 'lang';
  var LANGS = { en: 'en-US', cs: 'cs-CZ' };
  var ATTRS = ['title', 'aria-label', 'placeholder', 'content'];
  var CONTENT = '[data-i18n],[data-i18n-html]';
  var SELECTOR = CONTENT + ',' + ATTRS.map(function (a) { return '[data-i18n-' + a + ']'; }).join(',');
  var root = document.documentElement;

  function stored() {
    try { return localStorage.getItem(STORE); } catch (e) { return null; }
  }

  function store(value) {
    try {
      if (value === 'auto') localStorage.removeItem(STORE);
      else localStorage.setItem(STORE, value);
    } catch (e) { /* storage unavailable */ }
  }

  // Slovak readers get Czech, everyone else English
  function browser() {
    var first = ((navigator.languages && navigator.languages[0]) || navigator.language || '').toLowerCase().split('-')[0];
    return first === 'cs' || first === 'sk' ? 'cs' : 'en';
  }

  var mode = LANGS.hasOwnProperty(stored()) ? stored() : 'auto';
  var lang = mode === 'auto' ? browser() : mode;
  root.lang = LANGS[lang];

  var rules = {};
  function plural(n) {
    rules[lang] = rules[lang] || new Intl.PluralRules(LANGS[lang]);
    return rules[lang].select(n);
  }

  function escapeHtml(text) {
    return text.replace(/[&<>"']/g, function (c) { return '&#' + c.charCodeAt(0) + ';'; });
  }

  // the string in the current language; args fill {name}, args.n picks the plural form
  function t(key, args, html) {
    var entry = STRINGS[key];
    if (!entry) {
      if (window.console) console.warn('i18n: no string ' + key);
      return key;
    }
    args = args || {};
    var value = entry[lang];
    if (typeof value === 'object') value = value[plural(Number(args.n))] || value.other;
    return value.replace(/\{(\w+)\}/g, function (m, name) {
      if (!args.hasOwnProperty(name)) return m;
      return html ? escapeHtml(String(args[name])) : String(args[name]);
    });
  }

  function translate(el) {
    var args = el.hasAttribute('data-i18n-args') ? JSON.parse(el.getAttribute('data-i18n-args')) : null;
    var key = el.getAttribute('data-i18n');
    if (key) el.textContent = t(key, args);
    key = el.getAttribute('data-i18n-html');
    if (key) el.innerHTML = t(key, args, true);
    ATTRS.forEach(function (name) {
      var k = el.getAttribute('data-i18n-' + name);
      if (k) el.setAttribute(name, t(k, args));
    });
  }

  function translateAll(node) {
    if (node.nodeType !== 1 && node.nodeType !== 9) return;
    if (node.nodeType === 1 && node.matches(SELECTOR)) translate(node);
    Array.prototype.forEach.call(node.querySelectorAll(SELECTOR), translate);
  }

  // what: 'text', 'html' or an attribute name; args are merged with those bound before
  function bind(el, what, key, args) {
    el.setAttribute(what === 'text' ? 'data-i18n' : 'data-i18n-' + what, key);
    if (args) {
      var old = el.hasAttribute('data-i18n-args') ? JSON.parse(el.getAttribute('data-i18n-args')) : {};
      Object.keys(args).forEach(function (k) { old[k] = args[k]; });
      el.setAttribute('data-i18n-args', JSON.stringify(old));
    }
    translate(el);
    return el;
  }

  function apply(next) {
    if (next === lang) return;
    lang = next;
    root.lang = LANGS[lang];
    translateAll(document);
    document.dispatchEvent(new Event('langchange'));
  }

  window.i18n = {
    t: t,
    bind: bind,
    translate: translateAll,
    get lang() { return lang; }
  };

  // the pages are built in English: translate them while they are parsed, before the first paint
  if (lang !== 'en') {
    var observer = new MutationObserver(function (records) {
      records.forEach(function (record) {
        // text added to an element translated before it was complete
        var owner = record.target.nodeType === 1 && record.target.closest(CONTENT);
        if (owner) translate(owner);
        Array.prototype.forEach.call(record.addedNodes, translateAll);
      });
      observer.takeRecords(); // the changes made here
    });
    observer.observe(root, { childList: true, subtree: true });
    document.addEventListener('DOMContentLoaded', function () {
      observer.disconnect();
      translateAll(document);
    });
  }

  window.addEventListener('languagechange', function () {
    if (mode === 'auto') apply(browser());
  });

  // over a song, follow the language chosen in its top bar (overlay.js)
  window.addEventListener('storage', function () {
    if (!root.classList.contains('embedded')) return;
    mode = LANGS.hasOwnProperty(stored()) ? stored() : 'auto';
    apply(mode === 'auto' ? browser() : mode);
  });

  document.addEventListener('DOMContentLoaded', function () {
    if (!window.settingGroup) return;
    window.settingGroup({
      title: 'settings.language',
      value: mode,
      choices: [
        { value: 'auto', html: window.settingIcon('globe'), label: 'settings.languageAuto', title: 'settings.languageAutoTitle' },
        { value: 'en', html: window.settingIcon('EN') + '<span lang="en">English</span>' },
        { value: 'cs', html: window.settingIcon('CS') + '<span lang="cs">Čeština</span>' }
      ],
      pick: function (value) {
        mode = value;
        store(mode);
        apply(mode === 'auto' ? browser() : mode);
      }
    });
  });
})();
