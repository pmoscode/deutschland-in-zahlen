// Smoke-Test: öffnet die Seite in Chromium, klickt sich durch Länder, Kreise, Gemeinden, alle Reiter,
// den Vergleich und alle Kartenkennzahlen und bricht ab bei JS-Fehlern, fehlgeschlagenen Requests
// oder "undefined"/"NaN"/"null" im sichtbaren Text.
//   cd tools && npm install && npx playwright install chromium && node smoke.mjs
import { chromium } from 'playwright';
import { createServer } from 'node:http';
import { readFile } from 'node:fs/promises';
import { extname, join, normalize, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');
const TYPES = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript', '.json': 'application/json', '.png': 'image/png', '.jpg': 'image/jpeg', '.svg': 'image/svg+xml' };
const server = createServer(async (req, res) => {
  const path = normalize(decodeURIComponent(new URL(req.url, 'http://x').pathname)).replace(/^(\.\.[/\\])+/, '');
  const file = join(ROOT, path === '/' || path === '\\' ? 'index.html' : path);
  try { const body = await readFile(file); res.writeHead(200, { 'content-type': TYPES[extname(file)] || 'application/octet-stream' }); res.end(body); }
  catch { res.writeHead(404); res.end(); }
}).listen(0);
const base = `http://localhost:${server.address().port}/`;

const problems = [];
const browser = await chromium.launch();
const page = await browser.newPage({ viewport: { width: 1400, height: 900 } });
page.on('pageerror', e => problems.push('JS-Fehler: ' + e.message));
page.on('console', m => { if (m.type() === 'error') problems.push('Konsole: ' + m.text()); });
page.on('response', r => { if (r.status() >= 400) problems.push(`HTTP ${r.status()}: ${r.url().replace(base, '')}`); });

const BAD = /\b(undefined|NaN|null)\b|\[object Object\]/;
async function checkPanel(where) {
  const txt = await page.locator('#ph').innerText() + '\n' + await page.locator('#pb').innerText();
  const m = txt.match(new RegExp('.{0,40}' + BAD.source + '.{0,20}'));
  if (m) problems.push(`${where}: „${m[0].replace(/\s+/g, ' ')}“`);
}
async function open(hash) {
  await page.evaluate(h => { location.hash = h; }, hash);
  await page.waitForFunction(() => !/Lade /.test(document.querySelector('#pb')?.innerText + document.querySelector('#ph')?.innerText), null, { timeout: 15000 })
    .catch(() => problems.push(`#${hash}: lädt nicht fertig`));
  await page.waitForTimeout(150);
}

await page.goto(base);
await page.waitForSelector('#svg path', { timeout: 20000 });

// Gebiete: Bund, alle Länder, je Land ein paar Kreise, einige Gemeinden, Vergleich
const ids = await page.evaluate(() => {
  const D = window.DATA;
  const k = Object.keys(D.kreise);
  const pick = [...new Set(Object.keys(D.laender).map(l => k.find(x => x.startsWith(l))))];
  return { laender: Object.keys(D.laender), kreise: [...pick, '09162', '11000', '02000', '03159', '05334', '13075', '16077'] };
});
const targets = ['', ...ids.laender.map(l => 'l-' + l), ...ids.kreise.map(k => 'k-' + k), 'g-09184149', 'g-03159016', 'g-14522180', 'v-k-09162,k-02000,l-14'];
for (const h of targets) {
  await open(h);
  const tabs = await page.locator('#tabs button').evaluateAll(b => b.map(x => x.dataset.t));
  if (!tabs.length) { await checkPanel('#' + h); continue; }
  for (const t of tabs) { await page.click(`#tabs [data-t="${t}"]`); await checkPanel(`#${h} / ${t}`); }
}

// Alle Kartenkennzahlen auf Länder-, Kreis- und Gemeindeebene
for (const h of ['', 'l-09', 'k-09184']) {
  await open(h);
  const metrics = await page.locator('#metric option:not([disabled])').evaluateAll(o => o.map(x => x.value));
  for (const m of metrics) {
    await page.selectOption('#metric', m);
    const leg = await page.locator('#legend').innerText();
    if (BAD.test(leg)) problems.push(`Legende ${m} bei #${h}: ${leg.replace(/\s+/g, ' ').slice(0, 80)}`);
  }
}

// Einstiegsseite leitet zur Karte weiter; Teilen-Knopf
await page.goto(base + 'r/k-09162.html');
await page.waitForFunction(() => location.hash === '#k-09162' && /München/.test(document.querySelector('#ph h2')?.textContent || ''), null, { timeout: 15000 })
  .catch(() => problems.push('r/k-09162.html leitet nicht zu München weiter'));
if (!/München/.test(await page.title())) problems.push('Seitentitel folgt dem Gebiet nicht: ' + await page.title());
await page.click('[data-share]').catch(e => problems.push('Teilen-Knopf: ' + e.message.split('\n')[0]));

// Druckansicht (Dialog abgeschaltet): alle Reiter untereinander, ohne undefined/NaN
await open('k-09162');
await page.evaluate(() => { window.print = () => {}; });
await page.click('[data-print]');
const nTabs = await page.locator('.ptab').count();
if (nTabs < 6) problems.push('Druckansicht zeigt nur ' + nTabs + ' Reiter');
await checkPanel('Druckansicht k-09162');
await page.evaluate(() => dispatchEvent(new Event('afterprint')));

// Tooltip und CSV-Export
await open('');
await page.hover('#gL path[data-l="09"]', { timeout: 5000 }).catch(e => problems.push('Hover: ' + e.message.split('\n')[0]));
if (!(await page.locator('#tip').innerText()).trim()) problems.push('Tooltip bleibt leer');
const dl = page.waitForEvent('download', { timeout: 5000 }).catch(() => null);
await page.click('#mapcsv');
const file = await dl;
if (!file) problems.push('CSV-Download startet nicht');
else { const t = await readFile(await file.path(), 'utf8'); if (t.split('\n').length < 17) problems.push('CSV der Länder unvollständig'); }

await browser.close(); server.close();
const uniq = [...new Set(problems)];
if (uniq.length) { console.error(`${uniq.length} Problem(e):\n- ` + uniq.slice(0, 60).join('\n- ')); process.exit(1); }
console.log(`Smoke-Test bestanden: ${targets.length} Gebiete, alle Reiter und Kartenkennzahlen geprüft.`);
