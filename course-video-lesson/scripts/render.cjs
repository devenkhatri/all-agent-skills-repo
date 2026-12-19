// Usage: node render.cjs <lesson_dir>   Renders every video in build/manifest.json to build/ (silent) and checks layout.
const puppeteer = require("puppeteer-core");
const { spawn, execFileSync } = require("child_process");
const fs = require("fs"), path = require("path"), { pathToFileURL } = require("url");
const out = path.join(path.resolve(process.argv[2]), "build"), FPS = 30, WORKERS = 6;
const CHROME = process.env.CHROME_PATH || "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome";
const manifest = JSON.parse(fs.readFileSync(path.join(out, "manifest.json")));
const problems = [];

function frameAt(i, t, cues, countdown) {
  const secs = document.querySelectorAll("section");
  secs.forEach((s, n) => s.classList.toggle("on", n === i));
  const sec = secs[i], still = sec.classList.contains("title");
  const ease = (x) => 1 - Math.pow(1 - Math.min(1, Math.max(0, x)), 3);
  sec.style.opacity = still ? 1 : ease(t / 0.5);
  sec.style.transform = still ? "none" : `translateY(${30 * (1 - ease(t / 0.5))}px)`;
  sec.querySelectorAll(".s").forEach((el, k) => {
    const p = ease((t - cues[k]) / 0.45);
    el.style.opacity = p; el.style.transform = `translateY(${24 * (1 - p)}px)`;
  });
  if (sec.classList.contains("quiz")) {
    const [a, b] = countdown, bar = sec.querySelector(".timer");
    sec.classList.toggle("done", t >= b);
    bar.style.opacity = t >= a && t < b ? 1 : 0;
    bar.style.transform = `scaleX(${1 - Math.min(1, Math.max(0, (t - a) / (b - a)))})`;
  }
  const ring = sec.querySelector(".ring");
  if (ring) ring.style.transform = `rotate(${t * 25}deg)`;
  return !!ring;
}
// Content that runs off the frame or under the photo circle.
function overflow(i) {
  const sec = document.querySelectorAll("section")[i], stage = document.getElementById("stage").getBoundingClientRect();
  const me = document.getElementById("me"), m = getComputedStyle(me).display === "none" ? null : me.getBoundingClientRect();
  return [...sec.querySelectorAll("h1,.row,.card,.tool,.node,.turn,.opt,pre,.q,.st,.shot img,.shot p")].some((el) => {
    const r = el.getBoundingClientRect();
    return r.right > stage.right + 1 || r.bottom > stage.bottom + 1 || (m && r.right > m.left && r.left < m.right && r.bottom > m.top && r.top < m.bottom);
  });
}

async function scene(browser, job) {
  const { video, i, frames, cues, countdown } = job;
  const [width, height] = video.format === "9:16" ? [1080, 1920] : [1920, 1080];
  const page = await browser.newPage();
  await page.setViewport({ width, height });
  await page.goto(pathToFileURL(path.join(out, `${video.name}.html`)).href, { waitUntil: "load" });
  await page.addStyleTag({ content: "*{transition:none!important;animation:none!important}#stage{left:0;top:0;transform:none}" });
  const ring = await page.evaluate(frameAt, i, frames / FPS, cues, countdown);
  if (await page.evaluate(overflow, i)) problems.push(`${video.name} slide ${i + 1}: content overflows or sits under the photo`);
  const file = path.join(out, "parts", `${video.name}-${String(i).padStart(3, "0")}.mp4`);
  const ff = spawn("ffmpeg", ["-y", "-v", "error", "-f", "image2pipe", "-framerate", `${FPS}`, "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", "-threads", "2", file], { stdio: ["pipe", "inherit", "inherit"] });
  const closed = new Promise((res, rej) => ff.on("close", (c) => (c ? rej(new Error(`ffmpeg failed on ${file}`)) : res())));
  const moving = (t) => ring || t <= 0.55 || cues.some((c) => t >= c - 0.04 && t <= c + 0.5) || (countdown && t >= countdown[0] - 0.04 && t <= countdown[1] + 0.1);
  let shot;
  for (let f = 0; f < frames; f++) {
    const t = f / FPS;
    if (!shot || moving(t)) { await page.evaluate(frameAt, i, t, cues, countdown); shot = await page.screenshot({ type: "jpeg", quality: 92 }); }
    if (!ff.stdin.write(shot)) await new Promise((r) => ff.stdin.once("drain", r));
  }
  ff.stdin.end(); await closed; await page.close();
}

(async () => {
  fs.mkdirSync(path.join(out, "parts"), { recursive: true });
  const jobs = manifest.flatMap((video) => JSON.parse(fs.readFileSync(path.join(out, `timeline-${video.name}.json`))).map((s, i) => ({ video, i, ...s })));
  const queue = [...jobs].sort((a, b) => b.frames - a.frames);
  await Promise.all(Array.from({ length: WORKERS }, async () => {
    const browser = await puppeteer.launch({ executablePath: CHROME, headless: true });
    while (queue.length) await scene(browser, queue.shift());
    await browser.close();
  }));
  for (const video of manifest) {
    const list = path.join(out, "parts", `${video.name}.txt`);
    fs.writeFileSync(list, jobs.filter((j) => j.video === video).map((j) => `file '${video.name}-${String(j.i).padStart(3, "0")}.mp4'`).join("\n"));
    execFileSync("ffmpeg", ["-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", list, "-c", "copy", "-movflags", "+faststart", path.join(out, video.file)]);
    console.log("rendered", video.file);
  }
  if (problems.length) { console.error("LAYOUT PROBLEMS:\n- " + problems.join("\n- ")); process.exit(2); }
  process.exit(0); // a lingering browser handle can otherwise keep node alive
})().catch((e) => { console.error(e); process.exit(1); });
