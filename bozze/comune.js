// Contenuti comuni alle tre bozze. Esercizio inventato: non è tratto da nessuna prova.
const q = new URLSearchParams(location.search);
document.documentElement.dataset.tema = q.get('t') || 'chiaro';
const SCHERMO = q.get('s') || 'esame';

const ES = [
  { id: 'func1', max: 2, ora: 2,   fine: 2,   test: 2, ok: 2, min: 9 },
  { id: 'func2', max: 2, ora: 2,   fine: 2,   test: 2, ok: 2, min: 7 },
  { id: 'func3', max: 6, ora: 4.5, fine: 4.5, test: 4, ok: 3, min: 48, qui: true },
  { id: 'func4', max: 4, ora: null, fine: 4,  test: 4, ok: 4, min: 26 },
  { id: 'func5', max: 6, ora: null, fine: 6,  test: 6, ok: 6, min: 31 },
  { id: 'ex1',   max: 6, ora: null, fine: 6,  test: 6, ok: 6, min: 29, ric: true },
  { id: 'ex2',   max: 6, ora: null, fine: 0,  test: 8, ok: 0, min: 22, ric: true },
];
const num = n => String(n).replace('.', ',');

const TESTO = `
<p>Un laboratorio registra ingressi e uscite in un file di testo, un evento per riga:</p>
<pre>08:45 E 1932045
09:02 E 2011387
10:10 U 1932045</pre>
<p>La prima colonna è l'ora. La seconda vale <code>E</code> per un ingresso o <code>U</code> per un'uscita. La terza è la matricola.</p>
<p>Scrivere <code>func3(path, soglia)</code>, che legge il file e restituisce la lista delle matricole rimaste in laboratorio per almeno <code>soglia</code> minuti in totale.</p>
<p>La lista è ordinata per minuti decrescenti. A parità di minuti, per matricola crescente.</p>
<ul><li>Uno studente può entrare e uscire più volte: i minuti si sommano.</li>
<li>Chi non risulta uscito alla fine del file si considera uscito alle 19:00.</li>
<li>Righe vuote e spazi in più vanno ignorati.</li></ul>
<p>Con il file di esempio e <code>soglia = 60</code> il risultato è <code>['2011387', '1932045']</code>.</p>`;

const CODICE = `def minuti(ora: str) -> int:
    h, m = ora.split(':')
    return int(h) * 60 + int(m)


def func3(path: str, soglia: int) -> list[str]:
    entrati = {}
    totale = {}
    with open(path, encoding='utf8') as f:
        for riga in f:
            campi = riga.split()
            if not campi:
                continue
            ora, tipo, matricola = campi
            if tipo == 'E':
                entrati[matricola] = minuti(ora)
            else:
                durata = minuti(ora) - entrati.pop(matricola)
                totale[matricola] = totale.get(matricola, 0) + durata
    # TODO: chi è rimasto dentro
    scelti = [m for m in totale if totale[m] >= soglia]
    return sorted(scelti, key=lambda m: (-totale[m], m))


# %% ---------------------------- FUNC.4 ---------------------------- #
"""
Func 4: 4 punti

Scrivere func4(matrice), che riceve una lista di liste di interi`;
const PRIMA_RIGA = 88, RIGA_CURSORE = 107;

const TERMINALE = [
  ['', '% python grade.py'],
  ['', 'Running test_func3_1'], ['ok', '[OK]:    1.5 point(s)   0.412 ms'],
  ['', 'Running test_func3_2'], ['ok', '[OK]:    1.5 point(s)   0.388 ms'],
  ['', 'Running test_func3_3'], ['ko', 'error: AssertionError'],
  ['ko', "        func3 test 3: returned: ['1932045'],"], ['ko', "        expected: ['2011387', '1932045']"],
  ['', 'Running test_func3_4'], ['ok', '[OK]:    1.5 point(s)   0.401 ms'],
  ['', 'Total score: 8.5'], ['', '% '],
];

const esc = s => s.replace(/&/g, '&amp;').replace(/</g, '&lt;');
function colora(src) {
  const re = /("""[\s\S]*?(?:"""|$))|(#.*)|('[^'\n]*')|\b(def|return|with|as|for|in|if|else|not|continue|lambda|pass)\b|\b(\d+)\b|\b(int|str|list|open|sorted)\b/g;
  let out = '', i = 0, m;
  while ((m = re.exec(src))) {
    const c = m[1] ? 'doc' : m[2] ? 'com' : m[3] ? 'str' : m[4] ? 'kw' : m[5] ? 'num' : 'bi';
    out += esc(src.slice(i, m.index)) + m[0].split('\n').map(x => `<span class="${c}">${esc(x)}</span>`).join('\n');
    i = re.lastIndex;
  }
  return out + esc(src.slice(i));
}
const editor = () => `<div class="codice" role="img" aria-label="Editor">` + colora(CODICE).split('\n').map((r, i) =>
  `<div class="riga${PRIMA_RIGA + i === RIGA_CURSORE ? ' cursore' : ''}"><span class="n">${PRIMA_RIGA + i}</span><span class="t">${r || ' '}</span></div>`).join('') + `</div>`;
const terminale = () => `<pre class="term">` + TERMINALE.map(([c, t], i) =>
  `<span class="${c}">${esc(t)}${i === TERMINALE.length - 1 ? '<span class="blocco"> </span>' : ''}</span>`).join('\n') + `</pre>`;
