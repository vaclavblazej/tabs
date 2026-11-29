// Search box on list pages: filter the song list by title and artist as you type.
(function () {
  'use strict';
  var form = document.querySelector('form.search');
  var list = document.querySelector('ul.songs');
  if (!form || !list) return;
  var input = form.querySelector('input');
  var count = document.querySelector('.count');
  var empty = document.querySelector('.empty');

  // case- and diacritics-insensitive: "Tři kříže" -> "tri krize"
  function fold(text) {
    return text.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();
  }

  var items = Array.prototype.map.call(list.children, function (li) {
    return { li: li, text: fold(li.textContent) };
  });

  function update() {
    var words = fold(input.value).split(/\s+/).filter(Boolean);
    var shown = items.filter(function (item) {
      var match = words.every(function (word) { return item.text.indexOf(word) >= 0; });
      item.li.hidden = !match;
      return match;
    });
    count.textContent = shown.length + (shown.length === 1 ? ' song' : ' songs');
    empty.hidden = shown.length > 0;
    return shown;
  }

  input.addEventListener('input', update);
  form.addEventListener('submit', function (event) {
    event.preventDefault();
    var shown = update();
    if (shown.length === 1) location.href = shown[0].li.querySelector('a').href;
    else input.blur();
  });
  document.addEventListener('keydown', function (event) {
    var target = event.target;
    var typing = target.isContentEditable || /^(INPUT|TEXTAREA|SELECT)$/.test(target.tagName);
    if (event.key === '/' && !typing && !event.ctrlKey && !event.metaKey && !event.altKey) {
      event.preventDefault();
      input.focus();
    } else if (event.key === 'Escape' && target === input && input.value) {
      input.value = '';
      update();
    }
  });

  form.hidden = false;
  update();
})();
