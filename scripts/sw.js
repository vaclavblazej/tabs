// Service worker: pages come from the network when it is reachable (so a push
// shows up at once) and from the cache when it is not. offline.js fills the
// cache with every page for "Download all".
'use strict';
var CACHE = 'tabs';
var SAVE_HEADER = 'X-Tabs-Save';
var TIMEOUT = { navigate: 4000, other: 1000 };

self.addEventListener('install', function () { self.skipWaiting(); });
self.addEventListener('activate', function (event) { event.waitUntil(self.clients.claim()); });

function key(url) {
  return url.split(/[?#]/)[0];
}

// links from outside may leave ( ) ' ! * unescaped where the build escapes
// them, or drop the slash after a folder; try those spellings too
function variants(url) {
  var u = new URL(key(url));
  var path = u.pathname.split('/').map(function (part) {
    try {
      return encodeURIComponent(decodeURIComponent(part)).replace(/[!'()*]/g, function (c) {
        return '%' + c.charCodeAt(0).toString(16).toUpperCase();
      });
    } catch (e) {
      return part;
    }
  }).join('/');
  var found = [u.origin + path];
  if (!/\/$|\.[^/]*$/.test(path)) found.push(u.origin + path + '/');
  return found;
}

function fromCache(cache, request) {
  var urls = [key(request.url)].concat(variants(request.url));
  function next(i) {
    if (i >= urls.length) return Promise.resolve(undefined);
    return cache.match(urls[i]).then(function (hit) {
      if (!hit) return next(i + 1);
      // a folder page served without its slash would resolve its relative links one level up
      if (/\/$/.test(urls[i]) && !/\/$/.test(key(request.url))) return Response.redirect(urls[i], 301);
      return hit;
    });
  }
  return next(0);
}

function fallback(cache, request) {
  return fromCache(cache, request).then(function (hit) {
    if (hit) return hit;
    if (request.mode !== 'navigate') return Response.error();
    return cache.match(new URL('404.html', self.registration.scope).href).then(function (page) {
      return page || Response.error();
    });
  });
}

self.addEventListener('fetch', function (event) {
  var request = event.request;
  // offline.js saves straight from the network, so a failure shows as a failure
  if (request.method !== 'GET' || request.headers.has(SAVE_HEADER)
      || new URL(request.url).origin !== self.location.origin) return;
  event.respondWith(caches.open(CACHE).then(function (cache) {
    var network = fetch(request).then(function (response) {
      // only refresh what is already saved, so browsing alone does not fill the cache
      if (response.ok && response.type === 'basic' && !response.redirected) {
        var copy = response.clone();
        cache.match(key(request.url)).then(function (old) {
          if (old) return cache.put(key(request.url), copy);
        });
      }
      return response;
    });
    var answer = network.catch(function () { return fallback(cache, request); });
    // on a bad connection use the saved copy instead of waiting
    var wait = request.mode === 'navigate' ? TIMEOUT.navigate : TIMEOUT.other;
    var slow = new Promise(function (resolve) { setTimeout(resolve, wait); }).then(function () {
      return fromCache(cache, request).then(function (hit) { return hit || answer; });
    });
    return Promise.race([answer, slow]);
  }));
});
