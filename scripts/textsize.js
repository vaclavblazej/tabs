// Text size section of the settings menu (theme.js) on a song page: scales the tab's font size (never its text).
// Auto lets fit.js enlarge it to fill the window; off sets data-autosize="off" on <html>.
(function () {
  'use strict';
  var SIZES = [0.7, 0.8, 0.9, 1, 1.15, 1.3, 1.5, 1.75, 2];
  var STORE = 'textsize';
  var AUTO_STORE = 'autosize';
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
  var auto = document.createElement('button');
  auto.type = 'button';
  auto.innerHTML = window.settingIcon('enlarge');
  auto.append(i18n.bind(document.createElement('span'), 'text', 'textsize.auto'));
  i18n.bind(auto, 'title', 'textsize.autoTitle');
  row.append(smaller, larger, auto);

  function setAuto(on) {
    auto.setAttribute('aria-pressed', String(on));
    if (on) document.documentElement.removeAttribute('data-autosize');
    else document.documentElement.setAttribute('data-autosize', 'off');
  }

  var automatic = true;
  try { automatic = localStorage.getItem(AUTO_STORE) !== 'off'; } catch (e) { /* storage unavailable */ }
  setAuto(automatic);
  auto.addEventListener('click', function () {
    automatic = !automatic;
    setAuto(automatic);
    try {
      if (automatic) localStorage.removeItem(AUTO_STORE);
      else localStorage.setItem(AUTO_STORE, 'off');
    } catch (e) { /* storage unavailable */ }
  });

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
