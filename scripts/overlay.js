// The open song: the other pages (Chords, Tempo, Docs) open over it in a frame, so the song keeps
// its place. The song name, the shade, Escape and the Back button close the frame, the note leaves the song for the list.
(function () {
  'use strict';
  var bar = document.querySelector('.bar');
  var home = bar.querySelector('.site-title');
  var song = bar.querySelector('h1 .name');
  var links = Array.from(bar.querySelectorAll('.pages a'));
  var root = new URL('.', home.href);
  var overlay = null;
  var frame = null;

  // back to the list as it was left (search.js)
  try { home.search = sessionStorage.getItem('list') || ''; } catch (e) { /* storage unavailable */ }

  function plain(event) {
    return !event.defaultPrevented && event.button === 0 && !(event.metaKey || event.ctrlKey || event.shiftKey || event.altKey);
  }

  // pages shown over the song; anything else replaces it
  function fits(url) {
    return url.origin === root.origin && /(\/|\.html)$/.test(url.pathname) &&
      (url.pathname.indexOf(root.pathname + 'docs/') === 0 ||
       links.some(function (a) { return new URL(a.href).pathname === url.pathname; }));
  }

  function onKey(event) {
    if (event.key !== 'Escape' || !overlay) return;
    var target = event.target;
    // Escape first closes a menu or a dialog, or clears a search
    if (target.ownerDocument.querySelector('dialog[open], .menu-list:not([hidden])')) return;
    if (target.tagName === 'INPUT' && target.type === 'search' && target.value) return;
    close();
  }

  function onLink(event) {
    var link = event.target.closest('a[href]');
    if (!link || !plain(event) || link.target || !/^https?:$/.test(link.protocol)) return;
    event.preventDefault();
    var url = new URL(link.href);
    // no new history entry, so Back always closes the overlay
    if (fits(url)) frame.contentWindow.location.replace(url.href);
    else location.href = url.href;
  }

  function onLoad() {
    var page = frame.contentDocument;
    if (!page) return;
    page.addEventListener('keydown', onKey, true);
    page.addEventListener('click', onLink);
    frame.contentWindow.focus();
  }

  function show(href) {
    hide();
    overlay = document.createElement('div');
    overlay.className = 'overlay';
    var shade = document.createElement('div');
    shade.className = 'overlay-shade';
    shade.addEventListener('click', close);
    frame = document.createElement('iframe');
    frame.name = 'overlay'; // theme.js hides the bar of a page in this frame
    frame.src = href;
    frame.addEventListener('load', onLoad);
    links.forEach(function (a) {
      if (a.href !== href) return;
      a.setAttribute('aria-current', 'page');
      i18n.bind(frame, 'title', a.getAttribute('data-i18n'));
    });
    shade.append(frame);
    overlay.append(shade);
    bar.after(overlay);
    window.coverPage();
    frame.focus();
  }

  function hide() {
    if (!overlay) return;
    overlay.remove();
    overlay = frame = null;
    window.coverPage();
    links.forEach(function (a) { a.removeAttribute('aria-current'); });
    if (!window.openOver()) song.focus({ preventScroll: true });
  }

  // the address of the page open over the song (theme.js opens the settings itself)
  function opened() {
    var over = window.openOver();
    return over === 'settings' ? null : over;
  }

  function close() {
    if (window.openOver()) history.back(); // popstate hides it
    else hide();
  }

  function sync() {
    if (opened()) show(opened());
    else hide();
  }

  // theme.js moves it between the bar and the settings
  bar.querySelector('.pages').addEventListener('click', function (event) {
    var link = event.target.closest('a');
    if (!link || !plain(event)) return;
    event.preventDefault();
    window.setOver(link.href);
  });
  song.addEventListener('click', function (event) {
    if (!plain(event)) return;
    event.preventDefault();
    if (window.openOver()) close();
    else scrollTo(0, 0);
  });
  document.addEventListener('keydown', onKey, true);
  window.addEventListener('popstate', sync);
  document.addEventListener('overlaychange', sync);
  if (opened()) sync();
})();
