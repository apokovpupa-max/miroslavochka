const CACHE_NAME = 'miroslavochka-pwa-2.5.99-covers3';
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

  const optionalFiles = [
    'images/stories/prostokvashino.jpg?v=u3',
    'images/stories/flower.jpg?v=u3',
    'images/stories/buratino.jpg?v=u3',
    'images/stories/rex.jpg?v=u3',
    'images/stories/emerald.jpg?v=u3',
    'images/stories/peppi.jpg?v=u3',
    'images/stories/ole.jpg?v=u3',
    'images/stories/snow.jpg?v=u3',
    'images/stories/gav.jpg?v=u3',
    'images/stories/pooh.jpg?v=u3',
    'images/stories/peppi.jpg?v=u2',
    'images/stories/ole.jpg?v=u2',
    'images/stories/emerald.jpg?v=u2',
    'images/stories/snow.jpg?v=u2',
    'images/stories/gav.jpg?v=u2',
    'images/stories/pooh.jpg?v=u2',
    'icons/app-icon.jpg?v=2.5.99',
    'manifest.webmanifest?v=2.5.99',
    'icons/app-icon.svg?v=2.5.99',
    'recover.html',
    'icons/apple-touch-icon.png?v=2.5.99',
    'icons/icon-192.png?v=2.5.99',
    'icons/icon-512.png?v=2.5.99'
  ];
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
  })());
});

self.addEventListener('fetch', event => {
  const request = event.request;
  if (request.method !== 'GET' || new URL(request.url).origin !== self.location.origin) return;

  if (request.mode === 'navigate') {
    event.respondWith((async () => {
      try {
        const response = await fetch(request, { cache: 'no-store' });
        if (response.ok) {
          const cache = await caches.open(CACHE_NAME);
          try { await cache.put(request, response.clone()); } catch (cacheError) {}
          try { await cache.put(INDEX_URL, response.clone()); } catch (cacheError) {}
          try { await cache.put(APP_SCOPE_URL, response.clone()); } catch (cacheError) {}
        }
        return response;
      } catch (error) {
        const cache = await caches.open(CACHE_NAME);
        const scopeWithoutSlash = APP_SCOPE_URL.replace(/\/$/, '');
        const cached = await cache.match(request, { ignoreSearch: true })
          || await cache.match(APP_SCOPE_URL)
          || (scopeWithoutSlash ? await cache.match(scopeWithoutSlash) : null)
          || await cache.match(INDEX_URL)
          || await caches.match(request, { ignoreSearch: true });
        if (cached) return cached;
        const recovery = await caches.match(new URL('recover.html', APP_SCOPE_URL).href);
        if (recovery) return recovery;
        throw error;
      }
    })());
    return;
  }

  if (/\/audio\/lullaby-\d+\.mp3$/i.test(new URL(request.url).pathname)) {
    event.respondWith(handleAudioRequest(request));
    return;
  }

  event.respondWith((async () => {
    try {
      const response = await fetch(request, { cache: 'no-cache' });
      if (response.ok && response.status === 200) {
        const cache = await caches.open(CACHE_NAME);
        await cache.put(request, response.clone());
      }
      return response;
    } catch (error) {
      const cached = await caches.match(request);
      if (cached) return cached;
      throw error;
    }
  })());
});

self.addEventListener('message', event => {
  if (event.data && event.data.type === 'GET_VERSION' && event.ports && event.ports[0]) {
    event.ports[0].postMessage({ cacheName: CACHE_NAME });
  }
});
