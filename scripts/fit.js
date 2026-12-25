// Columns section of the settings menu (theme.js) on a song page, and the layout of the tab: its columns (Auto: as
// few as fit it best in the window below the song's header) and its font size, enlarged to fill the window
// unless textsize.js turned that off (data-autosize on <html>).
(function () {
  'use strict';
  var STORE = 'columns';
  var COUNTS = [1, 2, 3, 4];
  var GROW = 4; // px (3 points) at most above the chosen size
  var STEP = 0.25;
  var MARGIN = 8; // px left free below the tab
  var root = document.documentElement;
  var pre = document.querySelector('pre.tab');
  if (!pre || !window.settingGroup) return;
  var toolbar = document.querySelector('.song-toolbar');
  var sections = Math.max(1, pre.querySelectorAll('.tab-section').length);
  var chosen = load(); // 0: auto
  var top = null;
  var measured;

  function load() {
    try {
      var n = parseInt(localStorage.getItem(STORE), 10);
      return COUNTS.indexOf(n) >= 0 ? n : 0;
    } catch (e) {
      return 0;
    }
  }

  function save() {
    try {
      if (chosen) localStorage.setItem(STORE, String(chosen));
      else localStorage.removeItem(STORE);
    } catch (e) { /* storage unavailable */ }
  }

  // the tab's place on the unscrolled page; opening the song's details does not change it
  function findTop() {
    if (top === null || !toolbar || !toolbar.querySelector('details[open]')) {
      top = pre.getBoundingClientRect().top + window.scrollY;
    }
    return top;
  }

  function space() {
    // clientHeight, unlike innerHeight, stays the same when a phone hides its address bar
    return { width: pre.parentElement.clientWidth, height: root.clientHeight - findTop() - MARGIN };
  }

  function fit() {
    pre.classList.remove('fitted');
    var room = space();
    measured = room;
    var base = parseFloat(getComputedStyle(pre).fontSize);

    function measure(columns, size) {
      pre.style.setProperty('--fit-columns', columns);
      pre.style.setProperty('--fit-size', size + 'px');
      var box = pre.getBoundingClientRect();
      return { wide: box.width > room.width + 0.5, height: box.height, over: Math.max(0, box.height - room.height) };
    }

    pre.classList.add('fitted', 'measuring-fit');
    // auto: the fewest columns with the least overflow; chosen: that many, but no empty ones
    // and none that would not fit side by side
    var most = Math.min(sections, chosen || sections);
    function low(m) { return chosen ? m.height : m.over; }
    var columns = 1;
    var best = measure(1, base);
    for (var n = 2; n <= most && (chosen || best.over); n++) {
      var next = measure(n, base);
      if (next.wide) break;
      if (low(next) < low(best) - 0.5) {
        columns = n;
        best = next;
      }
    }
    var size = base;
    if (root.getAttribute('data-autosize') !== 'off' && !best.over && !best.wide) {
      var steps = 0;
      var high = GROW / STEP;
      while (steps < high) {
        var middle = Math.ceil((steps + high) / 2);
        var larger = measure(columns, base + middle * STEP);
        if (larger.wide || larger.over) high = middle - 1;
        else steps = middle;
      }
      size = base + steps * STEP;
    }
    measure(columns, size);
    pre.classList.remove('measuring-fit');
  }

  function refit() {
    var room = space();
    if (!measured || room.width !== measured.width || Math.abs(room.height - measured.height) > 0.5) fit();
  }

  window.settingGroup({
    title: 'columns.group',
    value: chosen,
    choices: [{ value: 0, html: window.settingIcon('fitColumns'), label: 'columns.auto', title: 'columns.autoTitle' }].concat(COUNTS.map(function (n) {
      return { value: n, html: window.settingIcon(n) + '<span>' + n + '</span>' };
    })),
    pick: function (value) {
      chosen = value;
      save();
      fit();
    }
  });

  fit();
  window.addEventListener('resize', refit);
  var watch = new ResizeObserver(refit);
  watch.observe(pre.parentElement);
  if (toolbar) watch.observe(toolbar);
  // the tab's text changed (transpose.js), its text size (textsize.js) or the shown parts (notation.js)
  document.addEventListener('songchords', fit);
  new MutationObserver(fit).observe(root, { attributes: true, attributeFilter: ['data-display', 'data-autosize', 'style'] });
})();
