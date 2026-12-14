// Transpose buttons on a song page: rewrite the text of each <span class="chord">.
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
  if (!pres.length) return;

  function step(note) {
    var s = STEPS[note[0]] + (note[1] === '#' ? 1 : note[1] === 'b' ? -1 : 0);
    return (s + 12) % 12;
  }

  function name(s, names) {
    return names[((s % 12) + 12) % 12];
  }

  // The song's key is guessed from its first chord: a minor chord stands for
  // its relative major. The transposed key decides between sharps and flats.
  var first = pres[0].querySelector('.chord').textContent;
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
  // chord lines (.above) and the gaps joining a beam group hold spaces that keep the columns, too
  function flat(node) {
    var open = node.nodeType === 1 && (node.classList.contains('above') || node.classList.contains('gap'));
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
    blocks.forEach(function (nodes) {
      var drift = 0;
      nodes.forEach(function (item) {
        var node = item.node;
        if (node.nodeType === 1 && node.classList.contains('chord')) {
          var text = localize(offset ? transpose(item.text, offset, names) : item.text);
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

  function button(label, name, title) {
    var b = document.createElement('button');
    b.type = 'button';
    b.textContent = label;
    i18n.bind(b, 'title', title);
    i18n.bind(b, 'aria-label', name);
    return b;
  }

  var offset = load();
  var box = document.createElement('p');
  box.className = 'transpose';
  box.setAttribute('role', 'group');
  i18n.bind(box, 'aria-label', 'transpose.label');
  var down = button('−1', 'transpose.down', 'transpose.downTitle');
  var reset = button('0', 'transpose.reset', 'transpose.resetTitle');
  var up = button('+1', 'transpose.up', 'transpose.upTitle');
  down.setAttribute('aria-keyshortcuts', '-');
  reset.setAttribute('aria-keyshortcuts', '0');
  up.setAttribute('aria-keyshortcuts', 'Plus =');
  var status = document.createElement('span');
  status.className = 'visually-hidden';
  status.setAttribute('aria-live', 'polite');
  box.append(i18n.bind(document.createElement('span'), 'text', 'transpose.label'), ' ', down, ' ', reset, ' ', up, status);

  function set(value, announce) {
    offset = Math.max(-MAX, Math.min(MAX, value));
    reset.textContent = offset > 0 ? '+' + offset : offset < 0 ? '−' + -offset : '0';
    var args = { n: Math.abs(offset), s: reset.textContent };
    i18n.bind(reset, 'aria-label', offset ? 'transpose.resetNow' : 'transpose.reset', args);
    if (announce) status.textContent = i18n.t(offset ? 'transpose.status' : 'transpose.original', args);
    var focused = document.activeElement;
    reset.disabled = !offset;
    down.disabled = offset <= -MAX;
    up.disabled = offset >= MAX;
    // a button disabled under keyboard focus would drop the focus to the page
    if (focused && focused.disabled) (focused === reset ? up : reset).focus();
    render(offset);
    save(offset);
  }

  down.addEventListener('click', function () { set(offset - 1, true); });
  up.addEventListener('click', function () { set(offset + 1, true); });
  reset.addEventListener('click', function () { set(0, true); });

  document.querySelector('.song-controls').append(box);
  document.addEventListener('notationchange', function () { render(offset); });
  document.addEventListener('langchange', function () { status.textContent = ''; });
  set(offset);
})();
