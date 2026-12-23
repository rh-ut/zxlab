// Rendert das Logo-SVG gross als PNG (schwarz auf weiss): die Vorlage fuer tools/ut26_assets.py.
//   node tools/ut26_logo.mjs assets/ut26/logo.svg assets/ut26/logo-3200.png 3200
import { createRequire } from 'node:module';
import { readFileSync, existsSync, readdirSync } from 'node:fs';
import { homedir } from 'node:os';
import { join } from 'node:path';
const require = createRequire(import.meta.url);      // playwright-core aus tools/node_modules
const { chromium } = require('playwright-core');
const [svgPath, out, widthArg] = process.argv.slice(2);
const cache = join(homedir(), '.cache', 'ms-playwright');
const dir = readdirSync(cache).filter((d) => d.startsWith('chromium_headless_shell-')).sort().reverse()
  .map((d) => join(cache, d, 'chrome-headless-shell-linux64', 'chrome-headless-shell')).find(existsSync);
const svg = readFileSync(svgPath, 'utf8');
const W = Number(widthArg || 3200), H = Math.round(W * 86 / 320);
const browser = await chromium.launch({ executablePath: dir });
const page = await browser.newPage({ viewport: { width: W, height: H } });
await page.setContent(`<body style="margin:0;background:#fff;color:#000"><div style="width:${W}px">${svg.replace('<svg ', '<svg style="display:block;width:100%;height:auto" ')}</div>`);
await page.screenshot({ path: out });
await browser.close();
console.log(out, W, H);
