// Keyboard shortcuts: a key presses the button (or focuses the field) whose
// aria-keyshortcuts lists it, so each shortcut is defined only in the markup.
(function () {
  'use strict';
  document.addEventListener('keydown', function (event) {
    var target = event.target;
    if (document.querySelector('dialog[open], .overlay')) return;
    if (target.isContentEditable || /^(TEXTAREA|SELECT)$/.test(target.tagName)) return;
    if (target.tagName === 'INPUT' && !/^(checkbox|radio)$/.test(target.type)) return;
    // AltGr reports Ctrl+Alt on Windows; it types [ ] on Czech and German layouts
    if (event.metaKey || ((event.ctrlKey || event.altKey) && !event.getModifierState('AltGraph'))) return;
    var key = event.key === '+' ? 'Plus' : event.key;
    // the closed settings menu keeps its shortcuts
    var element = Array.prototype.find.call(document.querySelectorAll('[aria-keyshortcuts]'), function (el) {
      return el.getAttribute('aria-keyshortcuts').split(' ').indexOf(key) >= 0 && !el.closest('[hidden]:not(.settings > .menu-list)');
    });
    if (!element) return;
    event.preventDefault();
    if (element.tagName === 'INPUT') element.focus();
    else if (!element.disabled && !(event.repeat && element.hasAttribute('aria-pressed'))) element.click();
  });
})();
