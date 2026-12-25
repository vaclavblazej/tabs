// Text size section of the settings menu (theme.js) on a song page: scales the tab's font size (never its text).
(function () {
  'use strict';
  var SIZES = [0.7, 0.8, 0.9, 1, 1.15, 1.3, 1.5, 1.75, 2];
  var STORE = 'textsize';
  var pre = document.querySelector('pre.tab');
  if (!pre || !window.settingItem) return;

  function load() {
    try {
      var i = SIZES.indexOf(parseFloat(localStorage.getItem(STORE)));
      return i >= 0 ? i : SIZES.indexOf(1);
    } catch (e) {
      return SIZES.indexOf(1);
    }
  }

  function save(size) {
    try {
      if (size === 1) localStorage.removeItem(STORE);
      else localStorage.setItem(STORE, String(size));
    } catch (e) { /* storage unavailable */ }
  }

  function button(label, name, title) {
    var b = document.createElement('button');
    b.type = 'button';
    b.textContent = label;
    i18n.bind(b, 'title', title);
    i18n.bind(b, 'aria-label', name);
    return b;
  }

  var index = load();
  var row = document.createElement('div');
  row.className = 'menu-row';
  var smaller = button('A−', 'textsize.smaller', 'textsize.smallerTitle');
  var larger = button('A+', 'textsize.larger', 'textsize.largerTitle');
  smaller.setAttribute('aria-keyshortcuts', '[');
  larger.setAttribute('aria-keyshortcuts', ']');
  row.append(smaller, larger);

  function set(i) {
    index = Math.max(0, Math.min(SIZES.length - 1, i));
    var first = index === 0;
    var last = index === SIZES.length - 1;
    var focused = document.activeElement;
    if (!first) smaller.disabled = false;
    if (!last) larger.disabled = false;
    // a button disabled under focus would drop the focus and close the menu
    if (first && focused === smaller) larger.focus();
    if (last && focused === larger) smaller.focus();
    smaller.disabled = first;
    larger.disabled = last;
    document.documentElement.style.setProperty('--text-size', String(SIZES[index]));
    save(SIZES[index]);
  }

  smaller.addEventListener('click', function () { set(index - 1); });
  larger.addEventListener('click', function () { set(index + 1); });

  window.settingItem('textsize.group', row);
  set(index);
})();
