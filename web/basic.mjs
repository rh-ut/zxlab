// Sinclair BASIC (48K) fuer die Mini-IDE: Zeilen so zerlegen, wie zmakebas es
// tut, und so pruefen, wie das ROM es beim Druck auf ENTER tut.
//
// Zwei Vorbilder, an die sich dieser Code haelt:
//   - vendor/zmakebas/zmakebas.c  (welcher Text wird zu welchem Token)
//   - die Syntaxtabellen und SCANNING im 48K-ROM (was ist eine gueltige Zeile)
// tests/difftest.py vergleicht das Ergebnis mit dem echten ROM.

// ---------------------------------------------------------------- Sprache

// Meldungen gibt es deutsch und englisch. T(de, en) waehlt beim Aufruf, die
// Sprache laesst sich also jederzeit umstellen.
let language = 'en';
export function setLanguage(lang) { language = lang === 'de' ? 'de' : 'en'; }
const T = (de, en) => (language === 'en' ? en : de);

// ---------------------------------------------------------------- Tokens

// Reihenfolge wie in zmakebas: in dieser Reihenfolge wird ersetzt.
const TOKEN_TABLE = [
  [255, 'copy'], [254, 'return'], [253, 'clear'], [252, 'draw'], [251, 'cls'], [250, 'if'],
  [249, 'randomize', 'randomise'], [248, 'save'], [247, 'run'], [246, 'plot'], [245, 'print'],
  [244, 'poke'], [243, 'next'], [242, 'pause'], [241, 'let'], [240, 'list'], [239, 'load'],
  [238, 'input'], [237, 'go sub', 'gosub'], [236, 'go to', 'goto'], [235, 'for'], [234, 'rem'],
  [233, 'dim'], [232, 'continue'], [231, 'border'], [230, 'new'], [229, 'restore'], [228, 'data'],
  [227, 'read'], [226, 'stop'], [225, 'llist'], [224, 'lprint'], [223, 'out'], [222, 'over'],
  [221, 'inverse'], [220, 'bright'], [219, 'flash'], [218, 'paper'], [217, 'ink'], [216, 'circle'],
  [215, 'beep'], [214, 'verify'], [213, 'merge'], [212, 'close #', 'close#'], [211, 'open #', 'open#'],
  [210, 'erase'], [209, 'move'], [208, 'format'], [207, 'cat'], [206, 'def fn', 'deffn'],
  [205, 'step'], [204, 'to'], [203, 'then'], [202, 'line'], [201, '<>'], [200, '>='], [199, '<='],
  [198, 'and'], [197, 'or'], [196, 'bin'], [195, 'not'], [194, 'chr$'], [193, 'str$'], [192, 'usr'],
  [191, 'in'], [190, 'peek'], [189, 'abs'], [188, 'sgn'], [187, 'sqr'], [186, 'int'], [185, 'exp'],
  [184, 'ln'], [183, 'atn'], [182, 'acs'], [181, 'asn'], [180, 'tan'], [179, 'cos'], [178, 'sin'],
  [177, 'len'], [174, 'val$'], [175, 'code'], [176, 'val'], [173, 'tab'], [172, 'at'], [171, 'attr'],
  [170, 'screen$'], [169, 'point'], [168, 'fn'], [167, 'pi'], [166, 'inkey$'], [165, 'rnd'],
  [164, 'play'], [163, 'spectrum'],   // nur 128K; zmakebas ersetzt sie trotzdem
];

export const WORD = {};          // Code -> Schreibweise, z. B. 236 -> "GO TO"
for (const [code, word] of TOKEN_TABLE) WORD[code] = word.toUpperCase();

const K = {
  RND: 165, INKEYS: 166, PI: 167, FN: 168, POINT: 169, SCREENS: 170, ATTR: 171, AT: 172, TAB: 173,
  VALS: 174, CODE: 175, VAL: 176, LEN: 177, SIN: 178, IN: 191, USR: 192, STRS: 193, CHRS: 194,
  NOT: 195, BIN: 196, OR: 197, AND: 198, LE: 199, GE: 200, NE: 201, LINE: 202, THEN: 203, TO: 204,
  STEP: 205, DEFFN: 206, CAT: 207, FORMAT: 208, MOVE: 209, ERASE: 210, OPEN: 211, CLOSE: 212,
  MERGE: 213, VERIFY: 214, BEEP: 215, CIRCLE: 216, INK: 217, OVER: 222, OUT: 223, LPRINT: 224,
  LLIST: 225, STOP: 226, READ: 227, DATA: 228, RESTORE: 229, NEW: 230, BORDER: 231, CONTINUE: 232,
  DIM: 233, REM: 234, FOR: 235, GOTO: 236, GOSUB: 237, INPUT: 238, LOAD: 239, LIST: 240, LET: 241,
  PAUSE: 242, NEXT: 243, POKE: 244, PRINT: 245, PLOT: 246, RUN: 247, SAVE: 248, RANDOMIZE: 249,
  IF: 250, CLS: 251, DRAW: 252, CLEAR: 253, RETURN: 254, COPY: 255,
};

const COMMANDS = [];
for (let c = K.DEFFN; c <= 255; c++) COMMANDS.push(c);
// Womit ein Wert anfangen kann (SCANNING)
const OPERAND_KEYWORDS = [K.FN, K.RND, K.PI, K.INKEYS, K.BIN, K.SCREENS, K.ATTR, K.POINT, K.VALS, K.NOT];
for (let c = K.CODE; c <= K.CHRS; c++) OPERAND_KEYWORDS.push(c);

const FILL = -1;      // von einem Token ueberdeckte Zeichen
const TOK = 1000;     // Token im Zeichenfeld: TOK + Code

const isAlpha = (c) => (c >= 65 && c <= 90) || (c >= 97 && c <= 122);
const isDigit = (c) => c >= 48 && c <= 57;
const lower = (c) => (c >= 65 && c <= 90 ? c + 32 : c);

function findSeq(arr, word, from, limit) {
  const n = word.length;
  outer: for (let p = from; p + n <= limit; p++) {
    for (let k = 0; k < n; k++) if (arr[p + k] !== word.charCodeAt(k)) continue outer;
    return p;
  }
  return -1;
}

const BLOCK_CHARS = " '.:";
const BLOCKS = ['  ', " '", "' ", "''", ' .', ' :', "'.", "':", '. ', ".'", ': ', ":'", '..', '.:', ':.', '::'];

// ------------------------------------------------------- Zeile zerlegen

// Zerlegt eine Quellzeile. Ergebnis:
//   {kind:'blank'}                           leere Zeile oder #-Kommentar
//   {kind:'error', pos, end, message}        schon die Zeilennummer stimmt nicht
//   {kind:'line', number, numStart, numEnd, items, spans, end, error}
// items: die Zeile ohne Leerzeichen, wie sie auf dem Spectrum ankommt:
//   {t:'k', code, pos, end}                  Token
//   {t:'c', ch, pos, end, esc}               Zeichen (esc: aus einer \-Folge)
// spans: Textstellen der Schluesselwoerter, error: erster Fehler beim Zerlegen.
export function scanLine(text) {
  if (text === '' || text[0] === '#') return { kind: 'blank' };
  if (/^\s*$/.test(text)) return { kind: 'blank' };
  let i = 0;
  while (i < text.length && /\s/.test(text[i])) i++;
  const numStart = i;
  while (i < text.length && isDigit(text.charCodeAt(i))) i++;
  if (i === numStart) {
    return { kind: 'error', pos: numStart, end: text.length, definite: true,
      message: T('Jede Zeile beginnt mit einer Zeilennummer (1 bis 9999).', 'Every line starts with a line number (1 to 9999).') };
  }
  const number = Number(text.slice(numStart, i));
  const numEnd = i;
  if (number < 1 || number > 9999) {
    return { kind: 'error', pos: numStart, end: numEnd, definite: true,
      message: T('Zeilennummern gehen von 1 bis 9999.', 'Line numbers run from 1 to 9999.') };
  }
  while (i < text.length && /\s/.test(text[i])) i++;
  const base = i;                       // hier beginnt der Zeileninhalt
  const n = text.length - base;
  const raw = new Array(n), lc = new Array(n);
  let inq = false, error = null;
  const setError = (pos, end, message) => {
    if (!error) error = { pos: base + pos, end: base + end, message, definite: true };
  };
  for (let k = 0; k < n; k++) {
    const c = text.charCodeAt(base + k);
    if (c === 34) inq = !inq;
    raw[k] = c;
    lc[k] = inq && c !== 34 ? 32 : lower(c);
    if (c !== 9 && (c < 32 || c > 126)) {
      setError(k, k + 1, T('Das Zeichen „' + text[base + k] + '“ gibt es auf dem Spectrum nicht. ' +
        'Umlaute bitte als ae, oe, ue schreiben.',
        'The Spectrum has no character “' + text[base + k] + '”. Only plain ASCII works here.'));
    }
  }

  const spans = [];                     // {start, end, code} im Quelltext
  const spanAt = new Map();             // Position des Tokens -> Textstelle
  let limit = n;
  // REM zuerst: dahinter wird nichts mehr als Schluesselwort gelesen.
  const r = findSeq(lc, 'rem', 0, n);
  if (r >= 0 && !isAlpha(r > 0 ? lc[r - 1] : 0) && !isAlpha(r + 3 < n ? lc[r + 3] : 0)) {
    limit = r;
    raw[r] = TOK + K.REM;
    raw[r + 1] = raw[r + 2] = FILL;
    if (lc[r + 3] === 32) raw[r + 3] = FILL;
    spanAt.set(r, { start: base + r, end: base + r + 3, code: K.REM });
  }
  for (const [code, ...words] of TOKEN_TABLE) {
    for (const word of words) {
      const len = word.length;
      let p = 0;
      while ((p = findSeq(lc, word, p, limit)) !== -1) {
        const prev = p > 0 ? lc[p - 1] : 0, next = p + len < limit ? lc[p + len] : 0;
        if (word[0] === '<' || word[1] === '=' || (!isAlpha(prev) && !isAlpha(next))) {
          raw[p] = lc[p] = TOK + code;
          let f = 1;
          for (; f < len; f++) raw[p + f] = lc[p + f] = FILL;
          while (raw[p + f] === 32) raw[p + f++] = FILL;
          let at = p;
          if (code === K.BIN) {          // BIN muss direkt vor seiner Zahl stehen
            raw[p] = lc[p] = FILL;
            at = p + f - 1;
            raw[at] = lc[at] = TOK + code;
          }
          spanAt.set(at, { start: base + p, end: base + p + len, code });
        }
        p += len;
      }
    }
  }

  // Leerzeichen entfernen, \-Folgen aufloesen
  const items = [];
  let inrem = false;
  inq = false;
  for (let k = 0; k < n;) {
    const v = raw[k];
    if (v === 34) inq = !inq;
    if (v === FILL || v === 9 || (!inq && !inrem && v === 32)) { k++; continue; }
    if (v >= TOK) {
      const span = spanAt.get(k);
      spans.push(span);
      if (v - TOK === K.REM) inrem = true;
      items.push({ t: 'k', code: v - TOK, pos: span.start, end: span.end });
      k++;
      continue;
    }
    if (v === 92) {                      // Backslash
      const a = raw[k + 1];
      let byte = null, len = 2;
      if (a === undefined) {
        setError(k, k + 1, T('Ein \\ am Zeilenende (Fortsetzungszeile) wird hier nicht unterstützt.', 'A \\ at the end of a line (line continuation) is not supported here.'));
        byte = 92; len = 1;
      } else if (isAlpha(a) && lower(a) <= 117) {
        byte = 144 + lower(a) - 97;      // \a bis \u: selbstdefinierte Zeichen
      } else if (a === 92) byte = 92;
      else if (a === 64) byte = 64;
      else if (a === 42) byte = 127;     // \* ist das Copyright-Zeichen
      else if (a < 128 && BLOCK_CHARS.includes(String.fromCharCode(a))) {
        const pair = String.fromCharCode(a) + (raw[k + 2] < 128 && raw[k + 2] > 0 ? String.fromCharCode(raw[k + 2]) : '?');
        const idx = BLOCKS.indexOf(pair);
        if (idx < 0) setError(k, k + 2, T('Ungültige Blockgrafik: nach \\ zwei Zeichen aus Leerzeichen, \' . :', 'Invalid block graphic: after \\ come two characters out of space, \' . :'));
        byte = 128 + Math.max(idx, 0);
        len = 3;
      } else if (a === 123) {            // \{65}: Zeichencode direkt
        let close = k + 2;
        while (close < n && raw[close] !== 125) close++;
        const body = text.slice(base + k + 2, base + close);
        if (close >= n) {
          setError(k, n, T('Bei \\{ fehlt die schließende Klammer }.', 'The closing brace } is missing after \\{.'));
          len = n - k;
        } else {
          len = close + 1 - k;
          if (!/^\s*(0[xX][0-9a-fA-F]+|[0-9]+)\s*$/.test(body) || Number(body) > 255) {
            setError(k, close + 1, T('In \\{ } muss ein Zeichencode von 0 bis 255 stehen.', '\\{ } must contain a character code from 0 to 255.'));
          }
        }
        byte = Number(body) & 255 || 0;
      } else {
        setError(k, k + 2, T('Die Folge \\' + text[base + k + 1] + ' kennt der Konverter nicht.',
          'The converter does not know the sequence \\' + text[base + k + 1] + '.'));
        byte = a > 0 && a < 256 ? a : 63;
      }
      if (!inq && !inrem) setError(k, k + len, T('Sonderzeichen mit \\ sind nur in Texten ("...") und nach REM erlaubt.', 'Special characters with \\ are only allowed in strings ("...") and after REM.'));
      items.push({ t: 'c', ch: byte, pos: base + k, end: base + k + len, esc: true });
      k += len;
      continue;
    }
    items.push({ t: 'c', ch: v, pos: base + k, end: base + k + 1 });
    k++;
  }
  return { kind: 'line', number, numStart, numEnd, items, spans, end: text.length, error };
}

// Die Bytes der Zeile, wie zmakebas sie schreibt, ohne die versteckten Zahlen.
export function compactBytes(text) {
  const scan = scanLine(text);
  if (scan.kind !== 'line') return null;
  return scan.items.map((it) => (it.t === 'k' ? it.code : it.ch));
}

// ------------------------------------------------- Woerter fuer den Parser

// Macht aus den Zeichen Zahlen, Namen und Texte, so wie das ROM sie liest.
function lex(scan) {
  const items = scan.items, out = [];
  const bad = (pos, end, message, definite = true) => out.push({ k: 'bad', pos, end, message, definite });
  const plain = (j) => (j < items.length && items[j].t === 'c' && !items[j].esc ? items[j].ch : -1);
  const joined = (from, to) => {        // lagen die Zeichen im Quelltext nebeneinander?
    for (let j = from; j + 1 < to; j++) if (items[j + 1].pos !== items[j].end) return false;
    return true;
  };
  let i = 0;
  while (i < items.length) {
    const it = items[i];
    if (it.t === 'k') {
      if (it.code === K.REM) { out.push({ k: 'kw', code: K.REM, pos: it.pos, end: scan.end }); break; }
      if (it.code === K.BIN) {
        let j = i + 1;
        while (plain(j) === 48 || plain(j) === 49) j++;
        const digits = j - i - 1;
        if (digits === 0) bad(it.pos, it.end, T('Nach BIN müssen Binärziffern (0 und 1) stehen.', 'BIN must be followed by binary digits (0 and 1).'), false);
        else if (digits > 16) bad(it.pos, items[j - 1].end, T('BIN nimmt höchstens 16 Ziffern.', 'BIN takes 16 digits at most.'));
        else if (!joined(i + 1, j)) bad(it.pos, items[j - 1].end, T('In einer Zahl dürfen keine Leerzeichen stehen.', 'A number must not contain spaces.'));
        else out.push({ k: 'num', pos: it.pos, end: items[j - 1].end });
        i = j;
        continue;
      }
      out.push({ k: 'kw', code: it.code, pos: it.pos, end: it.end });
      i++;
      continue;
    }
    const c = it.esc ? -1 : it.ch;
    if (c === 34) {                      // Text in Anfuehrungszeichen, "" steht fuer "
      let j = i + 1, closed = false;
      while (j < items.length) {
        if (plain(j) === 34) {
          if (plain(j + 1) === 34) { j += 2; continue; }
          closed = true;
          break;
        }
        j++;
      }
      if (!closed) { bad(scan.end, scan.end, T('Das schließende Anführungszeichen fehlt.', 'The closing quote is missing.'), false); break; }
      out.push({ k: 'str', pos: it.pos, end: items[j].end });
      i = j + 1;
      continue;
    }
    if (isDigit(c) || c === 46) {        // Zahl: Ziffern, Punkt, E-Schreibweise
      let j = i, problem = null;
      if (c === 46) {
        j++;
        if (!isDigit(plain(j))) problem = T('Nach dem Punkt muss eine Ziffer stehen.', 'A digit must follow the decimal point.');
      }
      while (isDigit(plain(j))) j++;
      if (c !== 46 && plain(j) === 46) { j++; while (isDigit(plain(j))) j++; }
      let exponent = 0;
      if (!problem && (plain(j) === 69 || plain(j) === 101)) {
        j++;
        if (plain(j) === 43 || plain(j) === 45) j++;
        if (!isDigit(plain(j))) problem = T('Nach dem E muss der Exponent stehen, zum Beispiel 1E5.', 'The exponent must follow the E, for example 1E5.');
        while (isDigit(plain(j))) { exponent = Math.min(exponent * 10 + plain(j) - 48, 1000); j++; }
      }
      const end = items[j - 1].end;
      if (!problem && exponent > 127) bad(it.pos, end, T('Der Exponent darf höchstens 127 sein.', 'The exponent must not exceed 127.'));
      else if (problem) {
        const here = j < items.length ? items[j].pos : scan.end;
        bad(here, j < items.length ? items[j].end : scan.end, problem, j < items.length);
      } else if (!joined(i, j)) bad(it.pos, end, T('In einer Zahl dürfen keine Leerzeichen stehen.', 'A number must not contain spaces.'));
      else {
        const value = Number(String.fromCharCode(...items.slice(i, j).map((x) => x.ch)));
        if (!(value < 2 ** 127)) bad(it.pos, end, T('Die Zahl ist zu groß für den Spectrum.', 'The number is too large for the Spectrum.'));
        else if (value !== 0 && value < 2 ** -129) bad(it.pos, end, T('Die Zahl ist zu klein für den Spectrum.', 'The number is too small for the Spectrum.'));
        else out.push({ k: 'num', pos: it.pos, end });
      }
      i = j;
      continue;
    }
    if (isAlpha(c)) {
      let j = i + 1;
      while (isAlpha(plain(j)) || isDigit(plain(j))) j++;
      const name = String.fromCharCode(...items.slice(i, j).map((x) => lower(x.ch)));
      out.push({ k: 'id', name, pos: it.pos, end: items[j - 1].end });
      i = j;
      continue;
    }
    out.push({ k: 'ch', ch: it.esc ? '\u0000' : String.fromCharCode(c), pos: it.pos, end: it.end });
    i++;
  }
  out.push({ k: 'eol', pos: scan.end, end: scan.end });
  return out;
}

// ------------------------------------------------------------- Pruefung

class SyntaxError_ {
  constructor(pos, end, message, definite) {
    this.pos = pos; this.end = end; this.message = message; this.definite = definite;
    this.romQuirk = false;
  }
}

const COMPARE = new Set(['=', '<', '>']);

class Parser {
  constructor(toks) {
    this.toks = toks;
    this.i = 0;
    this.notes = new Map();             // Token-Index -> was haette hier stehen duerfen
  }

  cur() { return this.toks[this.i]; }
  note(what) {
    let set = this.notes.get(this.i);
    if (!set) this.notes.set(this.i, set = new Set());
    set.add(what);
  }
  isKw(code) { this.note(code); const t = this.cur(); return t.k === 'kw' && t.code === code; }
  eatKw(code) { if (this.isKw(code)) { this.i++; return true; } return false; }
  isCh(ch) { this.note(ch); const t = this.cur(); return t.k === 'ch' && t.ch === ch; }
  eatCh(ch) { if (this.isCh(ch)) { this.i++; return true; } return false; }
  atEol() { return this.cur().k === 'eol'; }
  stmtEnd() { return this.atEol() || this.isCh(':'); }

  // definite: weitertippen hilft nicht. Sonst gilt ein Fehler am Zeilenende
  // als "noch nicht fertig".
  fail(message, definite = false, from = null) {
    const t = this.cur();
    if (t.k === 'bad') throw new SyntaxError_(t.pos, t.end, t.message, t.definite);
    let msg = message;
    if (t.k === 'kw' && this.notes.get(this.i)?.has('name')) {
      msg += ' ' + WORD[t.code] + T(' ist ein Schlüsselwort und kann kein Variablenname sein.',
        ' is a keyword and cannot be a variable name.');
    }
    const start = from === null ? t.pos : from;
    const end = from === null ? Math.max(t.end, t.pos) : Math.max(this.toks[this.i - 1]?.end ?? t.pos, start);
    const error = new SyntaxError_(start, end, msg, definite || t.k !== 'eol');
    // Das ROM liest "(" hinter einem langen Variablennamen als Rechenzeichen
    // (ein Fehler im ROM). Wir nicht; die Tests muessen das wissen.
    const before = this.toks[this.i - 1];
    error.romQuirk = t.k === 'ch' && t.ch === '(' && before?.k === 'id' && before.name.length > 1;
    throw error;
  }
  needCh(ch) { if (!this.eatCh(ch)) this.fail(T('Hier wird „' + ch + '“ erwartet.', 'Expected “' + ch + '” here.')); }
  needKw(code) { if (!this.eatKw(code)) this.fail(T('Hier wird ' + WORD[code] + ' erwartet.', 'Expected ' + WORD[code] + ' here.')); }

  // ---- Zeile und Anweisungen (STMT-LOOP im ROM)
  line() {
    for (let count = 1; ; count++) {
      if (count > 127) this.fail(T('Zu viele Anweisungen in einer Zeile (höchstens 127).', 'Too many statements in one line (127 at most).'), true);
      for (const c of COMMANDS) this.note(c);
      if (this.atEol()) return;
      if (this.eatCh(':')) continue;
      const t = this.cur();
      if (t.k !== 'kw' || t.code < K.DEFFN) this.fail(T('Hier muss ein Befehl stehen, zum Beispiel PRINT, LET oder FOR.', 'A command belongs here, for example PRINT, LET or FOR.'));
      this.i++;
      const how = this.statement(t.code);
      if (how === 'rem') return;
      if (how === 'then') continue;      // nach THEN folgt direkt die naechste Anweisung
      if (this.atEol()) return;
      if (this.isCh(':')) continue;
      this.fail(T('Hier ist die Anweisung zu Ende: es fehlt ein „:“ oder die Zeile muss hier aufhören.', 'The statement ends here: a “:” is missing or the line has to end here.'));
    }
  }

  statement(code) {
    switch (code) {
      case K.REM: return 'rem';
      case K.LET: {
        const type = this.variable();
        this.needCh('=');
        const from = this.cur().pos;
        if (this.scanning() !== type) this.fail(type === 'n' ? T('Einer Zahlen-Variable kann nur eine Zahl zugewiesen werden.', 'A numeric variable can only be assigned a number.')
          : T('Einer Text-Variable kann nur ein Text zugewiesen werden.', 'A string variable can only be assigned a string.'), true, from);
        return;
      }
      case K.IF: this.num(); this.needKw(K.THEN); return 'then';
      case K.FOR:
        this.loopVar();
        this.needCh('=');
        this.num();
        this.needKw(K.TO);
        this.num();
        if (this.eatKw(K.STEP)) this.num();
        return;
      case K.NEXT: this.loopVar(); return;
      case K.PRINT: case K.LPRINT: this.printItems(); return;
      case K.INPUT: this.inputItems(); return;
      case K.DIM: this.dim(); return;
      case K.READ: do this.variable(); while (this.eatCh(',')); return;
      case K.DATA: do this.scanning(); while (this.eatCh(',')); return;
      case K.DEFFN: this.defFn(); return;
      case K.LIST: case K.LLIST: this.list(); return;
      case K.SAVE: case K.LOAD: case K.VERIFY: case K.MERGE: this.saveEtc(code); return;
      case K.PLOT: this.colourItems(); this.num(); this.needCh(','); this.num(); return;
      case K.DRAW:
        this.colourItems(); this.num(); this.needCh(','); this.num();
        if (this.eatCh(',')) this.num();
        return;
      case K.CIRCLE:
        this.colourItems(); this.num(); this.needCh(','); this.num(); this.needCh(','); this.num();
        return;
      case K.POKE: case K.BEEP: case K.OUT: this.num(); this.needCh(','); this.num(); return;
      case K.GOTO: case K.GOSUB: case K.PAUSE: case K.BORDER: case K.CLOSE: this.num(); return;
      case K.RUN: case K.RANDOMIZE: case K.CLEAR: case K.RESTORE:
        this.noteOperand();
        if (!this.stmtEnd()) this.num();
        return;
      case K.OPEN: this.num(); this.needCh(','); this.str(); return;
      case K.FORMAT: case K.ERASE: this.str(); return;
      case K.MOVE: this.str(); this.needCh(','); this.str(); return;
      case K.NEW: case K.STOP: case K.CONTINUE: case K.CLS: case K.RETURN: case K.COPY: case K.CAT:
        return;
      default:
        if (code >= K.INK && code <= K.OVER) { this.num(); return; }
        this.i--;
        this.fail(T('Diesen Befehl kennt der 48K-Spectrum nicht.', 'The 48K Spectrum does not know this command.'), true);
    }
  }

  // ---- Variablen (LOOK-VARS und STK-VAR im ROM). Liefert 'n' oder 's'.
  variable() {
    this.note('name');
    const t = this.cur();
    if (t.k !== 'id') this.fail(T('Hier wird eine Variable erwartet.', 'Expected a variable here.'));
    this.i++;
    if (t.name.length === 1) {
      if (this.eatCh('$')) {
        if (this.isCh('(')) this.stringSubscripts();
        return 's';
      }
      if (this.eatCh('(')) {             // Zahlenfeld: mindestens ein Index
        do this.num(); while (this.eatCh(','));
        this.needCh(')');
      }
    }
    return 'n';
  }

  // a$(...) : Indizes, am Ende wahlweise ein Ausschnitt mit TO
  stringSubscripts() {
    this.i++;                            // "("
    for (;;) {
      if (this.eatCh(')')) break;
      if (this.eatKw(K.TO)) { this.sliceEnd(); break; }
      this.num();
      if (this.eatCh(',')) continue;
      if (this.eatCh(')')) break;
      if (this.eatKw(K.TO)) { this.sliceEnd(); break; }
      this.fail(T('Hier wird „)“, „,“ oder TO erwartet.', 'Expected “)”, “,” or TO here.'));
    }
    while (this.isCh('(')) this.slicing();
  }
  sliceEnd() { if (!this.isCh(')')) this.num(); this.needCh(')'); }
  slicing() {                            // ( [von] [TO [bis]] )
    this.i++;
    if (this.eatCh(')')) return;
    if (this.eatKw(K.TO)) { this.sliceEnd(); return; }
    this.num();
    if (this.eatCh(')')) return;
    if (this.eatKw(K.TO)) { this.sliceEnd(); return; }
    this.fail(T('Hier wird „)“ oder TO erwartet.', 'Expected “)” or TO here.'));
  }

  loopVar() {                            // FOR und NEXT: ein einzelner Buchstabe
    this.note('name');
    const t = this.cur();
    if (t.k !== 'id') this.fail(T('Hier wird die Schleifenvariable erwartet (ein einzelner Buchstabe).', 'Expected the loop variable here (a single letter).'));
    if (t.name.length !== 1) this.fail(T('Die Schleifenvariable darf nur ein einzelner Buchstabe sein.', 'The loop variable must be a single letter.'), true);
    this.i++;
    if (this.isCh('$') || this.isCh('(')) this.fail(T('Die Schleifenvariable muss eine einfache Zahlen-Variable sein.', 'The loop variable must be a simple numeric variable.'), true);
  }

  dim() {
    this.note('name');
    const t = this.cur();
    if (t.k !== 'id') this.fail(T('Nach DIM steht der Name des Feldes (ein Buchstabe).', 'DIM is followed by the name of the array (one letter).'));
    if (t.name.length !== 1) this.fail(T('Feldnamen bestehen aus einem einzelnen Buchstaben.', 'Array names consist of a single letter.'), true);
    this.i++;
    this.eatCh('$');
    this.needCh('(');
    do this.num(); while (this.eatCh(','));
    this.needCh(')');
  }

  defFn() {
    const letter = (what) => {
      this.note('name');
      const t = this.cur();
      if (t.k !== 'id') this.fail(what);
      if (t.name.length !== 1) this.fail(T('Funktionen und ihre Parameter heißen nur mit einem Buchstaben.', 'Functions and their parameters have single-letter names.'), true);
      this.i++;
      return this.eatCh('$');
    };
    const wantString = letter(T('Nach DEF FN steht der Name der Funktion (ein Buchstabe).', 'DEF FN is followed by the name of the function (one letter).'));
    this.needCh('(');
    if (!this.eatCh(')')) {
      do letter(T('Hier wird ein Parameter erwartet (ein Buchstabe).', 'Expected a parameter here (one letter).')); while (this.eatCh(','));
      this.needCh(')');
    }
    this.needCh('=');
    const from = this.cur().pos;
    const type = this.scanning();
    if ((type === 's') !== wantString) {
      this.fail(wantString ? T('Eine Funktion mit $ muss einen Text liefern.', 'A function with $ must return a string.') : T('Diese Funktion muss eine Zahl liefern.', 'This function must return a number.'), true, from);
    }
  }

  // ---- PRINT und INPUT
  prEnd() {                              // hier koennte auch ein weiteres Element anfangen
    this.note(K.AT); this.note(K.TAB);
    for (let c = K.INK; c <= K.OVER; c++) this.note(c);
    this.noteOperand();
    return this.atEol() || this.isCh(':') || this.isCh(')');
  }
  prPosn() {                             // Trenner ; , '
    if (this.eatCh(';') || this.eatCh(',') || this.eatCh("'")) return this.prEnd() ? 'end' : 'sep';
    return 'none';
  }
  printItems() {
    if (this.prEnd()) return;
    for (;;) {
      let r = this.prPosn();
      if (r === 'end') return;
      if (r === 'sep') continue;
      this.prItem();
      r = this.prPosn();
      if (r !== 'sep') return;
    }
  }
  prItem() {
    if (this.eatKw(K.AT)) { this.num(); this.needCh(','); this.num(); return; }
    if (this.eatKw(K.TAB)) { this.num(); return; }
    if (this.colourItem()) return;
    if (this.eatCh('#')) { this.num(); return; }
    this.scanning();
  }
  colourItem() {
    for (let c = K.INK; c <= K.OVER; c++) this.note(c);
    const t = this.cur();
    if (t.k !== 'kw' || t.code < K.INK || t.code > K.OVER) return false;
    this.i++;
    this.num();
    return true;
  }
  colourItems() {                        // vor den Koordinaten von PLOT, DRAW, CIRCLE
    while (this.colourItem()) {
      if (!this.eatCh(',') && !this.eatCh(';')) this.fail(T('Nach der Farbangabe wird „;“ oder „,“ erwartet.', 'Expected “;” or “,” after the colour item.'));
    }
  }
  inputItems() {
    for (;;) {
      this.note(K.LINE);
      let r = this.prPosn();
      this.note(K.LINE);
      if (r === 'end') return;
      if (r === 'sep') continue;
      if (this.eatCh('(')) { this.printItems(); this.needCh(')'); }
      else if (this.eatKw(K.LINE)) {
        const from = this.cur().pos;
        if (this.variable() !== 's') this.fail(T('Nach LINE muss eine Text-Variable stehen.', 'LINE must be followed by a string variable.'), true, from);
      } else if (this.cur().k === 'id') this.variable();
      else this.prItem();
      r = this.prPosn();
      this.note(K.LINE);
      if (r !== 'sep') return;
    }
  }

  list() {
    if (this.eatCh('#')) {
      this.num();
      if (this.eatCh(';') || this.eatCh(',')) this.num();
    } else {
      this.noteOperand();
      if (!this.stmtEnd()) this.num();
    }
  }

  saveEtc(code) {
    this.str();
    if (code === K.MERGE) return;
    if (this.eatKw(K.DATA)) {
      this.note('name');
      const t = this.cur();
      if (t.k !== 'id') this.fail(T('Nach DATA steht der Name eines Feldes, zum Beispiel a() oder a$().', 'DATA is followed by the name of an array, for example a() or a$().'));
      if (t.name.length !== 1) this.fail(T('Feldnamen bestehen aus einem einzelnen Buchstaben.', 'Array names consist of a single letter.'), true);
      this.i++;
      this.eatCh('$');
      this.needCh('(');
      this.needCh(')');
    } else if (this.eatKw(K.SCREENS)) {
      // nichts weiter
    } else if (this.eatKw(K.CODE)) {
      this.noteOperand();
      if (this.stmtEnd()) {
        if (code === K.SAVE) this.fail(T('SAVE ... CODE braucht Startadresse und Länge.', 'SAVE ... CODE needs a start address and a length.'));
      } else {
        this.num();
        if (this.eatCh(',')) this.num();
        else if (code === K.SAVE) this.fail(T('SAVE ... CODE braucht nach der Startadresse noch „,“ und die Länge.', 'SAVE ... CODE needs “,” and the length after the start address.'));
      }
    } else if (code === K.SAVE && this.eatKw(K.LINE)) this.num();
  }

  // ---- Ausdruecke (SCANNING im ROM). Liefert 'n' (Zahl) oder 's' (Text).
  noteOperand() {
    this.note('name'); this.note('value');
    for (const c of OPERAND_KEYWORDS) this.note(c);
  }
  num() {
    const from = this.cur().pos;
    if (this.scanning() !== 'n') this.fail(T('Hier wird eine Zahl gebraucht, es steht aber ein Text da.', 'A number is needed here, but this is a string.'), true, from);
  }
  str() {
    const from = this.cur().pos;
    if (this.scanning() !== 's') this.fail(T('Hier wird ein Text gebraucht, es steht aber eine Zahl da.', 'A string is needed here, but this is a number.'), true, from);
  }

  scanning() {
    // Stapel der noch offenen Operationen: Rang, verlangter Typ des rechten
    // Operanden, Typ des Ergebnisses. Genau so rechnet das ROM.
    const stack = [{ prio: 0 }];
    const push = (prio, need, gives) => { stack.push({ prio, need, gives, at: this.cur().pos }); this.i++; };
    let type;
    for (;;) {
      operand: for (;;) {
        this.noteOperand();
        const t = this.cur();
        if (t.k === 'str') { this.i++; type = 's'; break; }
        if (t.k === 'num') { this.i++; type = 'n'; break; }
        if (t.k === 'id') { type = this.variable(); break; }
        if (t.k === 'ch') {
          if (t.ch === '(') {
            this.i++;
            type = this.scanning();
            this.needCh(')');
            break;
          }
          if (t.ch === '+') { this.i++; continue; }
          if (t.ch === '-') { push(9, 'n', 'n'); continue; }
        }
        if (t.k === 'kw') {
          const c = t.code;
          if (c === K.FN) { this.i++; type = this.fnCall(); break; }
          if (c === K.RND || c === K.PI) { this.i++; type = 'n'; break; }
          if (c === K.INKEYS) {
            if (this.toks[this.i + 1].k === 'ch' && this.toks[this.i + 1].ch === '#') {
              push(16, 'n', 's');        // INKEY$#kanal
              this.i++;
              continue;
            }
            this.i++; type = 's'; break;
          }
          if (c === K.SCREENS) { this.i++; this.twoCoords(); type = 's'; break operand; }
          if (c === K.ATTR || c === K.POINT) { this.i++; this.twoCoords(); type = 'n'; break operand; }
          if (c === K.VALS) { push(16, 's', 's'); continue; }
          if (c === K.NOT) { push(4, 'n', 'n'); continue; }
          if (c === K.CODE || c === K.VAL || c === K.LEN) { push(16, 's', 'n'); continue; }
          if (c === K.USR) { push(16, 'any', 'n'); continue; }
          if (c >= K.SIN && c <= K.IN) { push(16, 'n', 'n'); continue; }
          if (c === K.STRS || c === K.CHRS) { push(16, 'n', 's'); continue; }
        }
        this.fail(T('Hier fehlt ein Wert: eine Zahl, ein Text, eine Variable oder eine Funktion.', 'A value is missing here: a number, a string, a variable or a function.'));
      }
      while (type === 's' && this.isCh('(')) this.slicing();

      // Folgt ein Rechenzeichen?
      const t = this.cur();
      let op = null;
      this.note(K.AND);
      if (type === 'n') this.note(K.OR);
      if (t.k === 'ch') {
        if (t.ch === '+' || t.ch === '-') op = { sym: t.ch, prio: 6 };
        else if (t.ch === '*' || t.ch === '/') op = { sym: t.ch, prio: 8 };
        else if (t.ch === '^') op = { sym: t.ch, prio: 10 };
        else if (COMPARE.has(t.ch)) op = { sym: '=', prio: 5 };
      } else if (t.k === 'kw') {
        if (t.code === K.OR) op = { sym: 'OR', prio: 2 };
        else if (t.code === K.AND) op = { sym: 'AND', prio: 3 };
        else if (t.code === K.LE || t.code === K.GE || t.code === K.NE) op = { sym: '=', prio: 5 };
      }
      for (;;) {
        const top = stack[stack.length - 1];
        const prio = op ? op.prio : 0;
        if (top.prio < prio) {           // das neue Zeichen bindet staerker
          if (type === 'n') push(prio, 'n', 'n');
          else if (op.sym === 'AND') push(prio, 'n', 's');
          else if (op.sym === '+') push(prio, 's', 's');
          else if (op.sym === '=') push(prio, 's', 'n');
          else this.fail(T('Mit Texten geht nur +, AND und Vergleichen.', 'Strings only work with +, AND and comparisons.'), true);
          break;
        }
        if (top.prio === 0) return type;
        stack.pop();
        if (top.need !== 'any' && top.need !== type) {
          this.fail(top.need === 'n' ? T('Hier wird eine Zahl gebraucht, es steht aber ein Text da.', 'A number is needed here, but this is a string.')
            : T('Hier wird ein Text gebraucht, es steht aber eine Zahl da.', 'A string is needed here, but this is a number.'), true, top.at);
        }
        type = top.gives;
      }
    }
  }

  fnCall() {
    this.note('name');
    const t = this.cur();
    if (t.k !== 'id') this.fail(T('Nach FN steht der Name der Funktion (ein Buchstabe).', 'FN is followed by the name of the function (one letter).'));
    if (t.name.length !== 1) this.fail(T('Funktionen heißen nur mit einem Buchstaben.', 'Functions have single-letter names.'), true);
    this.i++;
    const type = this.eatCh('$') ? 's' : 'n';
    this.needCh('(');
    if (!this.eatCh(')')) {
      do this.scanning(); while (this.eatCh(','));
      this.needCh(')');
    }
    return type;
  }

  twoCoords() { this.needCh('('); this.num(); this.needCh(','); this.num(); this.needCh(')'); }
}

function parse(scan) {
  const toks = lex(scan);
  const p = new Parser(toks);
  let error = null;
  try {
    p.line();
  } catch (e) {
    if (!(e instanceof SyntaxError_)) throw e;
    error = e;
  }
  return { toks, parser: p, error };
}

// Prueft eine Quellzeile. Ergebnis:
//   {ok:true, blank}                    blank: leere Zeile oder Kommentar
//   {ok:true, number, spans}
//   {ok:false, pos, end, message, incomplete, number}
// incomplete: die Zeile ist bis zum Ende richtig, es fehlt nur noch etwas.
export function checkLine(text) {
  const scan = scanLine(text);
  if (scan.kind === 'blank') return { ok: true, blank: true };
  if (scan.kind === 'error') {
    return { ok: false, pos: scan.pos, end: scan.end, message: scan.message, incomplete: false, number: null };
  }
  const { error } = parse(scan);
  let first = error;
  if (scan.error && (!error || scan.error.pos <= error.pos)) first = scan.error;
  if (!first) return { ok: true, blank: false, number: scan.number, spans: scan.spans };
  return {
    ok: false, pos: first.pos, end: Math.max(first.end, first.pos), message: first.message,
    incomplete: !first.definite, number: scan.number, romQuirk: !!first.romQuirk,
  };
}

// Prueft ein ganzes Programm: jede Zeile, dazu die Reihenfolge der Nummern.
// Liefert je Zeile {index, start, text, ...Ergebnis von checkLine}.
// editing: Index der Zeile, an der gerade getippt wird. Sie wird erst mit
// ENTER einsortiert und zaehlt bei der Reihenfolge noch nicht mit.
export function checkProgram(source, editing = -1) {
  const out = [];
  let offset = 0, last = 0;
  source.split('\n').forEach((text, index) => {
    let res = checkLine(text);
    if (res.number != null && index !== editing) {
      if (res.ok && res.number <= last) {
        const scan = scanLine(text);
        res = {
          ok: false, pos: scan.numStart, end: scan.numEnd, incomplete: false, number: res.number,
          message: T('Die Zeilennummer ' + res.number + ' muss größer sein als die der Zeile davor (' + last + ').',
            'Line number ' + res.number + ' must be greater than that of the line before (' + last + ').'),
        };
      }
      last = Math.max(last, res.number);
    }
    out.push({ index, start: offset, text, ...res });
    offset += text.length + 1;
  });
  return out;
}

// Schreibt die erkannten Schluesselwoerter einer gueltigen Zeile gross.
export function upperKeywords(text) {
  const res = checkLine(text);
  if (!res.ok || res.blank) return text;
  let out = text;
  for (const s of res.spans) out = out.slice(0, s.start) + out.slice(s.start, s.end).toUpperCase() + out.slice(s.end);
  return out;
}

// ------------------------------------------------------------ Vorschlaege

const SUGGEST = TOKEN_TABLE.filter(([code, word]) => code >= 165 && isAlpha(word.charCodeAt(0)))
  .map(([code, word, alt]) => ({ code, word: word.toUpperCase(), forms: alt ? [word, alt] : [word] }))
  .sort((a, b) => (a.word < b.word ? -1 : 1));

// Welche Schluesselwoerter duerfen nach diesem Zeilenanfang stehen?
// Liefert {codes:Set, nameOk} oder null, wenn der Anfang schon falsch ist.
function expectedAfter(prefix) {
  const scan = scanLine(prefix);
  if (scan.kind !== 'line' || scan.error) return null;
  const { toks, parser, error } = parse(scan);
  const eol = toks.length - 1;
  if (toks[eol].k !== 'eol') return null;                  // REM oder offener Text
  if (error && (error.definite || error.pos < scan.end)) return null;
  if (!error && toks.some((t) => t.k === 'kw' && t.code === K.REM)) return null;
  const notes = parser.notes.get(eol) || new Set();
  const codes = new Set([...notes].filter((x) => typeof x === 'number'));
  return { codes, nameOk: notes.has('name') };
}

// Vorschlaege fuer das Wort, das gerade vor dem Cursor getippt wird.
// Liefert null oder {start, end, words:[...], required}. required: an dieser
// Stelle kann nur ein Schluesselwort stehen, kein Variablenname.
export function completions(text, caret, force = false) {
  if (caret < text.length && /[A-Za-z0-9$]/.test(text[caret])) return null;   // mitten im Wort
  let start = caret;
  if (start > 0 && (text[start - 1] === '$' || text[start - 1] === '#')) start--;
  while (start > 0 && /[A-Za-z]/.test(text[start - 1])) start--;
  if (start > 0 && /[A-Za-z0-9]/.test(text[start - 1])) return null;           // Teil eines Namens wie a1b
  // "go t", "def f", "open ", "close ": zweiteilige Schluesselwoerter
  const lead = /(^|[^A-Za-z0-9])(go|def|open|close) $/i.exec(text.slice(0, start));
  if (lead) start -= lead[2].length + 1;
  const prefix = text.slice(start, caret).toLowerCase();
  if (!prefix && !force) return null;
  const ctx = expectedAfter(text.slice(0, start));
  if (!ctx) return null;
  const words = SUGGEST.filter((s) => ctx.codes.has(s.code) && s.forms.some((f) => f.startsWith(prefix)))
    .map((s) => s.word);
  if (!words.length) return null;
  if (words.length === 1 && words[0].toLowerCase() === prefix) return null;    // schon ausgeschrieben
  return { start, end: caret, words, required: !ctx.nameOk };
}
