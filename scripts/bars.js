// The beat of a song (How to play): each section as bars, every chord as wide as it lasts.
// Reads the tab, so the chords follow transpose.js. Sections with the same chords share one table.
(function () {
  'use strict';
  var box = document.querySelector('.song-bars');
  if (!box) return;
  var HALF_BEATS = { '.': 4, ';': 6, "'": 2, '"': 1 };
  var BEATS = parseInt(box.dataset.beats, 10);
  var BAR = BEATS * 2; // in half beats, like all lengths here
  var ROW = BEATS > 4 ? 2 : 4; // bars in a row

  // the lines of a section: { chords: [{ name, rest, size }], times }
  function readLines(section) {
    var lines = [{ chords: [], times: 1 }];
    var last = null;
    var walker = document.createTreeWalker(section, NodeFilter.SHOW_TEXT);
    while (walker.nextNode()) {
      var text = walker.currentNode.textContent;
      var kind = walker.currentNode.parentNode.classList;
      if (walker.currentNode.parentNode.nodeName === 'B') continue;
      if (kind.contains('chord') || kind.contains('rest')) {
        last = { name: text, rest: kind.contains('rest'), size: BAR };
        lines[lines.length - 1].chords.push(last);
      } else if (kind.contains('dur')) {
        if (last) last.size = Array.from(text).reduce(function (sum, c) { return sum + HALF_BEATS[c]; }, 0);
      } else if (kind.contains('skipped-chord')) {
        last = null;
      } else {
        text.split('\n').forEach(function (part, i) {
          if (i) lines.push({ chords: [], times: 1 });
          var times = /\[(\d+)x\]/.exec(part);
          if (times) lines[lines.length - 1].times = +times[1];
        });
      }
    }
    // a lone "-" is a line without chords, not a bar of rest
    return lines.filter(function (line, i) {
      return line.chords.some(function (c) { return !c.rest; }) || (i === 0 && line.times > 1);
    });
  }

  function length(chords) {
    return chords.reduce(function (sum, c) { return sum + c.size; }, 0);
  }

  // chords cut into bars; the rest of a chord that goes over the bar line is tied
  function cut(chords) {
    var bars = [];
    var room = 0;
    chords.forEach(function (c) {
      for (var left = c.size, tied = false; left; tied = true) {
        if (!room) {
          bars.push([]);
          room = BAR;
        }
        var size = Math.min(left, room);
        bars[bars.length - 1].push({ name: c.name, rest: c.rest, size: size, tied: tied });
        left -= size;
        room -= size;
      }
    });
    return bars;
  }

  function chunk(bars) {
    var rows = [];
    for (var i = 0; i < bars.length; i += ROW) rows.push(bars.slice(i, i + ROW));
    return rows;
  }

  // rows of bars; short lines share a row, and a bar can go on in the next line
  function toRows(lines) {
    var rows = [];
    var open = [];
    for (var i = 0; i < lines.length; i++) {
      var chords = lines[i].chords;
      var next = lines[i + 1];
      if (length(chords) % BAR && next && length(next.chords) % BAR && (length(chords) + length(next.chords)) % BAR === 0) {
        chords = chords.concat(next.chords);
        i++;
      }
      var bars = cut(chords);
      if (open.length + bars.length > ROW) {
        rows = rows.concat(chunk(open));
        open = [];
      }
      open = open.concat(bars);
    }
    return rows.concat(chunk(open));
  }

  // repeated rows as blocks: { rows, times }
  function fold(rows) {
    var keys = rows.map(function (row) { return JSON.stringify(row); });
    var blocks = [];
    for (var i = 0; i < rows.length;) {
      var best = { size: 1, times: 1 };
      for (var size = 1; i + 2 * size <= rows.length; size++) {
        var same = 0;
        while (i + size + same < rows.length && keys[i + same] === keys[i + size + same]) same++;
        var times = 1 + Math.floor(same / size);
        if ((times - 1) * size > (best.times - 1) * best.size) best = { size: size, times: times };
      }
      blocks.push({ rows: rows.slice(i, i + best.size), times: best.times });
      i += best.size * best.times;
    }
    return blocks;
  }

  function toBlocks(lines) {
    var all = 1;
    if (!lines[0].chords.length) all = lines.shift().times;
    var blocks = [];
    var plain = [];
    function flush() {
      blocks = blocks.concat(fold(toRows(plain)));
      plain = [];
    }
    lines.forEach(function (line) {
      if (line.times === 1) {
        plain.push(line);
        return;
      }
      flush();
      blocks.push({ rows: toRows([line]), times: line.times });
    });
    flush();
    blocks = blocks.reduce(function (joined, block) {
      var before = joined[joined.length - 1];
      if (before && JSON.stringify(before.rows) === JSON.stringify(block.rows)) before.times += block.times;
      else joined.push(block);
      return joined;
    }, []);
    if (all > 1) {
      if (blocks.length === 1) blocks[0].times *= all;
      else blocks.all = all;
    }
    return blocks;
  }

  // "Verse 1", "Verse 2" -> "Verse 1, 2"
  function title(names) {
    var word = '';
    return names.filter(function (n, i) { return names.indexOf(n) === i; }).map(function (n) {
      var m = /^(.*\D) (\d+)$/.exec(n);
      var short = m && m[1] === word ? m[2] : n;
      word = m ? m[1] : '';
      return short;
    }).join(', ');
  }

  function el(tag, cls, text) {
    var node = document.createElement(tag);
    if (cls) node.className = cls;
    if (text) node.textContent = text;
    return node;
  }

  function drawBar(bar) {
    var size = length(bar);
    var node = el('span', 'song-bar');
    node.style.setProperty('--size', size);
    bar.forEach(function (c) {
      var chord = el('span', 'bar-chord' + (c.rest ? ' silent' : '') + (c.tied ? ' tied' : ''), c.rest ? '–' : c.tied ? '(' + c.name + ')' : c.name);
      chord.style.gridColumn = 'span ' + c.size;
      node.append(chord);
    });
    for (var beat = 1; beat <= Math.ceil(size / 2); beat++) {
      var count = el('span', 'bar-beat', String(beat));
      count.setAttribute('aria-hidden', 'true');
      node.append(count);
    }
    return node;
  }

  function draw() {
    var parts = [];
    document.querySelectorAll('pre .tab-section').forEach(function (section) {
      var label = section.querySelector('b');
      var name = label ? label.textContent.replace(/^\[|\]$/g, '') : '';
      if (/^repeat /.test(name)) return;
      var lines = readLines(section);
      if (!lines.some(function (line) { return line.chords.length; })) return;
      var blocks = toBlocks(lines);
      var key = JSON.stringify([blocks, blocks.all]);
      var known = parts.filter(function (p) { return p.key === key; })[0];
      if (known) known.names.push(name);
      else parts.push({ key: key, names: [name], blocks: blocks });
    });
    box.replaceChildren.apply(box, parts.map(function (part) {
      var node = el('section');
      var heading = el('b', 'bars-title', title(part.names));
      if (part.blocks.all) heading.append(el('span', 'bars-times', ' ' + part.blocks.all + '×'));
      node.append(heading);
      part.blocks.forEach(function (block) {
        var group = el('div', 'bars-block' + (block.times > 1 ? ' again' : ''));
        var rows = el('div', 'bars-rows');
        block.rows.forEach(function (row) {
          var line = el('div', 'bars-row');
          line.append.apply(line, row.map(drawBar));
          rows.append(line);
        });
        group.append(rows);
        if (block.times > 1) group.append(el('span', 'bars-times', block.times + '×'));
        node.append(group);
      });
      return node;
    }));
  }

  box.style.setProperty('--bar', BAR);
  box.style.setProperty('--row', ROW);
  document.addEventListener('songchords', draw);
  draw();
})();
