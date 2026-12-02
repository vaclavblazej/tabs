// "Download all" button in the settings menu (theme.js): saves every page of the site for
// offline use. offline.json (written by build_site.py) lists the pages and
// names the build, so the button can tell when the saved copy is out of date.
(function () {
  'use strict';
  if (!('serviceWorker' in navigator) || !('caches' in window)) return;
  var CACHE = 'tabs';
  var root = new URL(document.currentScript.src, location.href);
  var listUrl = new URL('offline.json', root).href;

  navigator.serviceWorker.register(new URL('sw.js', root).href).catch(function () { /* e.g. file:// */ });

  // the saved build's version is kept in the cache itself, so clearing the
  // site data also resets the button
  var versionKey = new URL('offline-version', root).href;

  function saved() {
    return caches.open(CACHE).then(function (cache) {
      return cache.match(versionKey);
    }).then(function (r) {
      return r ? r.text() : null;
    }, function () {
      return null;
    });
  }

  document.addEventListener('DOMContentLoaded', function () {
    if (!window.settingItem) return;
    var button = document.createElement('button');
    button.type = 'button';
    button.className = 'offline';
    var icon = document.createElement('span');
    icon.className = 'offline-icon';
    icon.setAttribute('aria-hidden', 'true');
    var label = document.createElement('span');
    label.className = 'offline-label';
    button.append(icon, label);
    var status = document.createElement('span');
    status.className = 'visually-hidden';
    status.setAttribute('role', 'status');
    window.settingItem('Offline', button);
    var menu = button.closest('.settings');

    var busy = false;

    var ICONS = { idle: '↓', busy: '…', saved: '✓', stale: '↻', failed: '!' };

    function show(state, text, title, short) {
      button.dataset.state = state;
      // a dot on the settings button while the menu is closed
      if (menu) menu.dataset.offline = state;
      icon.textContent = short || ICONS[state];
      button.setAttribute('aria-disabled', String(state === 'busy'));
      label.textContent = text;
      button.title = title;
      button.setAttribute('aria-label', text);
    }

    function idle(have, latest) {
      if (!have) show('idle', 'Download all', 'Save every song in this browser for use without internet');
      else if (latest && latest !== have) show('stale', 'Update offline', 'The songs changed since they were saved; save them again');
      else show('saved', 'Saved offline', 'Every song is saved for use without internet; click to save again');
    }

    function fetchList() {
      return fetch(listUrl, { cache: 'no-store' }).then(function (r) {
        if (!r.ok) throw new Error(r.status);
        return r.json();
      });
    }

    function download() {
      busy = true;
      show('busy', 'Saving…', 'Saving every song');
      var list;
      if (navigator.storage && navigator.storage.persist) navigator.storage.persist().catch(function () {});
      return fetchList().then(function (data) {
        list = data;
        return caches.open(CACHE);
      }).then(function (cache) {
        var urls = list.pages.map(function (p) { return new URL(p, root).href; });
        var done = 0;
        var next = 0;
        var error = null;
        function worker() {
          if (error || next >= urls.length) return Promise.resolve();
          var url = urls[next++];
          // the header makes sw.js let the request through, so it never answers from the cache
          return fetch(url, { cache: 'no-cache', headers: { 'X-Tabs-Save': '1' } }).then(function (r) {
            if (!r.ok || r.redirected || r.type !== 'basic') throw new Error(url + ': ' + r.status);
            if (error) return;
            return cache.put(url, r);
          }).then(function () {
            done++;
            show('busy', 'Saving ' + done + '/' + urls.length, 'Saving every song',
              Math.floor(100 * done / urls.length) + '%');
            return worker();
          }, function (e) {
            error = error || e;
          });
        }
        var workers = [];
        for (var i = 0; i < 6; i++) workers.push(worker());
        return Promise.all(workers).then(function () {
          if (error) throw error;
          // drop pages that are no longer on the site
          var keep = {};
          urls.forEach(function (u) { keep[u] = true; });
          return cache.keys().then(function (requests) {
            return Promise.all(requests.filter(function (req) {
              return req.url !== versionKey && !keep[req.url.split('?')[0]];
            }).map(function (req) { return cache.delete(req); }));
          });
        });
      }).then(function () {
        return caches.open(CACHE).then(function (cache) {
          return cache.put(versionKey, new Response(list.version));
        });
      }).then(function () {
        status.textContent = 'All ' + list.pages.length + ' pages are saved for offline use.';
        idle(list.version, list.version);
      }, function () {
        status.textContent = 'Saving failed; check the connection and try again.';
        show('failed', 'Save failed', 'Saving failed; check the connection and click to try again');
      }).then(function () {
        busy = false;
      });
    }

    button.addEventListener('click', function () {
      if (!busy) download();
    });
    document.body.append(status);
    show('idle', 'Download all', 'Save every song for use without internet');
    saved().then(function (have) {
      if (busy) return;
      idle(have, null);
      if (have && navigator.onLine) {
        fetchList().then(function (data) { if (!busy) idle(have, data.version); }, function () {});
      }
    });
  });
})();
