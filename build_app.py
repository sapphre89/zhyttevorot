# Збирає додаток «Життєворот» у папку app/:
#   основа (osnova-index.html) + дані каналу (data/kanal.json) + дизайн X (codex/design.css)
# Запуск:  python build_app.py
import json, re, os, sys
from datetime import date

ROOT = os.path.dirname(os.path.abspath(__file__))
P = lambda *a: os.path.join(ROOT, *a)

data = json.load(open(P("data", "kanal.json"), encoding="utf-8"))
items = data["items"]

# ---------------- Розділи ----------------
CATS = [
    ("history", "Історія"),
    ("people",  "Постаті"),
    ("poetry",  "Поезія і пісня"),
    ("holiday", "Свята й традиції"),
    ("native",  "Рідний край"),
    ("months",  "Календар місяців"),
    ("shorts",  "Коротко"),
]
CAT_OF = {}
def put(cat, ids):
    for i in ids.split():
        CAT_OF[i] = cat
put("poetry",  "-M3Kt0U05xI -JvqNJNgA3I OZQnCcORwkE oOd4A-FZIlY S3NGKpCsaxc wNu4I4ijXUM MWFj7Vow5ec VlBFOvq7X14")
put("people",  "8KplmKmiy-Y kZQQsAT7hqk q1zxWPyX9kA tH47XoIZc1A n4qVbVVj1Us YPIfcLKJ7ZA zjpn40SCcSk tFFrZRhs6AQ "
               "7Bc4y1FqhMA X0kmrTsUDmQ 4XX8wKEqCVI NY-VLfK2mFM kF6VsZXAkQQ j7xN-lw8i14 XeQo6lzPvEI T_qzXgm3L_0 JsN2SnhrDpY")
put("holiday", "0P9y1muXdB4 2ebvGmwEmXA 4EjdTKrDBJw zt4-qFjMXRQ vtkyyhCnxPw")
put("native",  "1T0qcoTsVdQ qvHWx2t7Jbc fKLjUVUwDNM TrRpbTs0BwU VqYscm1pvOs GRfXCZOSY8A")
put("months",  "NMAPiC6IXuY YStp3280rO4 pWXgDMDx3Kw OJm-qRqDGEQ Sutcemz6zWI i7bNZm4X6-w ftTSj-mT-S4 "
               "MWKWXNoWFCs n_JDxpplybE vYZiC-1m8pE u96OF6VwLLM rzsrFr2O-zk 1HTQR-o6YEs 13LrSE_2oGE")

# 1–2-хвилинні «відео», які насправді є короткими версіями
AS_SHORT = {"I-5iYTJWzLY": "fKLjUVUwDNM"}

def is_video(x):   # sec == 0 — тривалість ще не відома, віримо полю kind
    return x["kind"] == "video" and (x["sec"] >= 180 or x["sec"] == 0) and x["id"] not in AS_SHORT
videos = [x for x in items if is_video(x)]
shorts = [x for x in items if not is_video(x)]

def toks(x):
    return {t[:6] for t in re.findall(r"[а-щьюяґєіїʼ'a-z]{5,}", (x["title"] + " " + x["desc"]).lower())}
def days(a, b):
    return (date.fromisoformat(b) - date.fromisoformat(a)).days

# ---------------- Прив'язка Shorts до випусків ----------------
attached = {v["id"]: [] for v in videos}
standalone = []
for s in shorts:
    if s["id"] in AS_SHORT:
        attached[AS_SHORT[s["id"]]].append(s); continue
    ts = toks(s)
    def score(v):
        sc = len(ts & toks(v)) / max(1, len(ts))
        if s["title"].strip().lower() == v["title"].strip().lower():
            sc += 1
        return sc
    near = [v for v in videos if -3 <= days(s["date"], v["date"]) <= 10]
    best = max(near, key=score) if near else None
    if not best:
        cand = max(videos, key=score)
        best = cand if score(cand) >= 0.8 else None
    (attached[best["id"]].append(s) if best else standalone.append(s))

# ---------------- Текст опису ----------------
def clean(desc):
    out = []
    for line in desc.splitlines():
        l = line.strip()
        if not l or re.match(r"^(#\S+\s*)+$", l) or "http" in l:
            out.append("") if l == "" else None
            continue
        out.append(l)
    t = "\n".join(out)
    return re.sub(r"\n{3,}", "\n\n", t).strip()

MEDIA = {}
_md = P("app", "media")
if os.path.isdir(_md):
    for f in os.listdir(_md):
        stem, ext = os.path.splitext(f)
        if ext.lower() in (".mp4", ".m4a", ".mp3", ".webm", ".wav"):
            MEDIA[stem] = "media/" + f

def ep(x, cat, kind):
    return {
        "id": x["id"], "kind": kind, "cat": cat, "title": x["title"].strip(),
        "date": x["date"], "min": round(x["sec"] / 60) if x["sec"] else 0, "sec": x["sec"],
        "text": clean(x["desc"]),
        "media": MEDIA.get(x["id"]),
        "shorts": [{"id": s["id"], "title": s["title"].strip()} for s in sorted(attached.get(x["id"], []), key=lambda s: s["date"])],
    }

# Розділ для нових відео (яких немає в списках вище) — за словами в назві й описі
GUESS = [
    ("months",  r"годинник|калейдоскоп|стежки|зорі|промені|кроки|палітра|колесо|січн|лют|березн|квітн|травн|червн|липн|серпн|вересн|жовтн|листопад|грудн"),
    ("holiday", r"різдв|великд|коляд|новорічн|новий рік|писанк|свят[аоі]"),
    ("poetry",  r"поез|вірш|пісн|кохан|любов|рядки|лірик"),
    ("native",  r"кагарлик|росав|чернігів|болдин|музей|рідн\w* міст|рідн\w* кра"),
    ("people",  r"постат|життєпис|народився|поет|письменни|гетьман|митрополит"),
]
CURATED_UNTIL = "2026-12-12"   # до цієї дати розділи розставлено вручну
def guess_cat(v):
    if v["id"] in CAT_OF or v["date"] <= CURATED_UNTIL:
        return CAT_OF.get(v["id"], "history")
    title = v["title"].lower(); text = (v["title"] + " " + v["desc"][:300]).lower()
    for c, rx in GUESS:            # спершу лише назва
        if re.search(rx, title): return c
    for c, rx in GUESS:            # потім опис (місяці — лише за назвою)
        if c != "months" and re.search(rx, text): return c
    return "history"

EPIS = [ep(v, guess_cat(v), "video") for v in videos]
EPIS += [ep(s, "shorts", "short") for s in standalone]
EPIS.sort(key=lambda e: e["date"], reverse=True)
CATS = [(c, n) for c, n in CATS if any(e["cat"] == c for e in EPIS)]

print(f"випусків: {len(videos)}, shorts прив'язано: {sum(len(v) for v in attached.values())}, окремих shorts: {len(standalone)}")
for c, n in CATS:
    print(f"  {n}: {sum(1 for e in EPIS if e['cat'] == c)}")

# ---------------- Збирання HTML ----------------
t = open(P("osnova-index.html"), encoding="utf-8").read()

def rep(a, b, count=1):
    global t
    n = t.count(a)
    assert n == count, f"знайдено {n}× (очікувалось {count}): {a[:70]!r}"
    t = t.replace(a, b)

def rep_block(start, end, new):
    """Замінити все від start (включно) до end (не включно)."""
    global t
    i = t.index(start); j = t.index(end, i)
    t = t[:i] + new + t[j:]

# --- мета ---
rep("<title>Книга віршів та оповідань</title>", "<title>Життєворот</title>")
rep('content="Особиста збірка віршів та оповідань"', 'content="Авторська передача «Життєворот»: про те, чим жили українці"')
rep('content="Моя Книга"', 'content="Життєворот"')

# --- додаткові стилі ---
EXTRA_CSS = """
    /* ---------- Життєворот: відео-випуски ---------- */
    .video-poster { position: relative; display: block; width: 100%; aspect-ratio: 16 / 9; border-radius: 14px; overflow: hidden; background: var(--bg-secondary); border: 1px solid var(--border); }
    .video-poster img { width: 100%; height: 100%; object-fit: cover; display: block; }
    .video-poster .play-btn { position: absolute; left: 50%; top: 50%; transform: translate(-50%, -50%); }
    .video-poster:hover .play-btn { background-color: var(--accent-hover); }
    .video-wrap.vertical { aspect-ratio: 9 / 16; max-width: 320px; margin-left: auto; margin-right: auto; }
    .shorts-block { margin: 18px 0 6px; }
    .shorts-label { font-size: 0.74rem; text-transform: uppercase; letter-spacing: 0.14em; color: var(--text-muted); margin-bottom: 8px; }
    .short-chip { display: flex; align-items: center; gap: 10px; width: 100%; text-align: left; padding: 10px 12px; border-radius: 12px; border: 1px solid var(--border); background: var(--surface); margin-bottom: 8px; font-size: 0.9rem; color: var(--text); }
    .short-chip:hover { border-color: var(--accent); }
    .short-chip .chip-ic { width: 30px; height: 30px; border-radius: 50%; flex-shrink: 0; display: inline-flex; align-items: center; justify-content: center; background: var(--accent-soft); color: var(--accent); }
    .short-player { margin-top: 10px; }
    .work-thumb.wide { width: 92px; height: 52px; border-radius: 10px; }
    .filter-tabs { flex-wrap: nowrap; overflow-x: auto; scrollbar-width: none; margin-left: -22px; margin-right: -22px; padding: 0 22px 2px; }
    .filter-tabs::-webkit-scrollbar { display: none; }
    .filter-tab { white-space: nowrap; flex-shrink: 0; }
    .more-btn { display: block; margin: 18px auto 0; padding: 10px 20px; border-radius: 999px; border: 1px solid var(--border-strong); color: var(--text-muted); font-size: 0.85rem; }
"""
rep("    @media (prefers-reduced-motion: reduce) {", EXTRA_CSS + "\n    @media (prefers-reduced-motion: reduce) {")

# --- тексти інтерфейсу ---
rep("""          Читати
          <svg""", """          Дивитися
          <svg""")
rep('<section class="screen" id="screen-catalog" aria-label="Твори">', '<section class="screen" id="screen-catalog" aria-label="Випуски">')
rep('<h2 class="page-title">Твори</h2>', '<h2 class="page-title">Випуски</h2>')
rep('placeholder="Пошук за назвою або рядком…"', 'placeholder="Пошук: Шевченко, Різдво, Кагарлик…"')
rep('aria-label="Пошук творів"', 'aria-label="Пошук випусків"')
tabs = '<button class="filter-tab active" data-filter="all" role="tab">Усі</button>\n' + "\n".join(
    f'        <button class="filter-tab" data-filter="{c}" role="tab">{n}</button>' for c, n in CATS)
rep_block('<button class="filter-tab active" data-filter="all"', '      </div>\n      <div id="catalog-list">', tabs + "\n")
rep('<span id="reader-back-label">До творів</span>', '<span id="reader-back-label">До випусків</span>')
rep('<span>Текст твору</span>', '<span>Про випуск</span>')
rep('<p class="page-subtitle">Твори, які запали в серце</p>', '<p class="page-subtitle">Випуски, які запали в серце</p>')
rep('<section class="screen" id="screen-about" aria-label="Про автора">', '<section class="screen" id="screen-about" aria-label="Про канал">')
rep('<h2 class="page-title">Про автора</h2>', '<h2 class="page-title">Про канал</h2>')
rep('<span id="stat-poems-l">віршів</span>', '<span id="stat-poems-l">випусків</span>')
rep('<span id="stat-stories-l">оповідань</span>', '<span id="stat-stories-l">коротких</span>')
rep('<span id="stat-videos-l">записів</span>', '<span id="stat-videos-l">тем</span>')
rep("""        Твори
      </button>""", """        Випуски
      </button>""")
rep("""        Про автора
      </button>""", """        Про канал
      </button>""")

# --- налаштування ---
CONFIG = """const CONFIG = {
      authorName: "Життєворот",
      channelName: "YouTube-канал @zhyttevorot",
      channelUrl: "https://www.youtube.com/@zhyttevorot",
      coverLabel: "Авторська передача",
      coverSubtitle: "Про те, чим жили українці, — її голосом",
      dedication: "Для тебе, з любов'ю — від …",   // TODO: присвята від дарувальника
      authorPhoto: "images/avtor.jpg",             // кадр з випуску «Тиша і грім Василя Симоненка»
      authorBio: [
        "Про те, чим жили українці і що, ймовірно, впливатиме на ваше життя. Цікаві факти, історичні постаті у життєвороті епох.",
        "Щотижня — новий випуск: історія, постаті, поезія і пісня, свята, рідний край. Тут зібрано всі випуски каналу та їхні короткі версії, щоб їх можна було дивитися й слухати будь-коли."
      ],
      aboutNote: "Цей додаток — подарунок. Усі передачі належать авторці каналу «Життєворот»."
    };"""
rep_block("const CONFIG = {", "\n\n    /* =====", CONFIG)

cats_js = "const CATS = " + json.dumps([{"id": c, "name": n} for c, n in CATS], ensure_ascii=False) + ";\n    "
works_js = "const WORKS = " + json.dumps(EPIS, ensure_ascii=False, separators=(",", ":")) + ";"
rep_block("const WORKS = [", "\n\n    /* =====", cats_js + works_js)
# коментар над даними
rep_block("    /* =====================================================================\n       ТВОРИ — ЗАГЛУШКИ",
          "    const CATS",
          """    /* =====================================================================
       ВИПУСКИ — зібрано з каналу автоматично (build_app.py + data/kanal.json)
       kind: "video" | "short"; cat: розділ; min: тривалість; text: опис;
       shorts: короткі версії цього випуску
       ===================================================================== */
    """)

# --- допоміжне ---
rep('const hasVoice = (w) => !!(w.audio || w.youtubeId);', 'const hasVoice = (w) => true;')
rep('const firstLine = (w) => (w.text ? w.text.split("\\n").find((l) => l.trim()) : "") || "Лише аудіо";',
    'const firstLine = (w) => (w.text || "").replace(/\\s+/g, " ").replace(/^[.…\\s]+/, "").trim() || "Короткий випуск";\n'
    '    const catName = (c) => (CATS.find((x) => x.id === c) || {}).name || "";\n'
    '    const ytThumb = (id, q) => `https://i.ytimg.com/vi/${encodeURIComponent(id)}/${q || "mqdefault"}.jpg`;')
rep_block("    function coverInner(w) {", "    const fmtTime", """    function coverInner(w) {
      return `<img class="cover-img" src="${esc(ytThumb(w.id))}" alt="" loading="lazy" />`;
    }
""")

# --- каталог ---
rep('<div class="work-thumb cover-gen" aria-hidden="true">', '<div class="work-thumb wide cover-gen" aria-hidden="true">')
rep('${w.author ? `<div class="work-card-author">${esc(w.author)}</div>` : ""}',
    '<div class="work-card-author">${esc(catName(w.cat))}</div>')
rep('${hasVoice(w) ? `<span class="video-badge">${ICON_PLAY} Слухати</span>` : ""}',
    '<span class="video-badge">${ICON_PLAY} ${w.min ? w.min + " хв" : "дивитися"}</span>${w.shorts.length ? `<span>+ коротка версія</span>` : ""}')
rep('${w.written ? `<span>Написано ${esc(w.written)}</span>` : `<span>${esc(fmtDate(w.date))}</span>`}',
    '<span>${esc(fmtDate(w.date))}</span>')

rep_block("    function renderCatalog() {", "    function renderFavorites() {", """    let shown = 30;
    function renderCatalog() {
      const q = query.trim().toLowerCase();
      const match = (w) => !q || w.title.toLowerCase().includes(q) || (w.text || "").toLowerCase().includes(q) || w.shorts.some((s) => s.title.toLowerCase().includes(q));
      const list = WORKS.filter((w) => (filter === "all" || w.cat === filter) && match(w));
      let html = "";
      if (filter === "all" && !q) {
        html = `<div class="works-list">${list.slice(0, shown).map(workCard).join("")}</div>`;
        if (list.length > shown) html += `<button class="more-btn" id="more-btn">Показати ще (${list.length - shown})</button>`;
      } else {
        html = list.length ? `<h3 class="catalog-group-title">${esc(filter === "all" ? "Знайдено" : catName(filter))}<span class="catalog-group-count">${list.length}</span></h3>
          <div class="works-list">${list.map(workCard).join("")}</div>` : "";
      }
      $("#catalog-list").innerHTML = list.length ? html : emptyState("Нічого не знайдено", "Спробуйте інше слово або інший розділ");
      const mb = $("#more-btn");
      if (mb) mb.addEventListener("click", () => { shown += 30; renderCatalog(); });
      const nv = WORKS.filter((w) => w.kind === "video").length;
      $("#catalog-subtitle").textContent = `${nv} ${plural(nv, "випуск", "випуски", "випусків")} · нові зверху`;
    }

""")

# --- читанка: відео замість аудіоплеєра ---
rep_block("    function renderListen(w) {", "    function openWork(id, opts = {}) {", """    const embed = (id, title, vertical) => `<div class="video-wrap${vertical ? " vertical" : ""}">
        <iframe src="https://www.youtube-nocookie.com/embed/${encodeURIComponent(id)}?autoplay=1&rel=0&playsinline=1" title="${esc(title)}" allow="autoplay; encrypted-media; picture-in-picture; fullscreen" allowfullscreen></iframe>
      </div>
      <a class="video-open-link" href="https://www.youtube.com/${vertical ? "shorts/" : "watch?v="}${encodeURIComponent(id)}" target="_blank" rel="noopener">Відкрити в YouTube</a>`;

    function renderListen(w) {
      const block = $("#listen-block");
      const vertical = w.kind === "short";
      block.innerHTML = `<button class="video-poster" id="btn-listen" aria-label="Дивитися: ${esc(w.title)}">
          <img src="${esc(ytThumb(w.id, "hqdefault"))}" alt="" />
          <span class="play-btn" aria-hidden="true">${ICON_PLAY_BIG}</span>
        </button>
        ${w.shorts.length ? `<div class="shorts-block"><div class="shorts-label">Коротка версія</div>
          ${w.shorts.map((s) => `<button class="short-chip" data-short="${esc(s.id)}"><span class="chip-ic">${ICON_PLAY}</span><span>${esc(s.title)}</span></button>`).join("")}
          <div class="short-player" id="short-player"></div></div>` : ""}`;
      $("#btn-listen").addEventListener("click", () => {
        $("#btn-listen").outerHTML = embed(w.id, w.title, vertical);
      });
      block.querySelectorAll("[data-short]").forEach((b) => b.addEventListener("click", () => {
        const s = w.shorts.find((x) => x.id === b.dataset.short);
        if (!$("#btn-listen")) renderListen(w);   // зупинити повне відео
        $("#short-player").innerHTML = embed(s.id, s.title, true);
      }));
    }

""")
rep('$("#reader-kind").textContent = w.type === "poem" ? "Вірш" : "Оповідання";', '$("#reader-kind").textContent = catName(w.cat);')
rep('$("#reader-author").textContent = w.author || "";', '$("#reader-author").textContent = "";')
rep('$("#reader-cover").innerHTML = coverInner(w);', '$("#reader-cover").style.display = "none";')
rep_block('      $("#reader-date").textContent = [w.written', '      const text = $("#reader-text");',
          '      $("#reader-date").textContent = `Випуск від ${fmtDate(w.date)}${w.min ? " · " + w.min + " хв" : ""}`;\n')
rep('text.className = "reader-text " + w.type;', 'text.className = "reader-text story";')
rep_block('      if (!w.text) {\n        text.innerHTML = "";', '      $("#text-section")',
          '      text.innerHTML = (w.text || "").split(/\\n\\s*\\n/).map((p) => `<p>${esc(p.trim()).replace(/\\n/g, "<br>")}</p>`).join("");\n')
rep('const open = !hasVoice(w) || store.get("textOpen", false);', 'const open = store.get("textOpen", true);')
rep('readerReturn === "favorites" ? "До обраного" : "До творів"', 'readerReturn === "favorites" ? "До обраного" : "До випусків"')
rep("""      $("#reader-prev").onclick""", """      $("#reader-prev").querySelector(".reader-nav-label").textContent = "← Новіший";
      $("#reader-next").querySelector(".reader-nav-label").textContent = "Давніший →";
      $("#reader-prev").onclick""")

# --- «Про канал» ---
rep('document.title = CONFIG.authorName + " — вірші та оповідання";', 'document.title = CONFIG.authorName;')
rep_block('      const np = WORKS.filter((w) => w.type === "poem").length;', '    }\n\n    /* =====', """      const nv = WORKS.filter((w) => w.kind === "video").length;
      const ns = WORKS.reduce((a, w) => a + w.shorts.length + (w.kind === "short" ? 1 : 0), 0);
      $("#stat-poems").textContent = nv;
      $("#stat-poems-l").textContent = plural(nv, "випуск", "випуски", "випусків");
      $("#stat-stories").textContent = ns;
      $("#stat-stories-l").textContent = plural(ns, "коротке", "короткі", "коротких");
      $("#stat-videos").textContent = CATS.length;
      $("#stat-videos-l").textContent = "розділів";
""")


# --- ОФЛАЙН: service worker, manifest, збереження записів ---
OFF_CSS = """
    .offline-row { display: flex; align-items: center; justify-content: space-between; gap: 10px; margin: 12px 0 4px; font-size: 0.82rem; color: var(--text-muted); }
    .save-btn { display: inline-flex; align-items: center; gap: 8px; padding: 9px 16px; border-radius: 999px; border: 1px solid var(--accent); color: var(--accent); font-weight: 600; font-size: 0.84rem; }
    .save-btn.saved { background: var(--accent-soft); }
    .save-btn:disabled { opacity: .6; cursor: default; }
    .local-video { width: 100%; border-radius: 14px; background: #000; display: block; }
    .offline-banner { position: fixed; top: max(12px, env(safe-area-inset-top)); left: 16px; z-index: 45; font-size: .72rem; padding: 6px 10px; border-radius: 999px; background: var(--nav-bg); border: 1px solid var(--border); color: var(--text-muted); display: none; }
    body.is-offline .offline-banner { display: block; }
    .offline-note { padding: 18px; border-radius: 14px; border: 1px dashed var(--border-strong); text-align: center; color: var(--text-muted); font-size: .9rem; }
"""
rep("    @media (prefers-reduced-motion: reduce) {", OFF_CSS + "\n    @media (prefers-reduced-motion: reduce) {")
rep('<div class="toast" id="toast" role="status"></div>', '<div class="toast" id="toast" role="status"></div>\n  <div class="offline-banner" id="offline-banner">Без інтернету</div>')
rep_block('<link rel="manifest" href="data:', '\n', '<link rel="manifest" href="manifest.json" />')
rep('<button class="filter-tab active" data-filter="all" role="tab">Усі</button>',
    '<button class="filter-tab active" data-filter="all" role="tab">Усі</button>\n        <button class="filter-tab" data-filter="saved" role="tab">⬇ Збережені</button>')
rep('const list = WORKS.filter((w) => (filter === "all" || w.cat === filter) && match(w));',
    'const list = WORKS.filter((w) => (filter === "all" || (filter === "saved" ? saved.has(w.id) : w.cat === filter)) && match(w));')
rep('${esc(filter === "all" ? "Знайдено" : catName(filter))}', '${esc(filter === "all" ? "Знайдено" : filter === "saved" ? "Збережені на телефоні" : catName(filter))}')
rep('emptyState("Нічого не знайдено", "Спробуйте інше слово або інший розділ")',
    '(filter === "saved" ? emptyState("Ще нічого не збережено", "Відкрийте випуск і натисніть «Зберегти для офлайну»") : emptyState("Нічого не знайдено", "Спробуйте інше слово або інший розділ"))')
rep('${w.shorts.length ? `<span>+ коротка версія</span>` : ""}',
    '${w.shorts.length ? `<span>+ коротка версія</span>` : ""}${saved.has(w.id) ? `<span>⬇ збережено</span>` : ""}')

# відтворення: локальний файл, якщо є; інакше YouTube (лише онлайн)
rep("""      $("#btn-listen").addEventListener("click", () => {
        $("#btn-listen").outerHTML = embed(w.id, w.title, vertical);
      });""", """      if (w.media) {
        block.insertAdjacentHTML("beforeend", `<div class="offline-row"><span id="save-info"></span><button class="save-btn" id="save-btn"></button></div>`);
        renderSave(w);
      }
      $("#btn-listen").addEventListener("click", () => {
        if (w.media) {
          $("#btn-listen").outerHTML = `<video class="local-video" src="${esc(w.media)}" controls autoplay playsinline></video>`;
        } else if (!navigator.onLine) {
          toast("Без інтернету цей випуск не відтвориться");
        } else {
          $("#btn-listen").outerHTML = embed(w.id, w.title, vertical);
        }
      });""")
rep("    function openWork(id, opts = {}) {", r"""    /* ---------- ОФЛАЙН ---------- */
    let saved = new Set(store.get("saved", []));
    const MEDIA_CACHE = "zh-media-v1";
    const fmtMB = (b) => (b / 1048576).toFixed(b > 104857600 ? 0 : 1) + " МБ";
    function renderSave(w) {
      const b = $("#save-btn"), info = $("#save-info");
      if (!b) return;
      const on = saved.has(w.id);
      b.classList.toggle("saved", on);
      b.disabled = false;
      b.textContent = on ? "✓ Збережено · прибрати" : "⬇ Зберегти для офлайну";
      info.textContent = on ? "Гратиме без інтернету" : "";
      b.onclick = () => (on ? unsave(w) : save(w));
    }
    async function save(w) {
      if (!("caches" in window)) { toast("Цей браузер не вміє зберігати"); return; }
      const b = $("#save-btn"), info = $("#save-info");
      b.disabled = true; b.textContent = "Зберігаю…";
      try {
        const res = await fetch(w.media);
        if (!res.ok) throw new Error(res.status);
        const total = +res.headers.get("content-length") || 0;
        const reader = res.body.getReader(); const parts = []; let got = 0;
        for (;;) {
          const { done, value } = await reader.read();
          if (done) break;
          parts.push(value); got += value.length;
          if (info) info.textContent = total ? `${Math.round(got / total * 100)}% · ${fmtMB(total)}` : fmtMB(got);
        }
        const blob = new Blob(parts, { type: res.headers.get("content-type") || "video/mp4" });
        const c = await caches.open(MEDIA_CACHE);
        await c.put(new URL(w.media, location.href).href, new Response(blob, { headers: { "Content-Type": blob.type, "Content-Length": blob.size } }));
        saved.add(w.id); store.set("saved", [...saved]);
        toast("Збережено на телефон");
      } catch (e) { toast("Не вдалося зберегти"); }
      if (currentWorkId === w.id) renderSave(w);
    }
    async function unsave(w) {
      try { const c = await caches.open(MEDIA_CACHE); await c.delete(new URL(w.media, location.href).href); } catch {}
      saved.delete(w.id); store.set("saved", [...saved]);
      toast("Прибрано з телефона");
      if (currentWorkId === w.id) renderSave(w);
    }
    function netState() { document.body.classList.toggle("is-offline", !navigator.onLine); }
    addEventListener("online", netState); addEventListener("offline", netState); netState();
    if ("serviceWorker" in navigator && location.protocol !== "file:") {
      navigator.serviceWorker.register("sw.js").catch(() => {});
    }

    /* ---------- ТИХЕ ОНОВЛЕННЯ: нові відео з каналу ---------- */
    async function refreshEpisodes() {
      if (!navigator.onLine) return;
      try {
        const r = await fetch("episodes.json?t=" + Date.now(), { cache: "no-store" });
        if (!r.ok) return;
        const fresh = await r.json();
        const known = new Set(WORKS.map((w) => w.id));
        const added = fresh.filter((w) => !known.has(w.id));
        const changed = added.length || fresh.some((w) => {
          const old = WORKS.find((x) => x.id === w.id);
          return old && (old.shorts.length !== w.shorts.length || old.media !== w.media);
        });
        if (!changed) return;
        WORKS.splice(0, WORKS.length, ...fresh);
        if (currentScreen === "catalog") renderCatalog();
        if (currentScreen === "favorites") renderFavorites();
        fillConfig();
        if (added.length) toast(added.length === 1 ? "Новий випуск: " + added[0].title : "Нових випусків: " + added.length);
      } catch {}
    }
    setTimeout(refreshEpisodes, 1500);
    document.addEventListener("visibilitychange", () => { if (!document.hidden) refreshEpisodes(); });

    function openWork(id, opts = {}) {""")

# --- картки випусків: великий кадр + назва (замінює стару картку цілком) ---
rep_block("    function workCard(w) {", "    function emptyState(", """    function workCard(w) {
      const fav = favorites.has(w.id);
      const meta = [catName(w.cat), fmtDate(w.date)].filter(Boolean).join(" · ");
      return `
        <article class="ep-card" data-open="${esc(w.id)}" tabindex="0">
          <div class="ep-thumb">
            <img src="${esc(ytThumb(w.id, "hqdefault"))}" alt="" loading="lazy" />
            ${w.min ? `<span class="ep-dur">${w.min} хв</span>` : ""}
            ${saved.has(w.id) ? `<span class="ep-saved">⬇ збережено</span>` : ""}
          </div>
          <div class="ep-body">
            <h3 class="ep-title">${esc(w.title)}</h3>
            <div class="ep-meta"><span>${esc(meta)}</span>${w.shorts.length ? `<span class="ep-short">+ коротка версія</span>` : ""}</div>
          </div>
          <button class="fav-icon-btn ep-fav ${fav ? "is-fav" : ""}" data-fav="${esc(w.id)}" aria-label="${fav ? "Прибрати з обраного" : "Додати в обране"}">${ICON_HEART(fav)}</button>
        </article>`;
    }

""")

# --- дизайн X ---
rep("family=Montserrat:wght@400;500;600&display=swap", "family=Montserrat:wght@400;500;600&family=Playfair+Display:ital,wght@0,600;0,700;1,500&display=swap")
ABOUT_CSS = """
  <style>
    /* «Про канал» — святковіший шрифт (поверх дизайну X) */
    #screen-about .page-title { font-family: 'Playfair Display', Georgia, serif; font-weight: 700; font-size: 2.1rem; letter-spacing: -0.01em; }
    #screen-about .about-name { font-family: 'Playfair Display', Georgia, serif; font-weight: 700; font-size: 2.05rem; letter-spacing: 0; margin-top: 4px; }
    #screen-about .about-channel { font-family: 'Playfair Display', Georgia, serif; font-style: italic; font-weight: 500; font-size: 0.95rem; letter-spacing: 0.01em; }
    #screen-about .about-stat b { font-family: 'Playfair Display', Georgia, serif; font-weight: 700; font-size: 1.9rem; }
    #screen-about .about-stat span { font-family: 'Lora', Georgia, serif; font-style: italic; font-size: 0.8rem; }
    #screen-about .about-bio { font-family: 'Lora', Georgia, serif; font-size: 1.04rem; line-height: 1.8; }
    #screen-about .about-bio p:first-child::first-letter { font-family: 'Playfair Display', Georgia, serif; font-weight: 700; font-size: 2.7em; float: left; line-height: 0.9; margin: 0.06em 0.1em 0 0; color: var(--accent); }
    #screen-about .about-note { font-family: 'Playfair Display', Georgia, serif; font-style: italic; font-size: 0.98rem; }
    /* Картки випусків: великий кадр + назва */
    .works-list { display: grid; grid-template-columns: 1fr; gap: 18px; }
    @media (min-width: 560px) { .works-list { grid-template-columns: 1fr 1fr; gap: 16px; } }
    .ep-card { position: relative; cursor: pointer; border-radius: 18px; overflow: hidden; background: var(--surface); border: 1px solid var(--border); transition: transform .2s ease, border-color .2s ease; }
    .ep-card:hover { transform: translateY(-2px); border-color: var(--border-strong); }
    .ep-card:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }
    .ep-thumb { position: relative; aspect-ratio: 16 / 9; background: var(--bg-secondary); }
    .ep-thumb img { width: 100%; height: 100%; object-fit: cover; display: block; }
    .ep-dur, .ep-saved { position: absolute; bottom: 8px; font-family: var(--ui-font, sans-serif); font-weight: 600; font-size: .72rem; line-height: 1; padding: 5px 8px; border-radius: 8px; background: rgba(0,0,0,.72); color: #fff; }
    .ep-dur { right: 8px; }
    .ep-saved { left: 8px; }
    .ep-body { padding: 12px 52px 14px 14px; }
    .ep-title { font-family: 'Playfair Display', Georgia, serif; font-weight: 700; font-size: 1.12rem; line-height: 1.3; color: var(--text); margin: 0 0 6px; display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; }
    .ep-meta { display: flex; flex-wrap: wrap; gap: 4px 10px; font-size: .78rem; color: var(--text-muted); }
    .ep-short { color: var(--accent); font-weight: 600; }
    .ep-fav { position: absolute; right: 6px; bottom: 8px; }
  </style>
"""
rep("</head>", '  <link rel="stylesheet" href="design.css" />' + ABOUT_CSS + '</head>')

os.makedirs(P("app"), exist_ok=True)
open(P("app", "index.html"), "w", encoding="utf-8").write(t)
import shutil
shutil.copyfile(P("codex", "design.css"), P("app", "design.css"))
json.dump(EPIS, open(P("app", "episodes.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
os.makedirs(P("app", "images"), exist_ok=True)
shutil.copyfile(P("images", "avtor.jpg"), P("app", "images", "avtor.jpg"))
for name in ("sw.js", "manifest.json", "icon.svg"):
    shutil.copyfile(P("pwa", name), P("app", name))
print("app/index.html:", len(t) // 1024, "KB", "| записів для офлайну:", len(MEDIA))
