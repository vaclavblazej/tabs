// Transpose buttons on a song page: rewrite played and skipped chord names.
(function () {
  'use strict';
  var NAMES = {
    sharp: ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B'],
    flat: ['C', 'Db', 'D', 'Eb', 'E', 'F', 'Gb', 'G', 'Ab', 'A', 'Bb', 'B']
  };
  var STEPS = { C: 0, D: 2, E: 4, F: 5, G: 7, A: 9, B: 11 };
  // major keys written with flats; every other key uses sharps
  var FLAT_KEYS = [5, 10, 3, 8, 1, 6];
  var CHORD = /^([A-G][#b]?)(.*?)(?:\/([A-G][#b]?))?$/;
  var MAX = 11;
  var STORE = 'transpose:' + location.pathname;

  var pres = Array.prototype.filter.call(document.querySelectorAll('pre'), function (pre) {
    return pre.querySelector('.chord');
  });
  if (!pres.length || !document.querySelector('.play .transpose')) return;

  function step(note) {
    var s = STEPS[note[0]] + (note[1] === '#' ? 1 : note[1] === 'b' ? -1 : 0);
    return (s + 12) % 12;
  }

  function name(s, names) {
    return names[((s % 12) + 12) % 12];
  }

  // The song's key is the header's key, or else its first chord; a minor key
  // stands for its relative major. The transposed key decides between sharps and flats.
  var main = document.querySelector('main[data-key]');
  var first = main ? main.dataset.key : pres[0].querySelector('.chord').textContent.trim();
  function namesFor(offset) {
    var m = CHORD.exec(first);
    if (!m) return NAMES.sharp;
    var minor = /^m(?!aj)/.test(m[2]);
    var key = (step(m[1]) + (minor ? 3 : 0) + offset + 120) % 12;
    return FLAT_KEYS.indexOf(key) >= 0 ? NAMES.flat : NAMES.sharp;
  }

  function transpose(chord, offset, names) {
    var m = CHORD.exec(chord);
    if (!m) return chord;
    var out = name(step(m[1]) + offset, names) + m[2];
    return m[3] ? out + '/' + name(step(m[3]) + offset, names) : out;
  }

  var GERMAN = { B: 'H', Bb: 'B' };
  function german(note) { return GERMAN[note] || note; }
  function localize(chord) {
    if (document.documentElement.getAttribute('data-notation') !== 'german') return chord;
    var m = CHORD.exec(chord);
    if (!m) return chord;
    return german(m[1]) + m[2] + (m[3] ? '/' + german(m[3]) : '');
  }

  var sections = pres.flatMap(function (pre) {
    return Array.from(pre.querySelectorAll('.tab-section'));
  });
  // chord lines (.chord-line, .above) and the gaps joining a beam group hold spaces that keep the columns, too
  function flat(node) {
    var open = node.nodeType === 1 && node.matches('.chord-line, .above, .gap');
    return open ? Array.from(node.childNodes).flatMap(flat) : [node];
  }
  var blocks = sections.map(function (section) {
    return Array.from(section.childNodes).flatMap(flat).map(function (node) {
      return { node: node, text: node.textContent };
    });
  });

  // A chord that gets longer or shorter takes the difference from the first
  // run of spaces after it (keeping one space), so later chords keep their columns.
  function absorb(text, drift) {
    var lines = text.split('\n');
    var m = / +/.exec(lines[0]);
    if (m && drift) {
      var size = Math.max(1, m[0].length - drift);
      drift -= m[0].length - size;
      lines[0] = lines[0].slice(0, m.index) + new Array(size + 1).join(' ') + lines[0].slice(m.index + m[0].length);
    }
    return { text: lines.join('\n'), drift: lines.length > 1 ? 0 : drift };
  }

  function render(offset) {
    var names = namesFor(offset);
    var played = [];
    blocks.forEach(function (nodes) {
      var drift = 0;
      nodes.forEach(function (item) {
        var node = item.node;
        if (node.nodeType === 1 && node.matches('.chord, .skipped-chord')) {
          var chord = offset ? transpose(item.text, offset, names) : item.text;
          if (node.matches('.chord')) {
            played.push(chord);
            node.dataset.chord = chord;
          }
          var text = localize(chord);
          node.textContent = text;
          drift += text.length - item.text.length;
        } else if (node.nodeType === 3) {
          var r = absorb(item.text, drift);
          node.textContent = r.text;
          drift = r.drift;
        }
      });
    });
    pres.forEach(function (pre) {
      var width = Math.max.apply(null, pre.textContent.split('\n').map(function (line) {
        return Array.from(line).length;
      }));
      pre.style.setProperty('--cols', width);
    });
    // chords.js draws them, in English names
    document.dispatchEvent(new CustomEvent('songchords', { detail: played }));
  }

  function load() {
    try {
      var v = parseInt(localStorage.getItem(STORE), 10);
      return Math.abs(v) <= MAX ? v : 0;
    } catch (e) {
      return 0;
    }
  }

  function save(offset) {
    try {
      if (offset) localStorage.setItem(STORE, String(offset));
      else localStorage.removeItem(STORE);
    } catch (e) { /* storage unavailable */ }
  }

  // How hard the song is to play in each key: chord levels 1-5 from
  // chord_difficulty.json (build_site.py fills DIFFICULTY in).
  var DIFFICULTY = null /* chord_difficulty.json */;
  var ENHARMONIC = { 'C#': 'Db', 'Db': 'C#', 'D#': 'Eb', 'Eb': 'D#', 'F#': 'Gb', 'Gb': 'F#', 'G#': 'Ab', 'Ab': 'G#', 'A#': 'Bb', 'Bb': 'A#' };
  var used = {};
  blocks.forEach(function (nodes) {
    nodes.forEach(function (item) {
      var node = item.node;
      if (node.nodeType !== 1 || !node.classList.contains('chord')) return;
      var chord = item.text.trim().replace(/\?$/, '');
      if (CHORD.test(chord)) used[chord] = (used[chord] || 0) + 1;
    });
  });

  function lookup(root, rest, bass) {
    var table = DIFFICULTY.chords;
    var roots = [root, ENHARMONIC[root]];
    var basses = bass ? [bass, ENHARMONIC[bass]] : [null];
    for (var i = 0; i < roots.length; i++) {
      for (var j = 0; j < basses.length; j++) {
        if (!roots[i] || (bass && !basses[j])) continue;
        var level = table[roots[i] + rest + (basses[j] ? '/' + basses[j] : '')];
        if (level) return level;
      }
    }
    return 0;
  }

  // a chord missing from the table counts as its plain triad
  function level(chord) {
    var m = CHORD.exec(chord);
    if (!m) return 0;
    return lookup(m[1], m[2], m[3]) || lookup(m[1], m[2]) ||
      (/dim|aug/.test(m[2]) ? 3 : lookup(m[1], /^m(?!aj)/.test(m[2]) ? 'm' : '')) || 4;
  }

  // mostly the average chord, partly the hardest one; a chord played
  // more often weighs only slightly more (16 times = twice once)
  function difficulty(offset) {
    var sum = 0, weights = 0, max = 0;
    Object.keys(used).forEach(function (chord) {
      var l = level(transpose(chord, offset, NAMES.sharp));
      var w = Math.pow(used[chord], 0.25);
      sum += l * w;
      weights += w;
      max = Math.max(max, l);
    });
    return weights ? 0.6 * sum / weights + 0.4 * max : 0;
  }

  // green (1) to red (5)
  function hue(d) {
    return Math.round(120 * (5 - Math.max(1, Math.min(5, d))) / 4);
  }

  function key(offset) {
    return transpose(first, offset, namesFor(offset));
  }

  function signed(n) {
    return n > 0 ? '+' + n : n < 0 ? '−' + -n : '0';
  }

  function button(label, name, title) {
    var b = document.createElement('button');
    b.type = 'button';
    b.textContent = label;
    i18n.bind(b, 'title', title);
    i18n.bind(b, 'aria-label', name);
    return b;
  }

  // the button's background shows how hard the key is
  function tint(button, d) {
    button.classList.toggle('rated', !!d);
    if (d) button.style.setProperty('--hue', hue(d));
  }

  var offset = load();
  var rated = DIFFICULTY && Object.keys(used).length;
  var box = document.querySelector('.play .transpose');
  box.setAttribute('role', 'group');
  i18n.bind(box, 'aria-label', 'transpose.label');
  var down = button('−1', 'transpose.down', 'transpose.downTitle');
  var up = button('+1', 'transpose.up', 'transpose.upTitle');
  var reset = button('0', 'transpose.reset', 'transpose.resetTitle');
  down.setAttribute('aria-keyshortcuts', '-');
  up.setAttribute('aria-keyshortcuts', 'Plus =');
  reset.setAttribute('aria-keyshortcuts', '0');
  // shows the shift, joined to the key menu's button
  reset.className = 'key-reset';

  // the key menu: every key from a fifth down to a fifth up, lowest first like the −1 and +1 around it
  var menu = document.createElement('div');
  menu.className = 'menu key-menu';
  var toggle = document.createElement('button');
  toggle.type = 'button';
  toggle.className = 'key-toggle';
  toggle.setAttribute('aria-haspopup', 'true');
  toggle.setAttribute('aria-expanded', 'false');
  i18n.bind(toggle, 'title', rated ? 'transpose.chooseRated' : 'transpose.choose');
  var list = document.createElement('div');
  list.className = 'menu-list';
  list.hidden = true;
  var heading = i18n.bind(document.createElement('p'), 'text', rated ? 'transpose.chooseRated' : 'transpose.choose');
  heading.className = 'menu-heading';
  var grid = document.createElement('div');
  grid.className = 'key-grid';
  list.append(heading, grid);
  var options = [];
  for (var o = -5; o <= 6; o++) {
    var item = document.createElement('button');
    item.type = 'button';
    item.dataset.offset = o;
    var d = rated ? difficulty(o) : 0;
    var shift = document.createElement('span');
    shift.className = 'key-shift';
    shift.textContent = signed(o);
    var keyName = document.createElement('span');
    keyName.className = 'key-name chord';
    item.append(shift, keyName);
    tint(item, d);
    if (d) {
      var score = document.createElement('span');
      score.className = 'key-score';
      score.textContent = d.toFixed(1);
      i18n.bind(score, 'title', 'transpose.score', { d: d.toFixed(1) });
      item.append(score);
    }
    item.addEventListener('click', function () {
      set(parseInt(this.dataset.offset, 10), true);
      close();
      toggle.focus();
    });
    grid.append(item);
    options.push(item);
  }
  menu.append(toggle, list);
  var split = document.createElement('span');
  split.className = 'key-split';
  split.append(reset, menu);

  // below the buttons, moved left where it would stick out of the page's column
  function place() {
    var room = box.closest('.song-toolbar').getBoundingClientRect().right - box.getBoundingClientRect().left;
    list.style.left = Math.min(0, room - list.offsetWidth) + 'px';
  }
  function open() {
    list.hidden = false;
    place();
    toggle.setAttribute('aria-expanded', 'true');
    (list.querySelector('[aria-pressed="true"]') || options[0]).focus();
  }
  function close() {
    list.hidden = true;
    toggle.setAttribute('aria-expanded', 'false');
  }
  window.addEventListener('resize', function () { if (!list.hidden) place(); });
  toggle.addEventListener('click', function () {
    if (list.hidden) open();
    else close();
  });
  document.addEventListener('click', function (e) {
    if (!menu.contains(e.target)) close();
  });
  menu.addEventListener('keydown', function (e) {
    if (list.hidden) return;
    if (e.key === 'Escape') {
      close();
      toggle.focus();
    } else if (/^Arrow/.test(e.key)) {
      var row = options.filter(function (item) { return item.offsetTop === options[0].offsetTop; }).length;
      var move = { ArrowRight: 1, ArrowLeft: -1, ArrowDown: row, ArrowUp: -row }[e.key];
      var i = options.indexOf(document.activeElement);
      options[i < 0 ? 0 : (i + move + options.length) % options.length].focus();
      e.preventDefault();
    }
  });
  menu.addEventListener('focusout', function (e) {
    if (!menu.contains(e.relatedTarget)) close();
  });

  var status = document.createElement('span');
  status.className = 'visually-hidden';
  status.setAttribute('aria-live', 'polite');
  box.append(i18n.bind(document.createElement('span'), 'text', 'transpose.label'), ' ', down, ' ', split, ' ', up, status);

  // the text over invisible copies of all it can be, so its width never changes
  function steady(className, text, all) {
    var span = document.createElement('span');
    span.className = 'steady ' + className;
    [text].concat(all).forEach(function (t) {
      span.append(Object.assign(document.createElement('span'), { textContent: t }));
    });
    return span;
  }

  var SHIFTS = [];
  for (var n = -MAX; n <= MAX; n++) SHIFTS.push(signed(n));

  // key names follow the chord notation setting, like the chords in the tab
  function labels() {
    var keys = options.map(function (item) {
      return item.querySelector('.key-name').textContent = localize(key(parseInt(item.dataset.offset, 10)));
    });
    var d = rated ? difficulty(offset) : 0;
    tint(toggle, d);
    tint(reset, d);
    reset.replaceChildren(steady('key-shift', signed(offset), SHIFTS));
    toggle.replaceChildren(steady('chord', localize(key(offset)), keys));
    var args = { s: signed(offset), key: localize(key(offset)) };
    i18n.bind(toggle, 'aria-label', d ? 'transpose.nowRated' : 'transpose.now', Object.assign(args, { d: d.toFixed(1) }));
  }

  function set(value, announce) {
    offset = Math.max(-MAX, Math.min(MAX, value));
    var args = { n: Math.abs(offset), s: signed(offset) };
    if (announce) status.textContent = i18n.t(offset ? 'transpose.status' : 'transpose.original', args);
    var focused = document.activeElement;
    reset.disabled = !offset;
    down.disabled = offset <= -MAX;
    up.disabled = offset >= MAX;
    // a button disabled under keyboard focus would drop the focus to the page
    if (focused && focused.disabled) toggle.focus();
    // keys an octave apart are the same menu entry
    var same = ((offset + 5) % 12 + 12) % 12 - 5;
    options.forEach(function (item) {
      item.setAttribute('aria-pressed', String(parseInt(item.dataset.offset, 10) === same));
    });
    render(offset);
    labels();
    save(offset);
  }

  down.addEventListener('click', function () { set(offset - 1, true); });
  up.addEventListener('click', function () { set(offset + 1, true); });
  reset.addEventListener('click', function () { set(0, true); });

  document.addEventListener('notationchange', function () { render(offset); labels(); });
  document.addEventListener('langchange', function () { status.textContent = ''; });
  set(offset);
})();
