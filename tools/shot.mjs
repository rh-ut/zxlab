#!/usr/bin/env node
// Macht einen Screenshot vom laufenden Programm im Emulator.
//
//   node tools/shot.mjs <programm> [--wait 4] [--keys "text"] [--edit "text"] [--after 1] [--out datei.png]
//                                   [--page] [--element selektor] [--hide selektor] [--query keys] [--lang en]
//
// --wait     Sekunden bis zum Screenshot (bzw. bis zur Tasteneingabe)
// --keys     Tasten, die danach im Emulator getippt werden; {Enter}, {Space} usw. in Klammern
// --edit     Text, der danach ans Ende des Editors der Seite getippt wird (Klammern wie bei --keys);
//            gespeichert wird dabei nichts
// --after    Sekunden zwischen Tasteneingabe und Screenshot
// --page     ganze Seite statt nur des Spectrum-Bilds
// --element  dieses Element der Seite (CSS-Selektor) statt des Spectrum-Bilds
// --hide     dieses Element ausblenden, etwa '#status' mit der Uhrzeit des letzten Builds
// --query    weitere Angaben fuer die Adresse der Seite, etwa keys (Tastatur aufgeklappt) oder machine=128
// --lang     Sprache der Seite (de oder en) statt der gespeicherten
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
const edit = opt('edit', '');
const element = opt('element', '');
const hide = opt('hide', '');
const query = opt('query', '');
const base = opt('url', process.env.ZXLAB_URL || 'http://127.0.0.1:8040/');
const wholePage = flag('page');
const lang = opt('lang', '');
const program = args[0];
if (!program) {
  console.error('Aufruf: node tools/shot.mjs <programm> [--wait s] [--keys text] [--edit text] [--after s] [--out datei.png] [--page] [--element selektor] [--hide selektor] [--query keys] [--lang en]');
  process.exit(2);
}
const out = opt('out', join('build', program + '.png'));

// Den Browser nehmen, den Playwright schon heruntergeladen hat (neueste Version).
// Playwright legt ihn je nach System woanders ab; PLAYWRIGHT_BROWSERS_PATH geht vor.
function browserCache() {
  if (process.env.PLAYWRIGHT_BROWSERS_PATH) return process.env.PLAYWRIGHT_BROWSERS_PATH;
  if (process.platform === 'win32') {
    return join(process.env.LOCALAPPDATA || join(homedir(), 'AppData', 'Local'), 'ms-playwright');
  }
  if (process.platform === 'darwin') return join(homedir(), 'Library', 'Caches', 'ms-playwright');
  return join(process.env.XDG_CACHE_HOME || join(homedir(), '.cache'), 'ms-playwright');
}

function findBrowser() {
  if (process.env.ZXLAB_CHROMIUM) return process.env.ZXLAB_CHROMIUM;
  const cache = browserCache();
  const number = (d) => Number(d.split('-').pop()) || 0;
  const dirs = existsSync(cache)
    ? readdirSync(cache).filter((d) => d.startsWith('chromium_headless_shell-')).sort((a, b) => number(b) - number(a))
    : [];
  const program = process.platform === 'win32' ? 'chrome-headless-shell.exe' : 'chrome-headless-shell';
  for (const d of dirs) {
    // darin ein Ordner je System: chrome-headless-shell-linux64, -win64, -mac-arm64 ...
    for (const sub of readdirSync(join(cache, d))) {
      const exe = join(cache, d, sub, program);
      if (existsSync(exe)) return exe;
    }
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
  await page.goto(base + '?autostart' + (lang ? '&lang=' + lang : '') + (query ? '&' + query : '')
    + '#' + encodeURIComponent(program));
  const canvas = page.locator('#jsspeccy canvas');
  await canvas.waitFor({ timeout: 10000 });
  await sleep(wait);
  const type = async (text, delay) => {
    for (const part of text.split(/(\{[^}]+\})/).filter(Boolean)) {
      if (part.startsWith('{')) await page.keyboard.press(part.slice(1, -1), { delay });
      else await page.keyboard.type(part, { delay });
    }
  };
  if (keys) {
    await canvas.click();
    await type(keys, 80);
    await sleep(after);
  }
  if (edit) {
    await page.locator('#editor').click();
    await page.keyboard.press('Control+End');
    await type(edit, 20);
    await sleep(after);
  }
  if (hide) await page.addStyleTag({ content: hide + ' { visibility: hidden !important; }' });
  const target = element ? page.locator(element).first() : wholePage ? page : canvas;
  await target.screenshot({ path: out });
  console.log(out);
} finally {
  await browser.close();
}
