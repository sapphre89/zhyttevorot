// Життєворот — робота без інтернету
const SHELL = "zh-shell-v1";
const THUMBS = "zh-thumbs-v1";
const MEDIA = "zh-media-v1";
const SHELL_FILES = ["./", "index.html", "design.css", "manifest.json", "icon.svg", "images/avtor.jpg"];

self.addEventListener("install", (e) => {
  e.waitUntil(caches.open(SHELL).then((c) => Promise.all(SHELL_FILES.map((f) => c.add(f).catch(() => {})))));
  self.skipWaiting();
});

self.addEventListener("activate", (e) => {
  e.waitUntil(caches.keys().then((keys) => Promise.all(
    keys.filter((k) => k.startsWith("zh-") && ![SHELL, THUMBS, MEDIA].includes(k)).map((k) => caches.delete(k))
  )).then(() => self.clients.claim()));
});

// Відповідь на запит частини файлу (перемотування відео)
async function rangeResponse(req, res) {
  const range = req.headers.get("range");
  if (!range) return res;
  const blob = await res.blob();
  const m = /bytes=(\d*)-(\d*)/.exec(range) || [];
  const start = m[1] ? +m[1] : 0;
  const end = m[2] ? Math.min(+m[2], blob.size - 1) : blob.size - 1;
  return new Response(blob.slice(start, end + 1), {
    status: 206,
    headers: {
      "Content-Type": res.headers.get("Content-Type") || "video/mp4",
      "Content-Range": `bytes ${start}-${end}/${blob.size}`,
      "Content-Length": String(end - start + 1),
      "Accept-Ranges": "bytes",
    },
  });
}

self.addEventListener("fetch", (e) => {
  const req = e.request;
  if (req.method !== "GET") return;
  const url = new URL(req.url);

  // Збережені записи — з телефона
  if (url.origin === location.origin && url.pathname.includes("/media/")) {
    e.respondWith(caches.open(MEDIA).then(async (c) => {
      const hit = await c.match(url.href);
      return hit ? rangeResponse(req, hit) : fetch(req);
    }));
    return;
  }

  // Обкладинки та шрифти — з кешу, оновлюємо у фоні
  if (url.hostname === "i.ytimg.com" || url.hostname.endsWith("gstatic.com") || url.hostname === "fonts.googleapis.com") {
    e.respondWith(caches.open(THUMBS).then(async (c) => {
      const hit = await c.match(req);
      const net = fetch(req).then((r) => { if (r.ok || r.type === "opaque") c.put(req, r.clone()); return r; }).catch(() => hit);
      return hit || net;
    }));
    return;
  }

  // Сам додаток — спершу мережа, без неї — збережена копія
  if (url.origin === location.origin) {
    e.respondWith(fetch(req).then((r) => {
      if (r.ok) caches.open(SHELL).then((c) => c.put(req, r.clone()));
      return r;
    }).catch(() => caches.match(req, { ignoreSearch: true }).then((h) => h || caches.match("index.html"))));
  }
});
