// "Download all" and "Delete" buttons in the settings menu (theme.js): save every page of the site for
// offline use, or drop them. offline.json (written by build_site.py) lists the pages and
// names the build, so the button can tell when the saved copy is out of date. The line beside
// them tells how much space the copy takes, and the progress while saving.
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
    var bar = document.createElement('progress');
    bar.className = 'offline-bar';
    bar.hidden = true;
    i18n.bind(bar, 'aria-label', 'offline.savingTitle');
    var info = document.createElement('p');
    info.className = 'offline-info';
    var remove = document.createElement('button');
    remove.type = 'button';
    remove.hidden = true;
    remove.innerHTML = window.settingIcon('trash');
    remove.append(i18n.bind(document.createElement('span'), 'text', 'offline.delete'));
    i18n.bind(remove, 'title', 'offline.deleteTitle');
    var row = document.createElement('div');
    row.className = 'menu-row offline-row';
    row.append(button, remove, bar, info);
    window.settingItem('offline.heading', row);
    var menu = button.closest('.settings');

    var busy = false;
    var version = null; // of the saved copy
    var latest = null; // offline.json
    var used = null; // {files, bytes} in the cache
    var progress = null; // {done, total, bytes} while saving

    function megabytes(bytes) {
      return new Intl.NumberFormat(i18n.lang, { minimumFractionDigits: 1, maximumFractionDigits: 1 }).format(bytes / 1e6);
    }

    function showInfo() {
      bar.hidden = !progress;
      remove.hidden = !!progress || !used || !used.files;
      if (progress) {
        bar.max = latest.size;
        bar.value = progress.bytes;
        info.textContent = i18n.t('offline.progress', {
          done: progress.done, total: progress.total, size: megabytes(progress.bytes), all: megabytes(latest.size)
        });
        return;
      }
      var key = !used ? null
        : version ? (latest && latest.version !== version ? 'offline.statusStale' : 'offline.statusSaved')
        : !latest ? null : used.files ? 'offline.statusPart' : 'offline.statusNone';
      info.textContent = key ? i18n.t(key, {
        size: megabytes(used.bytes), files: used.files, all: latest ? megabytes(latest.size) : ''
      }) : '';
    }

    function measure() {
      return caches.open(CACHE).then(function (cache) {
        return cache.keys().then(function (requests) {
          return Promise.all(requests.filter(function (req) { return req.url !== versionKey; }).map(function (req) {
            return cache.match(req).then(function (r) { return r ? r.blob() : new Blob(); });
          }));
        });
      }).then(function (blobs) {
        used = { files: blobs.length, bytes: blobs.reduce(function (sum, b) { return sum + b.size; }, 0) };
        showInfo();
      }, function () { /* storage unavailable */ });
    }

    // reading the whole cache and the list waits until the settings are open
    function opened() {
      if (busy || window.openOver() !== 'settings') return;
      measure();
      if (!latest && navigator.onLine) fetchList().then(showInfo, function () {});
    }

    var ICONS = { idle: '↓', busy: '…', saved: '✓', stale: '↻', failed: '!' };

    // text and title are string keys, args fill them
    function show(state, text, title, args, short) {
      button.dataset.state = state;
      // a dot on the settings button while the menu is closed
      if (menu) menu.dataset.offline = state;
      icon.textContent = short || ICONS[state];
      button.setAttribute('aria-disabled', String(state === 'busy'));
      i18n.bind(label, 'text', text, args);
      i18n.bind(button, 'title', title);
      i18n.bind(button, 'aria-label', text, args);
    }

    function idle() {
      if (!version) show('idle', 'offline.download', 'offline.downloadTitle');
      else if (latest && latest.version !== version) show('stale', 'offline.update', 'offline.updateTitle');
      else show('saved', 'offline.saved', 'offline.savedTitle');
    }

    function fetchList() {
      return fetch(listUrl, { cache: 'no-store' }).then(function (r) {
        if (!r.ok) throw new Error(r.status);
        return r.json();
      }).then(function (data) {
        latest = data;
        return data;
      });
    }

    function download() {
      busy = true;
      show('busy', 'offline.saving', 'offline.savingTitle');
      var list;
      if (navigator.storage && navigator.storage.persist) navigator.storage.persist().catch(function () {});
      return fetchList().then(function (data) {
        list = data;
        return caches.open(CACHE);
      }).then(function (cache) {
        var urls = list.pages.map(function (p) { return new URL(p, root).href; });
        progress = { done: 0, total: urls.length, bytes: 0 };
        showInfo();
        var next = 0;
        var error = null;
        function worker() {
          if (error || next >= urls.length) return Promise.resolve();
          var url = urls[next++];
          // the header makes sw.js let the request through, so it never answers from the cache
          return fetch(url, { cache: 'no-cache', headers: { 'X-Tabs-Save': '1' } }).then(function (r) {
            if (!r.ok || r.redirected || r.type !== 'basic') throw new Error(url + ': ' + r.status);
            if (error) return;
            var copy = r.clone();
            return Promise.all([copy.blob(), cache.put(url, r)]).then(function (saved) {
              if (error) return;
              progress.done++;
              progress.bytes += saved[0].size;
              show('busy', 'offline.saving', 'offline.savingTitle', null,
                Math.floor(100 * progress.done / urls.length) + '%');
              showInfo();
            });
          }).then(function () {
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
        status.textContent = i18n.t('offline.done', { n: list.pages.length });
        version = list.version;
        idle();
      }, function () {
        status.textContent = i18n.t('offline.failedStatus');
        show('failed', 'offline.failed', 'offline.failedTitle');
      }).then(function () {
        busy = false;
        progress = null;
        showInfo();
        return measure();
      });
    }

    button.addEventListener('click', function () {
      if (!busy) download();
    });
    remove.addEventListener('click', function () {
      if (busy) return;
      caches.delete(CACHE).then(function () {
        version = null;
        used = { files: 0, bytes: 0 };
        button.focus(); // the delete button goes away
        idle();
        showInfo();
        status.textContent = i18n.t('offline.deleted');
      }, measure);
    });
    document.body.append(status);
    document.addEventListener('langchange', function () { status.textContent = ''; showInfo(); });
    document.addEventListener('overlaychange', opened);
    window.addEventListener('load', opened);
    window.addEventListener('popstate', opened);
    show('idle', 'offline.download', 'offline.downloadTitle');
    saved().then(function (have) {
      if (busy) return;
      version = have;
      idle();
      showInfo();
      if (have && navigator.onLine) {
        fetchList().then(function () {
          if (busy) return;
          idle();
          showInfo();
        }, function () {});
      }
    });
  });
})();
