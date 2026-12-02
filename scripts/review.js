// Review page: sort the song table by any column and filter it by text, state and issue.
(function () {
  'use strict';
  var table = document.querySelector('table.review');
  var form = document.querySelector('form.review-filter');
  if (!table || !form) return;
  var tbody = table.tBodies[0];
  var rows = Array.prototype.slice.call(tbody.rows);
  var count = document.querySelector('.count');

  function fold(text) {
    return text.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();
  }

  var searchText = new Map(rows.map(function (row) { return [row, fold(row.cells[0].textContent)]; }));

  function value(row, col) {
    var cell = row.cells[col];
    return cell.hasAttribute('data-sort') ? cell.getAttribute('data-sort') : cell.textContent.trim();
  }

  function filter() {
    var words = fold(form.q.value).split(/\s+/).filter(Boolean);
    var state = form.state.value;
    var issue = form.issue.value;
    var shown = 0;
    rows.forEach(function (row) {
      var match = words.every(function (w) { return searchText.get(row).indexOf(w) >= 0; })
        && (!state || row.getAttribute('data-state') === state)
        && (!issue || row.getAttribute('data-' + issue) !== '0');
      row.hidden = !match;
      if (match) shown++;
    });
    count.textContent = shown + (shown === 1 ? ' song' : ' songs');
  }

  var buttons = table.querySelectorAll('thead button');
  Array.prototype.forEach.call(buttons, function (button, col) {
    button.addEventListener('click', function () {
      var th = button.parentNode;
      var descending = th.getAttribute('aria-sort') === 'ascending';
      Array.prototype.forEach.call(buttons, function (b) { b.parentNode.removeAttribute('aria-sort'); });
      th.setAttribute('aria-sort', descending ? 'descending' : 'ascending');
      var numeric = th.hasAttribute('data-numeric');
      rows.sort(function (a, b) {
        var x = value(a, col), y = value(b, col);
        var order = numeric ? x - y : x.localeCompare(y);
        return descending ? -order : order;
      });
      rows.forEach(function (row) { tbody.appendChild(row); });
    });
  });

  form.addEventListener('input', filter);
  form.addEventListener('submit', function (e) { e.preventDefault(); });
  form.hidden = false;
  filter();
})();
