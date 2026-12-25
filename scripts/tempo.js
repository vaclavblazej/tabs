// Tempo page: tap a key or the pad to measure the tempo, and a metronome to play it.
(function () {
  'use strict';
  var RESET = 2500; // ms without a tap that starts a new measurement
  var MIN = 20;
  var MAX = 400;
  var page = document.querySelector('.tempo-page');
  if (!page) return;
  var pad = page.querySelector('.tap-pad');
  var shown = page.querySelector('.tap-bpm');
  var count = page.querySelector('.tap-count');
  var bpmInput = page.querySelector('input[name="bpm"]');
  var start = page.querySelector('.metronome-start');
  var dots = page.querySelector('.beat-dots');
  var taps = [];
  var tapped = 0;

  function showTaps() {
    shown.textContent = tapped ? String(Math.round(tapped)) : '0';
    i18n.bind(count, 'text', 'tempo.taps', { n: taps.length });
  }

  function tap(time) {
    if (taps.length && time - taps[taps.length - 1] > RESET) taps = [];
    taps.push(time);
    if (taps.length > 1) tapped = (taps.length - 1) * 60000 / (time - taps[0]);
    showTaps();
    pad.classList.remove('hit');
    void pad.offsetWidth; // restart the flash
    pad.classList.add('hit');
  }

  function reset() {
    taps = [];
    tapped = 0;
    showTaps();
  }

  pad.addEventListener('pointerdown', function (event) {
    if (event.button === 0) tap(event.timeStamp);
  });
  document.addEventListener('keydown', function (event) {
    var target = event.target;
    if (event.repeat || event.metaKey || event.ctrlKey || event.altKey) return;
    if (/^(Tab|Escape|Shift|Control|Alt|Meta|AltGraph|CapsLock)$/.test(event.key)) return;
    if (document.querySelector('dialog[open]') || target.closest('.bar, input, select, textarea')) return;
    // space and enter press a focused button, except the pad
    if (target !== pad && target.closest('button, a, summary') && /^( |Enter)$/.test(event.key)) return;
    event.preventDefault();
    tap(event.timeStamp);
  });
  page.querySelector('.tap-reset').addEventListener('click', reset);

  var metronome = new window.Metronome(function (tick) {
    Array.prototype.forEach.call(dots.children, function (dot, i) {
      dot.classList.toggle('on', !!tick && tick.beat === i);
    });
  });

  function drawDots() {
    dots.textContent = '';
    for (var i = 0; i < metronome.beats; i++) {
      var dot = document.createElement('span');
      if (i === 0 || metronome.groups.indexOf(i) >= 0) dot.className = 'accent';
      dots.append(dot);
    }
  }

  function setBpm(value) {
    var bpm = Math.max(MIN, Math.min(MAX, Math.round(Number(value) || metronome.bpm)));
    metronome.bpm = bpm;
    bpmInput.value = String(bpm);
  }

  function pick(group, value) {
    Array.prototype.forEach.call(group.querySelectorAll('button'), function (b) {
      b.setAttribute('aria-pressed', String(b.value === value));
    });
  }

  var timeGroup = page.querySelector('.time-choice');
  var subGroup = page.querySelector('.sub-choice');

  function setTime(time) {
    if (!timeGroup.querySelector('button[value="' + time + '"]')) time = '4/4';
    metronome.setTime(time);
    pick(timeGroup, time);
    drawDots();
  }

  timeGroup.addEventListener('click', function (event) {
    var b = event.target.closest('button');
    if (b) setTime(b.value);
  });
  subGroup.addEventListener('click', function (event) {
    var b = event.target.closest('button');
    if (!b) return;
    metronome.sub = Number(b.value);
    pick(subGroup, b.value);
  });
  Array.prototype.forEach.call(page.querySelectorAll('.bpm-step'), function (b) {
    b.addEventListener('click', function () { setBpm(metronome.bpm + Number(b.value)); });
  });
  bpmInput.addEventListener('change', function () { setBpm(bpmInput.value); });
  page.querySelector('.tap-send').addEventListener('click', function () {
    if (tapped) setBpm(tapped);
  });

  function showStart() {
    start.setAttribute('aria-pressed', String(metronome.playing));
    i18n.bind(start, 'text', metronome.playing ? 'tempo.stop' : 'tempo.start');
  }
  start.addEventListener('click', function () {
    metronome.toggle();
    showStart();
  });

  // a link can set the metronome: tempo.html?bpm=120&time=3/4
  var params = new URLSearchParams(location.search);
  setBpm(params.get('bpm') || 120);
  setTime(params.get('time') || '4/4');
  pick(subGroup, '1');
  showTaps();
  showStart();
  page.hidden = false;
})();
