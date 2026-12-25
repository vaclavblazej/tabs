// A hint bubble for chords (with the diagram from chords.js) and rests: shown on hover with a mouse and on tap on touch screens.
(function () {
  'use strict';
  var HALF_BEATS = { '.': 4, ';': 6, "'": 2, '"': 1 };

  function beats(halves) {
    if (halves === 1) return i18n.t('beats.half');
    return i18n.t('beats.count', { n: halves / 2, s: Math.floor(halves / 2) + (halves % 2 ? '½' : '') });
  }
  var tip = null;
  var mouse = false;

  function target(node) {
    var el = node && node.closest && node.closest('pre .chord, pre .rest, pre .dur');
    if (el && el.classList.contains('dur')) {
      el = el.parentNode.classList.contains('gap') ? el.parentNode : el;
      el = el.previousElementSibling;
    }
    return el;
  }

  // read at show time, so a transposed chord shows its current name
  function describe(el) {
    var next = el.nextElementSibling;
    if (next && next.classList.contains('gap')) next = next.firstElementChild;
    var mark = next && next.classList.contains('dur') ? next.textContent : '';
    var rest = el.classList.contains('rest');
    if (!mark) return { shown: el.textContent, text: i18n.t(rest ? 'beats.restWhole' : 'beats.whole') };
    var halves = Array.from(mark).reduce(function (sum, c) { return sum + HALF_BEATS[c]; }, 0);
    var args = { chord: el.textContent, beats: beats(halves) };
    return { shown: el.textContent + mark, text: i18n.t(rest ? 'beats.rest' : 'beats.chord', args) };
  }

  function hide() {
    if (tip) tip.remove();
    tip = null;
  }

  function show(el) {
    hide();
    var d = describe(el);
    tip = document.createElement('span');
    tip.className = 'beat-tip';
    tip.setAttribute('role', 'status');
    var chord = document.createElement('b');
    chord.textContent = d.shown;
    tip.append(chord, d.text);
    var diagram = el.dataset.chord && window.chordHint(el.dataset.chord);
    if (diagram) tip.append(diagram);
    tip.owner = el;
    document.body.append(tip);
    var r = el.getBoundingClientRect();
    var width = tip.offsetWidth;
    var left = Math.min(Math.max(8, r.left + r.width / 2 - width / 2), document.documentElement.clientWidth - width - 8);
    tip.style.left = left + window.scrollX + 'px';
    // below the chord when the top bar or the window's edge is in the way
    var bar = document.querySelector('.bar').getBoundingClientRect().bottom;
    var top = r.top - tip.offsetHeight - 6;
    if (top < Math.max(0, bar)) top = r.bottom + 6;
    tip.style.top = top + window.scrollY + 'px';
  }

  document.addEventListener('pointerdown', function (e) {
    mouse = e.pointerType === 'mouse';
  });
  document.addEventListener('pointerover', function (e) {
    if (e.pointerType !== 'mouse') return;
    var el = target(e.target);
    if (el && (!tip || tip.owner !== el)) show(el);
  });
  document.addEventListener('pointerout', function (e) {
    if (e.pointerType !== 'mouse' || !tip) return;
    if (target(e.relatedTarget) !== tip.owner) hide();
  });
  // touch: a tap shows the bubble, a second tap or a tap elsewhere hides it
  document.addEventListener('click', function (e) {
    if (mouse) return;
    var el = target(e.target);
    var again = tip && tip.owner === el;
    hide();
    if (el && !again) show(el);
  });
  document.addEventListener('keydown', function (e) {
    if (e.key === 'Escape') hide();
  });
  // the bubble moves with the page; a tab scrolled sideways would leave it behind
  document.addEventListener('scroll', function (e) {
    if (e.target !== document) hide();
  }, true);
  window.addEventListener('resize', hide);
  document.addEventListener('langchange', hide);
})();
