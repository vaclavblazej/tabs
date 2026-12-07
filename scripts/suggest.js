// Suggest a change: select any text on a page, then open a prefilled GitHub
// issue or email with it; in a tab it quotes the selected lines of the .tab file.
(function () {
  'use strict';
  var REPO = 'https://github.com/vaclavblazej/tabs';
  var SITE = 'https://vaclavblazej.github.io/tabs/';
  var EMAIL = 'vaclavblazej@gmail.com';
  var GITHUB_MAX = 7000; // GitHub rejects new-issue links over about 8 KB
  var MAIL_MAX = 1800; // some mail apps cut longer mailto links

  // Deferred scripts run in order and this one comes before transpose.js,
  // so these are the lines as written in the file, before any transposition.
  var original = new Map();
  document.querySelectorAll('pre.tab .tab-section[data-line]').forEach(function (section) {
    var lines = section.textContent.split('\n');
    if (lines[lines.length - 1] === '') lines.pop();
    original.set(section, lines);
  });
  var source = (document.querySelector('main[data-source]') || { dataset: {} }).dataset.source;

  function element(node) {
    return node.nodeType === 1 ? node : node.parentElement;
  }

  function lineAt(section, node, offset) {
    var r = document.createRange();
    r.setStart(section, 0);
    r.setEnd(node, offset);
    return r.toString().split('\n').length - 1;
  }

  function endsLine(section, node, offset) {
    var r = document.createRange();
    r.setStart(section, 0);
    r.setEnd(node, offset);
    return /(^|\n)$/.test(r.toString());
  }

  // file lines covered by the range, or null when it misses the tab
  function fileLines(range) {
    var hit = Array.from(original.keys()).filter(function (s) { return range.intersectsNode(s); });
    if (!hit.length) return null;
    var first = 0;
    var last = hit.length - 1;
    var from = hit[first].contains(range.startContainer) ? lineAt(hit[first], range.startContainer, range.startOffset) : 0;
    if (from >= original.get(hit[first]).length && first < last) {
      first++;
      from = 0;
    }
    var to;
    if (hit[last].contains(range.endContainer)) {
      to = lineAt(hit[last], range.endContainer, range.endOffset);
      // a selection ending at the start of a line (a triple click) does not include that line
      if (endsLine(hit[last], range.endContainer, range.endOffset) && (last > first || to > from)) to--;
      if (to < 0 && last > first) {
        last--;
        to = original.get(hit[last]).length - 1;
      }
    } else {
      to = original.get(hit[last]).length - 1;
    }
    from = Math.min(from, original.get(hit[first]).length - 1);
    to = Math.max(0, Math.min(to, original.get(hit[last]).length - 1));
    var text = [];
    for (var i = first; i <= last; i++) {
      var lines = original.get(hit[i]);
      text = text.concat(lines.slice(i === first ? from : 0, i === last ? to + 1 : lines.length));
    }
    var start = Number(hit[first].dataset.line) + from;
    return { from: start, to: Math.max(start, Number(hit[last].dataset.line) + to), text: text.join('\n') };
  }

  function capture() {
    var sel = window.getSelection();
    if (!sel || !sel.rangeCount || sel.isCollapsed) return null;
    var text = sel.toString();
    if (!text.trim()) return null;
    var range = sel.getRangeAt(0);
    var where = element(range.commonAncestorContainer);
    if (!where || where.closest('.bar, dialog, .suggest-pop, input, textarea, select')) return null;
    return { text: text.replace(/\s+$/, ''), lines: fileLines(range), range: range };
  }

  function pageUrl() {
    var css = document.querySelector('link[rel="stylesheet"]');
    var root = css ? new URL('.', css.href).href : '';
    var here = location.href.split('#')[0];
    return root && here.indexOf(root) === 0 ? SITE + here.slice(root.length) : here;
  }

  function fileUrl(lines) {
    var path = source.split('/').map(encodeURIComponent).join('/');
    return REPO + '/blob/main/' + path + (lines ? '#L' + lines.from + (lines.to > lines.from ? '-L' + lines.to : '') : '');
  }

  function lineLabel(lines) {
    return lines.to > lines.from ? 'lines ' + lines.from + '–' + lines.to : 'line ' + lines.from;
  }

  // parts: now (current text), suggested, note; markdown for GitHub, plain text for email
  function message(picked, parts, markdown) {
    var fence = function (text) { return markdown ? '````\n' + text + '\n````' : text; };
    var out = ['Page: ' + pageUrl()];
    if (source) {
      var file = source + (picked.lines ? ', ' + lineLabel(picked.lines) : '');
      out.push('File: ' + (markdown ? '[' + file + '](' + fileUrl(picked.lines) + ')' : file));
    }
    if (parts.now) out.push('', picked.lines ? 'Now:' : 'Selected text:', fence(parts.now));
    if (parts.suggested && parts.suggested !== parts.now) {
      out.push('', parts.now ? 'Suggested:' : 'Suggestion:', fence(parts.suggested));
    }
    if (parts.note) out.push('', parts.note);
    return out.join('\n');
  }

  // Shortens the parts in order until the link fits: first the current text,
  // which the file link recovers, the suggestion only as a last resort.
  function fit(make, parts, max) {
    var url = make(parts);
    var cut = [];
    ['now', 'note', 'suggested'].forEach(function (key) {
      while (url.length > max && parts[key]) {
        var chars = Array.from(parts[key].replace(/…$/, ''));
        parts[key] = chars.length < 20 ? '' : chars.slice(0, Math.floor(chars.length * 0.8)).join('') + '…';
        if (cut.indexOf(key) < 0) cut.push(key);
        url = make(parts);
      }
    });
    return { url: url, cut: cut };
  }

  var picked = null;
  var pressing = false;
  var timer = null;
  var touch = false;

  var pop = document.createElement('button');
  pop.type = 'button';
  pop.className = 'suggest-pop';
  pop.textContent = 'Suggest a change';
  pop.hidden = true;
  document.body.append(pop);

  var dialog = document.createElement('dialog');
  dialog.className = 'suggest';
  dialog.setAttribute('aria-labelledby', 'suggest-title');
  dialog.innerHTML =
    '<form method="dialog">' +
    '<h2 id="suggest-title">Suggest a change</h2>' +
    '<p class="suggest-where"></p>' +
    '<label for="suggest-text"></label>' +
    '<textarea id="suggest-text" class="suggest-text" spellcheck="false" wrap="off"></textarea>' +
    '<label for="suggest-note">Comment (optional)</label>' +
    '<textarea id="suggest-note" rows="3"></textarea>' +
    '<p class="suggest-cut" role="status" hidden></p>' +
    '<p class="suggest-help">Both buttons open a prefilled message; nothing is sent until you send it there. ' +
    'A GitHub issue needs a GitHub account.</p>' +
    '<div class="suggest-actions">' +
    '<a class="suggest-github" target="_blank" rel="noopener">Open GitHub issue</a>' +
    '<a class="suggest-email">Send email</a>' +
    '<button type="submit" value="cancel">Cancel</button>' +
    '</div></form>';
  document.body.append(dialog);
  var where = dialog.querySelector('.suggest-where');
  var label = dialog.querySelector('label[for="suggest-text"]');
  var text = dialog.querySelector('#suggest-text');
  var note = dialog.querySelector('#suggest-note');
  var github = dialog.querySelector('.suggest-github');
  var email = dialog.querySelector('.suggest-email');
  var cut = dialog.querySelector('.suggest-cut');

  function links() {
    var now = picked.lines ? picked.lines.text : picked.text;
    var title = 'Suggestion: ' + document.title;
    var issue = fit(function (parts) {
      return REPO + '/issues/new?title=' + encodeURIComponent(title) + '&body=' + encodeURIComponent(message(picked, parts, true));
    }, { now: now, suggested: text.value, note: note.value.trim() }, GITHUB_MAX);
    var mail = fit(function (parts) {
      var body = message(picked, parts, false).replace(/\n/g, '\r\n');
      return 'mailto:' + EMAIL + '?subject=' + encodeURIComponent(title) + '&body=' + encodeURIComponent(body);
    }, { now: now, suggested: text.value, note: note.value.trim() }, MAIL_MAX);
    github.href = issue.url;
    email.href = mail.url;
    var lossy = function (cut) { return cut.indexOf('suggested') >= 0 || cut.indexOf('note') >= 0; };
    var shortened = lossy(issue.cut) ? 'Too long: both messages are shortened; select fewer lines.'
      : lossy(mail.cut) ? 'Too long for an email link: the email is shortened; use the GitHub issue or select fewer lines.'
        : mail.cut.length ? 'The email quotes the current text only in part; it names the file lines instead.' : '';
    cut.textContent = shortened;
    cut.hidden = !shortened;
  }

  function open(selection) {
    picked = selection || { text: '', lines: null };
    hide();
    var now = picked.lines ? picked.lines.text : picked.text;
    if (picked.lines) {
      where.textContent = 'Selected ' + lineLabel(picked.lines) + ' of the tab, as written in the file ' +
        '(original key, English chord names). Keep the spacing: it aligns the chords.';
    } else if (picked.text) {
      where.textContent = 'Selected text on the page “' + document.title + '”.';
    } else {
      where.textContent = 'Describe what should change in “' + document.title + '”; mention the section or line.';
    }
    label.textContent = now ? 'Change it to' : 'What should change?';
    text.value = now;
    text.rows = Math.min(12, Math.max(3, now.split('\n').length + 1));
    note.value = '';
    links();
    dialog.showModal();
    text.focus();
    text.setSelectionRange(0, 0);
    text.scrollTop = 0;
    text.scrollLeft = 0;
  }

  function hide() {
    pop.hidden = true;
  }

  function place(range) {
    var rects = range.getClientRects();
    var r = rects.length ? rects[rects.length - 1] : range.getBoundingClientRect();
    pop.hidden = false;
    var width = pop.offsetWidth;
    var left = Math.min(Math.max(8, r.right - width), document.documentElement.clientWidth - width - 8);
    pop.style.left = left + window.scrollX + 'px';
    // below the selection, clear of the handles touch screens draw there
    pop.style.top = r.bottom + window.scrollY + (touch ? 32 : 8) + 'px';
  }

  function update() {
    if (dialog.open) return;
    var c = capture();
    if (c) {
      picked = c;
      place(c.range);
    } else if (!pressing) {
      hide();
    }
  }

  document.addEventListener('pointerdown', function (e) {
    touch = e.pointerType !== 'mouse';
  }, true);
  document.addEventListener('selectionchange', function () {
    clearTimeout(timer);
    timer = setTimeout(update, 200);
  });
  // a tap on the button may clear the selection before the click arrives
  pop.addEventListener('pointerdown', function () { pressing = true; });
  pop.addEventListener('mousedown', function (e) { e.preventDefault(); });
  pop.addEventListener('click', function () {
    pressing = false;
    open(picked);
  });
  document.addEventListener('pointerup', function (e) {
    if (e.target !== pop) pressing = false;
  });
  document.addEventListener('keydown', function (e) {
    if (e.key === 'Escape') hide();
  });
  document.addEventListener('scroll', function (e) {
    if (e.target !== document) hide();
  }, true);
  // mobile browsers resize while the address bar slides away during a scroll
  window.addEventListener('resize', function () {
    if (!pop.hidden) update();
  });

  text.addEventListener('input', links);
  note.addEventListener('input', links);
  // the email link stays open: without a mail app the click does nothing visible
  github.addEventListener('click', function () {
    setTimeout(function () { dialog.close(); }, 0);
  });
  dialog.addEventListener('close', function () {
    var sel = window.getSelection();
    if (sel) sel.removeAllRanges();
  });

  var footer = document.querySelector('.source-links');
  if (footer) {
    var button = document.createElement('button');
    button.type = 'button';
    button.className = 'suggest-link';
    button.textContent = 'Suggest a change';
    button.addEventListener('click', function () { open(null); });
    footer.append(button);
  }
})();
