// Metronome clicks with the Web Audio clock (window.Metronome), used by the tempo page;
// on a song page with a tempo it adds a button that plays two bars of it in the song's time.
(function () {
  'use strict';
  var AHEAD = 0.12; // seconds scheduled in advance
  var TICK = 25; // ms between scheduling runs
  var PITCH = [800, 1200, 1500, 1900]; // subdivision, beat, group accent, bar accent
  var VOLUME = [0.25, 0.5, 0.6, 0.7];

  // beats of a time signature ('6/8') and the beats that start a group (6/8: 1 and 4)
  function meter(time) {
    var m = /^(\d+)\/(\d+)$/.exec(String(time || ''));
    var beats = m ? Math.max(1, Math.min(16, Number(m[1]))) : 4;
    var unit = m ? Number(m[2]) : 4;
    var groups = [0];
    if (unit === 8 && beats > 3) {
      var size = beats % 3 === 0 ? 3 : 2;
      for (var b = size; b < beats; b += size) {
        if (beats - b >= 2) groups.push(b);
      }
    }
    return { beats: beats, groups: groups };
  }

  function Metronome(onTick) {
    this.bpm = 120;
    this.sub = 1;
    this.bars = Infinity; // bars to play before it stops
    this.setTime('4/4');
    this.onTick = onTick || function () {};
    this.playing = false;
    this.ctx = null;
  }

  Metronome.meter = meter;

  Metronome.prototype.setTime = function (time) {
    var m = meter(time);
    this.beats = m.beats;
    this.groups = m.groups;
  };

  Metronome.prototype.start = function () {
    var Context = window.AudioContext || window.webkitAudioContext;
    if (!Context || this.playing) return;
    this.ctx = this.ctx || new Context();
    this.ctx.resume();
    this.playing = true;
    this.step = 0;
    this.left = this.bars * this.beats * this.sub;
    this.next = this.ctx.currentTime + 0.05;
    this.queue = [];
    var self = this;
    this.timer = setInterval(function () { self.schedule(); }, TICK);
    this.schedule();
    (function frame() {
      if (!self.playing) return;
      var now = self.ctx.currentTime;
      var shown = null;
      while (self.queue.length && self.queue[0].time <= now) shown = self.queue.shift();
      if (shown) self.onTick(shown);
      requestAnimationFrame(frame);
    })();
  };

  Metronome.prototype.stop = function () {
    if (!this.playing) return;
    this.playing = false;
    clearInterval(this.timer);
    this.onTick(null);
  };

  Metronome.prototype.toggle = function () {
    if (this.playing) this.stop();
    else this.start();
    return this.playing;
  };

  Metronome.prototype.schedule = function () {
    if (this.left <= 0) {
      if (this.ctx.currentTime >= this.next) this.stop();
      return;
    }
    var end = this.ctx.currentTime + AHEAD;
    // after the page was in the background, skip the clicks that were missed
    if (this.next < this.ctx.currentTime) this.next = this.ctx.currentTime + 0.02;
    while (this.next < end && this.left > 0) {
      var steps = this.beats * this.sub;
      var step = this.step % steps;
      var beat = Math.floor(step / this.sub);
      var level = step % this.sub ? 0 : beat === 0 ? 3 : this.groups.indexOf(beat) >= 0 ? 2 : 1;
      this.click(this.next, level);
      this.queue.push({ time: this.next, beat: beat, level: level, beats: this.beats });
      this.next += 60 / this.bpm / this.sub;
      this.step = step + 1;
      this.left--;
    }
  };

  Metronome.prototype.click = function (time, level) {
    var osc = this.ctx.createOscillator();
    var gain = this.ctx.createGain();
    osc.frequency.value = PITCH[level];
    gain.gain.setValueAtTime(0.0001, time);
    gain.gain.exponentialRampToValueAtTime(VOLUME[level], time + 0.002);
    gain.gain.exponentialRampToValueAtTime(0.0001, time + 0.05);
    osc.connect(gain).connect(this.ctx.destination);
    osc.start(time);
    osc.stop(time + 0.06);
  };

  window.Metronome = Metronome;

  // song page: the tempo in the header becomes a button that plays two bars of it
  var main = document.querySelector('main[data-tempo]');
  var value = document.querySelector('.play [data-field="tempo"] b');
  if (!main || !value) return;
  var tempo = Number(main.getAttribute('data-tempo'));
  if (!(tempo > 0)) return;
  var button = document.createElement('button');
  button.type = 'button';
  button.className = 'metronome-toggle';
  button.setAttribute('aria-pressed', 'false');
  button.setAttribute('aria-keyshortcuts', 'm');
  i18n.bind(button, 'title', 'metronome.songTitle', { v: tempo });
  i18n.bind(button, 'aria-label', 'metronome.songLabel', { v: tempo });
  button.innerHTML = '<svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true" fill="none" ' +
    'stroke="currentColor" stroke-width="2" stroke-linejoin="round" stroke-linecap="round">' +
    '<path d="M9 3h6l4 18H5z"/><path d="M12 16l5-9"/></svg>';
  button.append.apply(button, value.childNodes);
  var metronome = new Metronome(function (tick) {
    if (!tick) button.setAttribute('aria-pressed', 'false');
    button.classList.toggle('beat', !!tick && tick.level > 0);
    if (tick && tick.level > 0) setTimeout(function () { button.classList.remove('beat'); }, 90);
  });
  metronome.bpm = tempo;
  metronome.bars = 2;
  metronome.setTime(main.getAttribute('data-time'));
  button.addEventListener('click', function () {
    button.setAttribute('aria-pressed', String(metronome.toggle()));
  });
  value.append(button);
})();
