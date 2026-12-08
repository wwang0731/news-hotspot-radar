// Frame-by-frame recorder for the News Radar demo: every frame sets the camera, caption, cursor and panel
// position explicitly, waits for a render, and takes a 2x screenshot. Output: frames/f00000.jpg ...
import { chromium } from "playwright-core";
import fs from "fs";

const URL = process.env.RADAR_URL || "http://localhost:8000/";   // e.g. RADAR_URL=http://<vm-ip>:8000/ node record_demo.mjs
const FPS = 15, W = 1600, H = 900;
const OUT = URL_("frames");
function URL_(d) { fs.rmSync(d, { recursive: true, force: true }); fs.mkdirSync(d); return d; }

const browser = await chromium.launch({ channel: "chrome", headless: true,
  args: ["--ignore-gpu-blocklist", "--enable-gpu", "--use-angle=metal"] });
const page = await browser.newPage({ viewport: { width: W, height: H }, deviceScaleFactor: 2 });
await page.route(u => u.pathname === "/", async route => {   // expose the globe object for this recording only (the live site is unchanged)
  const r = await route.fetch(); let body = await r.text();
  body = body.replace('const globe = Globe()($("globe"))', 'const globe = window.__g = Globe()($("globe"))');
  await route.fulfill({ response: r, body });
});
await page.goto(URL, { waitUntil: "networkidle" });
await page.waitForFunction(() => document.querySelectorAll("#hot .row").length > 0, null, { timeout: 60000 });
await page.waitForTimeout(3000);

// ---- setup inside the page -------------------------------------------------------------------
await page.evaluate(() => {
  __g.controls().autoRotate = false;
  const st = document.createElement("style");
  st.textContent = `.panel{transition:none!important}
    #demo-cap{position:fixed;left:50%;bottom:30px;transform:translateX(-50%);max-width:1040px;padding:11px 24px;
      background:rgba(8,12,20,.88);border:1px solid rgba(121,192,255,.45);border-radius:12px;color:#fff;
      font:600 23px/1.35 Inter,Arial,sans-serif;text-align:center;z-index:99999;box-shadow:0 6px 30px rgba(0,0,0,.6);white-space:nowrap}
    #demo-cap .s{font:400 16px/1.4 Inter,Arial,sans-serif;color:#b9c6d6;margin-top:5px}
    #demo-cur{position:fixed;z-index:100000;width:22px;height:22px;pointer-events:none;margin:-2px 0 0 -3px}
    #demo-rip{position:fixed;z-index:99998;border:2px solid #79c0ff;border-radius:50%;pointer-events:none}`;
  document.head.appendChild(st);
  const cap = document.createElement("div"); cap.id = "demo-cap"; document.body.appendChild(cap);
  const cur = document.createElement("div"); cur.id = "demo-cur";
  cur.innerHTML = `<svg viewBox="0 0 24 24" width="22" height="22"><path d="M3 2 L3 19 L7.5 14.8 L10.6 21.5 L13.4 20.3 L10.3 13.7 L16.5 13.7 Z" fill="#fff" stroke="#000" stroke-width="1.3" stroke-linejoin="round"/></svg>`;
  document.body.appendChild(cur);
  const rip = document.createElement("div"); rip.id = "demo-rip"; document.body.appendChild(rip);
  window.__d = {
    pov(lat, lng, alt) { __g.pointOfView({ lat, lng, altitude: alt }, 0); },
    cap(html, sub, op) { cap.innerHTML = html + (sub ? `<div class="s">${sub}</div>` : ""); cap.style.opacity = op; cap.style.display = html ? "block" : "none"; },
    cur(x, y, show) { cur.style.left = x + "px"; cur.style.top = y + "px"; cur.style.display = show ? "block" : "none"; },
    rip(x, y, k) { if (k < 0 || k > 1) { rip.style.display = "none"; return; } const r = 6 + 26 * k;
      Object.assign(rip.style, { display: "block", left: x - r + "px", top: y - r + "px", width: 2 * r + "px", height: 2 * r + "px", opacity: 1 - k }); },
    panel(k) { const p = document.getElementById("panel"); p.style.transform = `translateX(${(1 - k) * 470}px)`; },
    screen(lat, lng) { const c = __g.getScreenCoords(lat, lng); return [c.x, c.y]; },
    rect(sel) { const r = document.querySelector(sel).getBoundingClientRect(); return [r.left, r.top, r.width, r.height]; },
    centroid(iso) {   // centre of the largest ring of a country polygon
      const f = __g.polygonsData().find(f => f.properties.ADM0_A3 === iso); if (!f) return null;
      const polys = f.geometry.type === "Polygon" ? [f.geometry.coordinates] : f.geometry.coordinates;
      const ring = polys.map(p => p[0]).sort((a, b) => b.length - a.length)[0];
      const lng = ring.reduce((s, p) => s + p[0], 0) / ring.length, lat = ring.reduce((s, p) => s + p[1], 0) / ring.length;
      return [lat, lng];
    },
    open(iso) { __g.onPolygonClick()({ properties: { ADM0_A3: iso } }); },
    text() { return { sub: document.getElementById("p-sub").textContent, name: document.getElementById("p-name").textContent,
      topics: [...document.querySelectorAll("#p-topics .topic")].map(t => [t.children[0].textContent, t.querySelector(".v").textContent]) }; },
  };
  __d.panel(0); document.getElementById("panel").classList.remove("open");
});

// ---- helpers ---------------------------------------------------------------------------------
const ease = k => (k <= 0 ? 0 : k >= 1 ? 1 : k < .5 ? 2 * k * k : 1 - Math.pow(-2 * k + 2, 2) / 2);
const lerp = (a, b, k) => a + (b - a) * k;
const seg = (t, a, b) => (t - a) / (b - a);
const ev = (fn, ...a) => page.evaluate(([fn, a]) => window.__d[fn](...a), [fn, a]);
let frame = 0;
async function shot() {
  await page.evaluate(() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r))));
  await page.screenshot({ path: `${OUT}/f${String(frame++).padStart(5, "0")}.jpg`, type: "jpeg", quality: 93 });
}
const fmtZ = z => String(z).replace("-", "−");

// ---- data the captions need -------------------------------------------------------------------
const US = [39, -98];
const hot = await page.evaluate(() => { const r = document.querySelector("#hot .row"); return { iso: r.dataset.iso, name: r.children[0].textContent }; });
const hotC = await ev("centroid", hot.iso);
console.log("hot #1:", hot, hotC);

// ---- timeline (seconds) ------------------------------------------------------------------------
const T_END = 35;
let usInfo = null, hotInfo = null, searchNote = null, searchDone = false, cleared = false, usOpened = false, hotOpened = false;
const SEARCH_W = "Trump";
const ME = [30, 52];                       // Middle East / Iran view for the search highlight

for (let i = 0; i <= T_END * FPS; i++) {
  const t = i / FPS;
  let pov, cap = ["", "", 0], cur = null, rip = null, pk = 0;

  // camera
  if (t < 4.5) pov = [24, lerp(-58, -70, t / 4.5), 2.1];
  else if (t < 6.5) { const k = ease(seg(t, 4.5, 6.5)); pov = [lerp(24, US[0], k), lerp(-70, US[1] + 20, k), lerp(2.1, 1.55, k)]; }
  else if (t < 14) pov = [US[0], lerp(US[1] + 20, US[1] + 14, seg(t, 6.5, 14)), 1.55];
  else if (t < 16.6) pov = [US[0], US[1] + 14, 1.55];
  else if (t < 19.5) { const k = ease(seg(t, 16.6, 19.5)); pov = [lerp(US[0], ME[0], k), lerp(US[1] + 14, ME[1] - 8, k), lerp(1.55, 1.9, k)]; }
  else if (t < 23.2) pov = [ME[0], lerp(ME[1] - 8, ME[1] + 2, seg(t, 19.5, 23.2)), 1.9];
  else if (t < 25) { const k = ease(seg(t, 23.2, 25)); pov = [lerp(ME[0], hotC[0], k), lerp(ME[1] + 2, hotC[1] + 20, k), lerp(1.9, 1.6, k)]; }
  else pov = [hotC[0], lerp(hotC[1] + 20, hotC[1] + 10, seg(t, 25, T_END)), 1.6];
  await ev("pov", ...pov);

  // actions at fixed times
  if (t >= 5.6 && !usOpened) { usOpened = true; await ev("open", "USA"); await page.waitForTimeout(1500); usInfo = await ev("text"); console.log(usInfo); }
  if (t >= 16.3 && !searchDone) {
    searchDone = true;
    await page.evaluate(() => { document.getElementById("q").dispatchEvent(new KeyboardEvent("keydown", { key: "Enter" })); });
    await page.waitForFunction(() => document.getElementById("note").textContent.length > 5, null, { timeout: 30000 });
    searchNote = await page.evaluate(() => document.getElementById("note").textContent); console.log(searchNote);
  }
  if (t >= 22.2 && !cleared) {
    cleared = true;
    await page.evaluate(() => { const q = document.getElementById("q"); q.value = ""; q.dispatchEvent(new KeyboardEvent("keydown", { key: "Enter" })); });
  }
  if (t >= 23.5 && !hotOpened) { hotOpened = true; await ev("open", hot.iso); await page.waitForTimeout(1500); hotInfo = await ev("text"); console.log(hotInfo); }

  // search box typing 14.8 → 16.2
  if (t >= 14.6 && t < 22.2) {
    const n = Math.max(0, Math.min(SEARCH_W.length, Math.floor(seg(t, 14.8, 16.0) * SEARCH_W.length + 1)));
    await page.evaluate(v => { const q = document.getElementById("q"); q.value = v; if (v) q.focus(); }, t < 14.8 ? "" : SEARCH_W.slice(0, n));
  }

  // panel
  if (t >= 6.4 && t < 14) pk = ease(seg(t, 6.4, 6.8));
  else if (t >= 14 && t < 14.4) pk = 1 - ease(seg(t, 14, 14.4));
  else if (t >= 24.6) pk = ease(seg(t, 24.6, 25));
  await ev("panel", pk);

  // cursor + click ripple
  if (t >= 3.2 && t < 6.6) {
    const [ux, uy] = await ev("screen", US[0], US[1] + 3);
    const k = ease(seg(t, 3.2, 5.4)); cur = [lerp(W * 0.8, ux, k), lerp(H * 0.75, uy, k)];
    rip = [ux, uy, seg(t, 5.5, 6.1)];
  } else if (t >= 14 && t < 16.8) {
    const [x, y, w, h] = await ev("rect", "#q");
    const k = ease(seg(t, 14, 14.7)); cur = [lerp(W * 0.6, x + w * 0.55, k), lerp(H * 0.5, y + h * 0.6, k)];
    rip = [x + w * 0.55, y + h * 0.6, seg(t, 16.2, 16.7)];
  } else if (t >= 21.6 && t < 24.4) {
    const [x, y, w, h] = await ev("rect", "#hot .row");
    const k = ease(seg(t, 21.6, 23)); cur = [lerp(W * 0.55, x + 40, k), lerp(H * 0.45, y + h * 0.55, k)];
    rip = [x + 40, y + h * 0.55, seg(t, 23.3, 23.9)];
  }
  await ev("cur", cur ? cur[0] : 0, cur ? cur[1] : 0, !!cur);
  await ev("rip", rip ? rip[0] : 0, rip ? rip[1] : 0, rip ? rip[2] : -1);

  // captions (fade in over 0.3 s)
  const C = (a, b, html, sub) => { if (t >= a && t < b) cap = [html, sub, Math.min(1, seg(t, a, a + 0.3))]; };
  C(0, 4.4, `News Radar: which places in the world's news are <span style="color:#ff9a4d">unusually hot</span> right now?`,
    `light size = how much news &nbsp;·&nbsp; light colour = how unusual vs. each place's own 60-day normal`);
  C(4.4, 6.8, `Click a country: the <b>United States</b>`, `the place with the most news in the world`);
  if (usInfo) {
    const m = usInfo.sub.match(/([\d,]+) articles.*z (-?[\d.]+)/);
    C(6.8, 10.4, `USA: ${m[1]} articles in 24 h, the most news by far`,
      `but its anomaly is <b style="color:#79c0ff">z = ${fmtZ(Math.round(m[2] * 10) / 10)}</b>: for the US, this is a normal day`);
    C(10.4, 14, `Inside the US: <span style="color:#ff9a4d">${usInfo.topics[0][0]}</span> is the rising topic (${usInfo.topics[0][1]})`,
      `plus the 30-day line (batch in blue, live in orange) and the most reprinted headlines`);
  }
  C(14, 16.8, `Search any topic with <b>Atlas Search</b>`, `full-text search over article titles, grouped by where each story is located`);
  if (searchNote) C(16.8, 21.6, `“${SEARCH_W}”: most of these stories are located <span style="color:#79c0ff">outside the US</span>`,
    searchNote.split(" · ").slice(0, 2).join(" · ").replace(/^"[^"]*": /, ""));
  C(21.6, 25.2, `Volume says USA. The radar asks: <span style="color:#ff9a4d">what is unusual?</span>`,
    `hot list = countries furthest above their own normal in the last 24 h`);
  if (hotInfo) {
    const m = hotInfo.sub.match(/([\d,]+) articles.*z (-?[\d.]+)/);
    const tp = hotInfo.topics.slice(0, 2).map(([n, z]) => `<span style="color:#ff9a4d">${n} ${z}</span>`).join(", ");
    C(25.2, 30.5, `<b>${hotInfo.name}</b>: only ${m[1]} articles, but far above its own normal (z ${m[2]})`,
      `rising: ${tp}: the early warning a risk team needs`);
  }
  C(30.5, T_END + 1, `A year of world news (94 M articles) · live every 15 minutes`,
    `Spark on Dataproc · Structured Streaming · MongoDB Atlas + Search · DuckDB · Claude via MongoDB MCP`);
  await ev("cap", ...cap);

  await shot();
  if (i % 30 === 0) console.log(`t=${t.toFixed(1)}s frame ${frame}`);
}
await browser.close();
console.log("done", frame, "frames");
