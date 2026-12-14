// Text size buttons on a song page: scale the tab's font size (never its text).
(function () {
  'use strict';
  var SIZES = [0.7, 0.8, 0.9, 1, 1.15, 1.3, 1.5, 1.75, 2];
  var STORE = 'textsize';
  var pre = document.querySelector('pre.tab');
  if (!pre) return;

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
  var box = document.createElement('p');
  box.className = 'textsize';
  box.setAttribute('role', 'group');
  i18n.bind(box, 'aria-label', 'textsize.group');
  var smaller = button('A−', 'textsize.smaller', 'textsize.smallerTitle');
  var larger = button('A+', 'textsize.larger', 'textsize.largerTitle');
  smaller.setAttribute('aria-keyshortcuts', '[');
  larger.setAttribute('aria-keyshortcuts', ']');
  box.append(i18n.bind(document.createElement('span'), 'text', 'textsize.label'), ' ', smaller, ' ', larger);

  function set(i) {
    index = Math.max(0, Math.min(SIZES.length - 1, i));
    var focused = document.activeElement;
    smaller.disabled = index === 0;
    larger.disabled = index === SIZES.length - 1;
    // a button disabled under keyboard focus would drop the focus to the page
    if (focused && focused.disabled) (focused === smaller ? larger : smaller).focus();
    document.documentElement.style.setProperty('--text-size', String(SIZES[index]));
    save(SIZES[index]);
  }

  smaller.addEventListener('click', function () { set(index - 1); });
  larger.addEventListener('click', function () { set(index + 1); });

  document.querySelector('.song-controls').append(box);
  set(index);
})();
