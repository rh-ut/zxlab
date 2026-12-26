#!/usr/bin/env node
// Syntaxpruefung fuer BASIC-Quellen, dieselbe wie in der Mini-IDE.
//
//   node tools/bascheck.mjs datei.bas [...]     Fehler anzeigen, Exit 1 bei Fehlern
//   node tools/bascheck.mjs --lines             je Zeile von stdin ein JSON-Urteil (fuer die Tests)
//   ZXLAB_LANG=de node tools/bascheck.mjs ...   Meldungen deutsch statt englisch
import { readFileSync } from 'node:fs';
import { checkLine, checkProgram, compactBytes, setLanguage } from '../web/basic.mjs';

setLanguage(process.env.ZXLAB_LANG);      // 'de' fuer deutsche Meldungen, sonst englisch

const args = process.argv.slice(2);
if (args[0] === '--lines') {
  const out = [];
  for (const text of readFileSync(0, 'latin1').split('\n')) {
    if (text === '') continue;
    const r = checkLine(text);
    out.push(JSON.stringify({ ok: r.ok, pos: r.pos ?? null, incomplete: r.incomplete ?? false,
      message: r.message ?? null, romQuirk: r.romQuirk ?? false, bytes: compactBytes(text) }));
  }
  process.stdout.write(out.join('\n') + '\n');
} else {
  let bad = 0;
  for (const file of args) {
    for (const r of checkProgram(readFileSync(file, 'utf8').replace(/\r\n?/g, '\n'))) {
      if (r.ok) continue;
      bad++;
      console.error(`${file}:${r.index + 1}:${r.pos + 1}: ${r.message}`);
      console.error('  ' + r.text);
      console.error('  ' + ' '.repeat(r.pos) + '^');
    }
  }
  process.exit(bad ? 1 : 0);
}
