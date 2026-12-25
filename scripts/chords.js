// Chord diagrams. window.chordDiagram(name, shape) draws one as an SVG, from a shape of
// chord_shapes.json ("x32010 x32010": frets, fingers). On chords.html it shows the
// chords of one level or all, with a search; on a song page, the chords of the song. build_site.py writes in the shapes.
(function () {
  'use strict';
  var SHAPES = null /* chord_shapes.json */;
  var NS = 'http://www.w3.org/2000/svg';
  var LETTERS = 'CDEFGAB';
  var PITCH = [0, 2, 4, 5, 7, 9, 11];
  var STRINGS = [4, 9, 2, 7, 11, 4];
  var OTHER = { 'C#': 'Db', 'D#': 'Eb', 'F#': 'Gb', 'G#': 'Ab', 'A#': 'Bb', Db: 'C#', Eb: 'D#', Gb: 'F#', Ab: 'G#', Bb: 'A#' };
  var GAP = 12;
  var FRET = 22;

  function pitch(note) {
    return (PITCH[LETTERS.indexOf(note[0])] + (note[1] === '#' ? 1 : note[1] === 'b' ? 11 : 0)) % 12;
  }

  function parse(name) {
    var m = /^([A-G][#b]?).*?(?:\/([A-G][#b]?))?$/.exec(name);
    return { root: m[1], bass: m[2] };
  }

  function shown(name) {
    if (document.documentElement.getAttribute('data-notation') !== 'german') return name;
    return name.replace(/Bb?/g, function (n) { return n === 'Bb' ? 'B' : 'H'; });
  }

  window.chordDiagram = function (name, shape) {
    var chord = parse(name);
    var frets = shape.split(' ')[0].split('');
    var fingers = shape.split(' ')[1];
    var pressed = frets.filter(function (f) { return f > 0; }).map(Number);
    var last = Math.max.apply(null, pressed);
    var first = last <= 4 ? 1 : Math.min.apply(null, pressed);
    var rows = Math.max(4, last - first + 1);
    var length = rows * FRET;
    var width = 5 * GAP + 40;
    var height = length + 36;
    var svg = document.createElementNS(NS, 'svg');
    svg.setAttribute('viewBox', '0 0 ' + width + ' ' + height);
    svg.setAttribute('width', width);
    svg.setAttribute('height', height);
    svg.setAttribute('class', 'chord-diagram');
    svg.setAttribute('role', 'img');
    svg.setAttribute('aria-label', shown(name) + ': ' + frets.join(' '));

    // s: string from low E, along: distance from the nut
    function at(s, along) {
      return [20 + s * GAP, 26 + along];
    }

    function add(tag, cls, attributes, text) {
      var el = document.createElementNS(NS, tag);
      el.setAttribute('class', cls);
      Object.keys(attributes).forEach(function (k) { el.setAttribute(k, attributes[k]); });
      if (text) el.textContent = text;
      svg.append(el);
    }

    function line(cls, a, b) {
      add('line', cls, { x1: a[0], y1: a[1], x2: b[0], y2: b[1] });
    }

    function middle(fret) { return (fret - first + .5) * FRET; }

    for (var s = 0; s < 6; s++) line('string', at(s, 0), at(s, length));
    for (var r = 0; r <= rows; r++) {
      line(r === 0 && first === 1 ? 'nut' : 'fret', at(0, r * FRET), at(5, r * FRET));
    }
    if (first > 1) {
      add('text', 'position', { x: 7, y: 26 + FRET / 2 }, String(first));
    }

    // one finger on more strings is a barre
    '1234'.split('').forEach(function (finger) {
      var from = fingers.indexOf(finger);
      var to = fingers.lastIndexOf(finger);
      if (from < to) line('barre', at(from, middle(+frets[from])), at(to, middle(+frets[from])));
    });

    frets.forEach(function (fret, i) {
      var open = !(fret > 0);
      var c = at(i, open ? -13 : middle(+fret));
      if (fret === 'x') {
        line('muted', [c[0] - 3.5, c[1] - 3.5], [c[0] + 3.5, c[1] + 3.5]);
        line('muted', [c[0] - 3.5, c[1] + 3.5], [c[0] + 3.5, c[1] - 3.5]);
        return;
      }
      var p = (STRINGS[i] + +fret) % 12;
      var root = p === pitch(chord.root) ? ' root' : '';
      add('circle', (open ? 'open' : 'dot') + root, { cx: c[0], cy: c[1], r: open ? 4 : 5.7 });
      if (!open) add('text', 'dot-label' + root, { x: c[0], y: c[1] }, fingers[i]);
    });
    return svg;
  };

  // "Ami", "a min" and "am" all find Am
  function fold(text) {
    return text.toLowerCase().replace(/\s+/g, '').replace(/min?/, 'm');
  }

  // the name in both spellings: C#m and Dbm, D/F# and D/Gb
  function spellings(name) {
    var m = /^([A-G][#b]?)(.*?)(?:\/([A-G][#b]?))?$/.exec(name);
    var names = [];
    [m[1], OTHER[m[1]]].forEach(function (root) {
      [m[3], OTHER[m[3]]].forEach(function (bass, i) {
        if (root && (bass || !i)) names.push(root + m[2] + (bass ? '/' + bass : ''));
      });
    });
    return names;
  }

  // the start of the name, or a part after the root: "dim", "7", "/G"
  function matches(name, query) {
    var text = fold(shown(name));
    // "c" doesn't find C#
    if (text.indexOf(query) === 0) return query.length !== 1 || !/[#b]/.test(text[1] || '');
    if (/^[a-h]$/.test(query)) return false;
    var rest = text.slice(shown(parse(name).root).length);
    if (query.indexOf('/') < 0) rest = rest.split('/')[0];
    return rest.indexOf(query) >= 0;
  }

  function item(name, shape, easier) {
    var li = document.createElement('li');
    var title = document.createElement('b');
    title.textContent = shown(name);
    li.append(title);
    if (easier) li.append(' ', i18n.bind(document.createElement('small'), 'text', 'diagrams.easier'));
    li.append(window.chordDiagram(name, shape));
    return li;
  }

  // On a song page: the chords of the song, in the order they come, as transpose.js reports them.
  var ALIAS = { 4: 'sus4', add2: 'add9', '-dim': 'dim', '+': 'aug' };
  // rarer types and slash chords without a shape are played as a simpler chord
  var SIMPLER = { m9: 'm7', maj9: 'maj7', '6/9': '6' };
  function find(name) {
    var m = /^([A-G][#b]?)(.*?)(?:\/([A-G][#b]?))?$/.exec(name);
    if (!m) return null;
    var type = ALIAS[m[2]] || m[2];
    function get(type, bass) {
      return spellings(m[1] + type + (bass ? '/' + bass : '')).filter(function (n) { return SHAPES.chords[n]; })[0];
    }
    return get(type, m[3]) || get(type) || (SIMPLER[type] && get(SIMPLER[type])) || null;
  }

  function same(a, b) {
    var x = parse(a);
    var y = parse(b);
    return pitch(x.root) === pitch(y.root) && !x.bass === !y.bass && (!x.bass || pitch(x.bass) === pitch(y.bass));
  }

  // the usual diagram of a chord for the hint bubble (beats.js), or null
  window.chordHint = function (text) {
    var name = text.trim().replace(/\?$/, '');
    var found = find(name);
    if (!found) return null;
    var hint = document.createElement('span');
    hint.className = 'chord-hint';
    if (!same(name, found)) hint.append(i18n.bind(document.createElement('small'), 'text', 'diagrams.playAs', { chord: shown(found) }));
    hint.append(window.chordDiagram(name, SHAPES.chords[found][0]));
    return hint;
  };

  function songChords(names) {
    var box = document.querySelector('.song-chords');
    if (!box) return;
    var list = document.createElement('ul');
    var seen = {};
    names.forEach(function (text) {
      var name = text.trim().replace(/\?$/, '');
      if (!name || seen[name]) return;
      seen[name] = true;
      var found = find(name);
      if (!found) {
        var li = document.createElement('li');
        var title = document.createElement('b');
        title.textContent = shown(name);
        li.append(title, ' ', i18n.bind(document.createElement('small'), 'text', 'diagrams.none'));
        list.append(li);
        return;
      }
      SHAPES.chords[found].forEach(function (shape, i) {
        var li = item(name, shape, i > 0);
        if (!same(name, found)) {
          li.querySelector('b').after(' ', i18n.bind(document.createElement('small'), 'text', 'diagrams.playAs', { chord: shown(found) }));
        }
        list.append(li);
      });
    });
    box.replaceChildren(list);
  }
  document.addEventListener('songchords', function (e) { songChords(e.detail); });

  function level(name) {
    return Object.keys(SHAPES.levels).filter(function (l) { return SHAPES.levels[l].indexOf(name) >= 0; })[0] || 'advanced';
  }

  // tags of a chord, from its usual shape and its type
  var TAGS = {
    open: function (shape) { return shape.split(' ')[0].indexOf('0') >= 0; },
    barre: function (shape) { return /([1-4]).*\1/.test(shape.split(' ')[1]); },
    power: function (shape, type) { return type === '5'; },
    jazz: function (shape, type) { return /^(maj7|maj9|m?6|m?9|6\/9|dim7|m7b5)$/.test(type); }
  };

  function tagged(name, tag) {
    var type = name.replace(/^[A-G][#b]?/, '').replace(/\/[A-G][#b]?$/, '');
    return !tag || TAGS[tag](SHAPES.chords[name][0], type);
  }

  // the diagrams in the order of chord_shapes.json; titles: chord -> the spelling to show
  function diagrams(names, titles) {
    var list = document.createElement('ul');
    names.forEach(function (name) {
      SHAPES.chords[name].forEach(function (shape, i) { list.append(item(titles[name], shape, i > 0)); });
    });
    return list;
  }

  document.addEventListener('DOMContentLoaded', function () {
    var form = document.querySelector('.chord-search');
    var sheet = document.querySelector('.chord-sheet');
    if (!form || !sheet) return;
    var input = form.elements.q;
    var empty = document.querySelector('.empty');

    function render() {
      var query = fold(input.value);
      var titles = {};
      var names = Object.keys(SHAPES.chords).filter(function (n) {
        titles[n] = spellings(n).filter(function (name) { return !query || matches(name, query); })[0];
        return titles[n] && tagged(n, form.elements.tag.value);
      });
      var show = form.elements.show.value;
      var main = names.filter(function (n) { return show === 'all' || level(n) === show; });
      // the chords of other levels go below a label, for a search or when the level has none
      var below = query || !main.length ? names.filter(function (n) { return main.indexOf(n) < 0; }) : [];
      sheet.textContent = '';
      if (main.length) sheet.append(diagrams(main, titles));
      if (below.length) {
        var label = document.createElement('p');
        label.className = 'more';
        sheet.append(i18n.bind(label, 'text', 'diagrams.others'), diagrams(below, titles));
      }
      empty.hidden = names.length > 0;
    }

    form.addEventListener('input', render);
    form.addEventListener('submit', function (event) {
      event.preventDefault();
      input.blur();
    });
    input.addEventListener('keydown', function (event) {
      if (event.key === 'Escape' && input.value) {
        input.value = '';
        render();
      }
    });
    document.addEventListener('notationchange', render);
    render();
    form.hidden = false;
  });
})();
