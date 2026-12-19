// Usage: node shoot.cjs <url> <out.png> [css-selector]   Screenshot of a public page, or of one element on it.
const puppeteer = require("puppeteer-core");
const [url, out, selector] = process.argv.slice(2);
(async () => {
  const browser = await puppeteer.launch({ executablePath: process.env.CHROME_PATH || "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", headless: true });
  const page = await browser.newPage(); // fresh profile: no sign-ins, no personal data
  await page.setViewport({ width: 1280, height: 720, deviceScaleFactor: 2 });
  await page.goto(url, { waitUntil: "networkidle2", timeout: 45000 });
  // Hide cookie banners and floating bars so they do not cover the content. Nothing is clicked or accepted.
  await page.evaluate(() => { for (const el of document.querySelectorAll("body *")) if (["fixed", "sticky"].includes(getComputedStyle(el).position)) el.style.visibility = "hidden"; });
  const target = selector ? await page.waitForSelector(selector, { timeout: 10000 }) : page;
  await target.screenshot({ path: out });
  await browser.close(); console.log("saved", out);
})().catch((e) => { console.error(e.message); process.exit(1); });
