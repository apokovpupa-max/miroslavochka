const CACHE_NAME = 'miroslavochka-pwa-2.10.87-offline';
const APP_CACHE_PREFIX = 'miroslavochka-pwa-';
const APP_SCOPE_URL = self.registration.scope;
const INDEX_URL = new URL('index.html', APP_SCOPE_URL).href;

async function cacheShell() {
  const cache = await caches.open(CACHE_NAME);
  const indexRequest = new Request(INDEX_URL, { cache: 'no-store' });
  const indexResponse = await fetch(indexRequest);
  if (!indexResponse.ok) throw new Error('App shell could not be cached: ' + indexResponse.status);
  await cache.put(indexRequest, indexResponse.clone());
  await cache.put(APP_SCOPE_URL, indexResponse.clone());
  // Installed launchers may normalize the start URL by removing the trailing slash.
  const scopeWithoutSlash = APP_SCOPE_URL.replace(/\/$/, '');
  if (scopeWithoutSlash && scopeWithoutSlash !== APP_SCOPE_URL) {
    await cache.put(scopeWithoutSlash, indexResponse.clone());
  }

  // Shell-level assets fetched during install: small, needed for the first offline launch.
  const optionalFiles = ['styles.nightlight.css?v=2.10.84','styles.typography.css?v=2.10.35','styles.tiles.css?v=2.10.87','styles.sound-library.css?v=2.10.29','styles.keys.css?v=2.6.85','styles.css?v=2.10.82','styles.buttons.css?v=2.10.82','images/stories/emerald.jpg?v=u2',
    'images/stories/prostokvashino.jpg?v=u4',
    'images/stories/peppi.jpg?v=u2',
    'images/stories/flower.jpg?v=u4',
    'images/stories/buratino.jpg?v=u4',
    'images/stories/snow.jpg?v=u2',
    'images/stories/gav.jpg?v=u2',
    'images/stories/pooh.jpg?v=u2',
    'images/stories/ole.jpg?v=u2',
    'images/stories/rex.jpg?v=u4',
    'icons/app-icon.jpg?v=2.6.0',
    'icons/app-icon.svg?v=2.6.0',
    'icons/apple-touch-icon.png?v=2.6.0',
    'icons/icon-192.png?v=2.6.0',
    'icons/icon-512.png?v=2.6.0',
    'manifest.webmanifest?v=2.10.82',
    'development-facts.js?v=2.6.14',
    'recover.html'];
  await Promise.allSettled(optionalFiles.map(async path => {
    const url = new URL(path, APP_SCOPE_URL).href;
    const request = new Request(url, { cache: 'no-store' });
    const response = await fetch(request);
    if (response.ok) await cache.put(request, response);
  }));
}

self.addEventListener('install', event => {
  event.waitUntil((async () => {
    // The HTML shell is mandatory. Optional icons/manifest must not block installation.
    await cacheShell();
    await self.skipWaiting();
  })());
});

async function preservePreviousCacheEntries() {
  const current = await caches.open(CACHE_NAME);
  const keys = await caches.keys();
  for (const key of keys) {
    if (!key.startsWith(APP_CACHE_PREFIX) || key === CACHE_NAME) continue;
    const previous = await caches.open(key);
    const requests = await previous.keys();
    for (const request of requests) {
      if (await current.match(request)) continue;
      const response = await previous.match(request);
      if (response) {
        try { await current.put(request, response); } catch (error) {
          // A full cache must never prevent the already-cached app shell from activating.
        }
      }
    }
  }
  await Promise.all(keys
    .filter(key => key.startsWith(APP_CACHE_PREFIX) && key !== CACHE_NAME)
    .map(key => caches.delete(key)));
}

async function responseForRange(response, rangeHeader) {
  if (!rangeHeader || response.status !== 200) return response;
  const bytes = await response.arrayBuffer();
  const length = bytes.byteLength;
  const match = /^bytes=(\d*)-(\d*)$/i.exec(rangeHeader.trim());
  if (!match || (!match[1] && !match[2])) return response;
  let start, end;
  if (!match[1]) {
    const suffix = Math.max(0, Number(match[2]) || 0);
    start = Math.max(0, length - suffix);
    end = length - 1;
  } else {
    start = Number(match[1]);
    end = match[2] ? Math.min(Number(match[2]), length - 1) : length - 1;
  }
  if (start >= length || end < start) {
    return new Response(null, { status: 416, headers: { 'Content-Range': 'bytes */' + length } });
  }
  const headers = new Headers(response.headers);
  headers.delete('Content-Encoding');
  headers.delete('Transfer-Encoding');
  headers.set('Accept-Ranges', 'bytes');
  headers.set('Content-Range', 'bytes ' + start + '-' + end + '/' + length);
  headers.set('Content-Length', String(end - start + 1));
  return new Response(bytes.slice(start, end + 1), { status: 206, statusText: 'Partial Content', headers });
}

async function handleAudioRequest(request) {
  const cache = await caches.open(CACHE_NAME);
  const key = new Request(request.url);
  const cached = await cache.match(key);
  if (cached) return responseForRange(cached.clone(), request.headers.get('range'));

  try {
    // Fetch the complete MP3 once, even when the browser initially asks for a byte range.
    const fullRequest = new Request(request.url, {
      method: 'GET',
      credentials: request.credentials,
      cache: 'no-cache'
    });
    const response = await fetch(fullRequest);
    if (response.ok && response.status === 200) {
      await cache.put(key, response.clone());
      return responseForRange(response, request.headers.get('range'));
    }
    return response;
  } catch (error) {
    const offlineCopy = await cache.match(key);
    if (offlineCopy) return responseForRange(offlineCopy.clone(), request.headers.get('range'));
    throw error;
  }
}

self.addEventListener('activate', event => {
  event.waitUntil((async () => {
    // Preserve downloaded audio and static assets, then let the new worker take control.
    // Do not navigate clients here: the app itself decides when a reload is safe.
    await preservePreviousCacheEntries();
    await self.clients.claim();
    // Bundled lullabies (about 18 MB) are cached in the background so they play offline.
    event.waitUntil(precacheLullabies());
  })());
});

async function precacheLullabies() {
  const cache = await caches.open(CACHE_NAME);
  for (let i = 1; i <= 7; i++) {
    const request = new Request(new URL('audio/lullaby-' + i + '.mp3', APP_SCOPE_URL).href);
    try {
      if (await cache.match(request)) continue;
      const response = await fetch(new Request(request.url, { cache: 'no-cache' }));
      if (response.ok && response.status === 200) await cache.put(request, response.clone());
    } catch (error) {
      // Offline or slow: try again on the next launch.
    }
  }
}

self.addEventListener('fetch', event => {
  const request = event.request;
  if (request.method !== 'GET' || new URL(request.url).origin !== self.location.origin) return;

  if (request.mode === 'navigate') {
    // Network first, so a freshly published index.html is shown on the first launch.
    // The cached shell is used when the network is slow (2.5 s) or offline.
    event.respondWith((async () => {
      const cache = await caches.open(CACHE_NAME);
      const scopeWithoutSlash = APP_SCOPE_URL.replace(/\/$/, '');
      const fetchFresh = fetch(new Request(INDEX_URL, { cache: 'no-cache' })).then(async response => {
        if (response.ok) {
          await cache.put(INDEX_URL, response.clone());
          await cache.put(APP_SCOPE_URL, response.clone());
        }
        return response;
      }).catch(() => null);
      const timeout = new Promise(resolve => setTimeout(() => resolve(null), 2500));
      const fresh = await Promise.race([fetchFresh, timeout]);
      if (fresh && fresh.ok) return fresh;
      const cached = await cache.match(INDEX_URL)
        || await cache.match(APP_SCOPE_URL)
        || (scopeWithoutSlash ? await cache.match(scopeWithoutSlash) : null);
      if (cached) return cached;
      const late = await fetchFresh;
      if (late) return late;
      const recovery = await caches.match(new URL('recover.html', APP_SCOPE_URL).href);
      if (recovery) return recovery;
      return Response.error();
    })());
    return;
  }

  if (/\/audio\/lullaby-\d+\.mp3$/i.test(new URL(request.url).pathname)) {
    event.respondWith(handleAudioRequest(request));
    return;
  }

  // Static files (story covers, icons, styles, scripts): show the cached copy immediately,
  // then refresh it in the background. Images never wait on the network once cached.
  event.respondWith((async () => {
    const cache = await caches.open(CACHE_NAME);
    const cached = await cache.match(request);
    const refresh = fetch(request, { cache: 'no-cache' }).then(async response => {
      if (response.ok && response.status === 200) await cache.put(request, response.clone());
      return response;
    }).catch(() => null);
    if (cached) {
      event.waitUntil(refresh);
      return cached;
    }
    const fresh = await refresh;
    return fresh || Response.error();
  })());
});

self.addEventListener('message', event => {
  if (event.data && event.data.type === 'GET_VERSION' && event.ports && event.ports[0]) {
    event.ports[0].postMessage({ cacheName: CACHE_NAME });
  }
});
