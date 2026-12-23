#!/usr/bin/env node
// Macht einen Screenshot vom laufenden Programm im Emulator.
//
//   node tools/shot.mjs <programm> [--wait 4] [--keys "text"] [--after 1] [--out datei.png] [--page] [--lang en]
//
// --wait   Sekunden bis zum Screenshot (bzw. bis zur Tasteneingabe)
// --keys   Tasten, die danach getippt werden; {Enter}, {Space} usw. in Klammern
// --after  Sekunden zwischen Tasteneingabe und Screenshot
// --page   ganze Seite statt nur des Spectrum-Bilds
// --lang   Sprache der Seite (de oder en) statt der des Browsers
import { chromium } from 'playwright-core';
import { existsSync, readdirSync } from 'node:fs';
import { homedir } from 'node:os';
import { join } from 'node:path';

const args = process.argv.slice(2);
const opt = (name, fallback) => {
  const i = args.indexOf('--' + name);
  return i >= 0 ? args.splice(i, 2)[1] : fallback;
};
const flag = (name) => {
  const i = args.indexOf('--' + name);
  if (i >= 0) args.splice(i, 1);
  return i >= 0;
};
const wait = Number(opt('wait', 4));
const after = Number(opt('after', 1));
const keys = opt('keys', '');
const base = opt('url', process.env.ZXLAB_URL || 'http://127.0.0.1:8040/');
const wholePage = flag('page');
const lang = opt('lang', '');
const program = args[0];
if (!program) {
  console.error('Aufruf: node tools/shot.mjs <programm> [--wait s] [--keys text] [--after s] [--out datei.png] [--page]');
  process.exit(2);
}
const out = opt('out', join('build', program + '.png'));

// Den Browser nehmen, den Playwright schon heruntergeladen hat (neueste Version).
function findBrowser() {
  if (process.env.ZXLAB_CHROMIUM) return process.env.ZXLAB_CHROMIUM;
  const cache = join(homedir(), '.cache', 'ms-playwright');
  const dirs = existsSync(cache)
    ? readdirSync(cache).filter((d) => d.startsWith('chromium_headless_shell-')).sort().reverse()
    : [];
  for (const d of dirs) {
    const exe = join(cache, d, 'chrome-headless-shell-linux64', 'chrome-headless-shell');
    if (existsSync(exe)) return exe;
  }
  throw new Error('Kein Chromium unter ' + cache + ' gefunden (ZXLAB_CHROMIUM setzen).');
}

const sleep = (s) => new Promise((r) => setTimeout(r, s * 1000));
const browser = await chromium.launch({ executablePath: findBrowser() });
try {
  const page = await browser.newPage({ viewport: { width: 1280, height: 800 } });
  page.on('pageerror', (e) => console.error('Seitenfehler:', e.message));
  page.on('console', (m) => { if (m.type() === 'error') console.error('Konsole:', m.text()); });
  page.on('dialog', (d) => { console.error('Dialog:', d.message()); d.dismiss(); });
  await page.goto(base + '?autostart' + (lang ? '&lang=' + lang : '') + '#' + encodeURIComponent(program));
  const canvas = page.locator('#jsspeccy canvas');
  await canvas.waitFor({ timeout: 10000 });
  await sleep(wait);
  if (keys) {
    await canvas.click();
    for (const part of keys.split(/(\{[^}]+\})/).filter(Boolean)) {
      if (part.startsWith('{')) await page.keyboard.press(part.slice(1, -1), { delay: 80 });
      else await page.keyboard.type(part, { delay: 80 });
    }
    await sleep(after);
  }
  await (wholePage ? page : canvas).screenshot({ path: out });
  console.log(out);
} finally {
  await browser.close();
}
