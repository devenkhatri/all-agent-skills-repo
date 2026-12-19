// Usage: node guide.cjs <lesson_dir> [profile_dir]   chapter-guide.md -> branded chapter-guide.pdf and .docx
const puppeteer = require("puppeteer-core"), fs = require("fs"), path = require("path"), { execFileSync } = require("child_process");
const dir = path.resolve(process.argv[2]), prof = path.resolve(process.argv[3] || path.join(__dirname, "../assets/profiles/dhimahi"));
const P = JSON.parse(fs.readFileSync(path.join(prof, "profile.json"))), L = JSON.parse(fs.readFileSync(path.join(dir, "lesson.json")));
const uri = (f) => `data:${f.endsWith(".svg") ? "image/svg+xml" : f.endsWith(".png") ? "image/png" : "image/jpeg"};base64,${fs.readFileSync(path.join(prof, f)).toString("base64")}`;
const logo = uri(P.logo), photo = uri(P.photo), brand = P.brand_color, md = path.join(dir, "chapter-guide.md");
for (const [, src] of fs.readFileSync(md, "utf8").matchAll(/!\[[^\]]*\]\(([^)\s]+)/g))
  if (!/^shots\/[^/]+$/.test(src)) { console.error(`chapter-guide.md: image ${src} must be in shots/`); process.exit(1); }
const social = P.socials.map(([n, u]) => `<a href="${u}">${n}: ${P.handle}</a>`).join("<br>");
const [toc, content] = execFileSync("pandoc", [md, "-f", "markdown+hard_line_breaks", "-t", "html", "--toc", "--toc-depth=1", "-s", "--embed-resources", "--resource-path", dir, "--template", path.join(__dirname, "../assets/body.html")]).toString().split("<!--split-->");
const themeFile = path.join(dir, "theme.json"), T = fs.existsSync(themeFile) ? JSON.parse(fs.readFileSync(themeFile)) : null;
// navy keeps the profile's brand colour; other themes colour the guide to match the slides
const themed = T && T.name !== "navy";
const css = fs.readFileSync(path.join(__dirname, "../assets/guide.css"), "utf8").replaceAll("#215b6f", themed ? T.doc : brand).replaceAll("#7cc0ba", themed ? T.doc_light : "#7cc0ba");
const heading = `${L.course.code || L.course.name} Lesson ${L.lesson.id}`;
const html = `<!DOCTYPE html><html><head><meta charset="utf-8"><title>${heading}: ${L.lesson.title}</title><style>${css}</style></head><body>
<div class="cover"><img class="logo" src="${logo}"><div class="co">${P.company}</div><div>${P.website}</div><h1>${heading}<br>${L.lesson.title}</h1>
<div class="sub">${L.course.name}<br>Detailed chapter guide with build demo prompts</div><img class="photo" src="${photo}"><div class="handle">${P.handle}</div><div>${social}</div></div>
<div class="toc"><h1>Contents</h1>${toc}</div>${content}
<div class="sign"><img src="${photo}"><div><b>Connect with me</b><br>${social}<br><a href="https://${P.website}">${P.website}</a></div></div></body></html>`;
const small = "font-size:8px;width:100%;padding:0 16mm;display:flex;justify-content:space-between;align-items:center;color:#57707a;font-family:Helvetica";
(async () => {
  const browser = await puppeteer.launch({ executablePath: process.env.CHROME_PATH || "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", headless: true });
  const page = await browser.newPage();
  await page.setContent(html, { waitUntil: "load" });
  await page.pdf({ path: path.join(dir, "chapter-guide.pdf"), format: "A4", printBackground: true, displayHeaderFooter: true, margin: { top: "18mm", bottom: "18mm", left: "16mm", right: "16mm" },
    headerTemplate: `<div style="${small}"><span><img src="${logo}" style="height:14px;vertical-align:middle"> ${P.website}</span><span>${heading}</span></div>`,
    footerTemplate: `<div style="${small}"><span>${P.socials.map((s) => s[0]).join(", ")}: ${P.handle}</span><span>Page <span class="pageNumber"></span> of <span class="totalPages"></span></span></div>` });
  await browser.close();
  execFileSync("pandoc", [md, "-f", "markdown+hard_line_breaks", "--metadata", `title=${heading}: ${L.lesson.title}`, "--metadata", `subtitle=${P.website} | ${P.handle}`, "--resource-path", dir, "-o", path.join(dir, "chapter-guide.docx")]);
  console.log("guide written"); process.exit(0);
})().catch((e) => { console.error(e); process.exit(1); });
