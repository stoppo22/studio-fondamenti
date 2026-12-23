/** Dove stanno gli esercizi dentro program.py. Righe contate da 1, come Monaco. */

export type Segmento = { id: string; inizio: number; def: number }

const defDi = (id: string) => new RegExp(`^def[ \\t]+${id}[ \\t]*\\(`)

/** Per ogni riga, vero se è un commento, vuota, un import, un decoratore o parte di una docstring a margine. */
function contorno(righe: string[]): boolean[] {
  let aperta = ''
  return righe.map((r) => {
    if (aperta) {
      if (r.includes(aperta)) aperta = ''
      return true
    }
    const q = /^[rRuU]?("""|''')/.exec(r)
    if (q) {
      if (!r.slice(q[0].length).includes(q[1])) aperta = q[1]
      return true
    }
    return /^\s*$|^#|^@|^(import|from)\s/.test(r)
  })
}

export function segmenti(codice: string, ids: string[]): Segmento[] {
  const righe = codice.split(/\r?\n/)
  const lieve = contorno(righe)
  const trovati = ids
    .flatMap((id) => {
      // l'ultima definizione è quella che Python usa
      const def = righe.findLastIndex((r) => defDi(id).test(r))
      return def < 0 ? [] : [{ id, def }]
    })
    .sort((a, b) => a.def - b.def)
  return trovati.map(({ id, def }, i) => {
    const prima = i ? trovati[i - 1].def : -1
    let inizio = def
    while (inizio - 1 > prima && lieve[inizio - 1]) inizio--
    // con un'intestazione "# %%" le funzioni di aiuto scritte sotto restano a questo esercizio
    for (let k = def - 1; k > prima; k--)
      if (righe[k].startsWith('# %%')) {
        inizio = k
        break
      }
    return { id, inizio: inizio + 1, def: def + 1 }
  })
}

/** L'esercizio in cui si trova il cursore, null se è prima del primo. */
export function esercizioAlRigo(codice: string, ids: string[], riga: number): string | null {
  return segmenti(codice, ids).findLast((s) => s.inizio <= riga)?.id ?? null
}

/** Riga su cui mettere il cursore per lavorare all'esercizio: la prima del corpo. */
export function rigaCorpo(codice: string, id: string): number | null {
  const s = segmenti(codice, [id])[0]
  if (!s) return null
  const righe = codice.split(/\r?\n/)
  let i = s.def - 1
  while (i < righe.length - 1 && !/:\s*(#.*)?$/.test(righe[i])) i++
  return Math.min(i + 2, righe.length)
}

/** Il corpo della funzione senza docstring né commenti. */
function corpo(codice: string, id: string): string | null {
  const righe = codice.split(/\r?\n/)
  const da = righe.findLastIndex((r) => defDi(id).test(r))
  if (da < 0) return null
  let fine = da + 1
  const lieve = contorno(righe)
  // il corpo finisce alla prima riga a margine che non sia una chiusura di firma o un commento
  while (fine < righe.length && (/^[\s#)\]]/.test(righe[fine]) || righe[fine] === '')) fine++
  while (fine > da + 1 && lieve[fine - 1]) fine--
  const testo = righe
    .slice(da, fine)
    .join('\n')
    .replace(/("""|''')[\s\S]*?\1/g, '')
    .replace(/^\s*#.*$/gm, '')
  const dentro = /:[ \t]*(?:#.*)?\n([\s\S]*)$/.exec(testo)?.[1] ?? /\)[^:\n]*:(.*)$/.exec(testo)?.[1] ?? ''
  return dentro.replace(/\s+#.*$/gm, '').trim()
}

/** Vero se il corpo è ancora solo `pass` (o `...`). */
export const soloPass = (codice: string, id: string) => /^(pass|\.\.\.)$/.test(corpo(codice, id) ?? '-')

/** Solo `pass` o il `return` di una costante vuota, com'è nel testo iniziale. */
export const corpoVuoto = (codice: string, id: string) =>
  /^(pass|\.\.\.|return([ \t]+(None|\[\]|\{\}|\(\)|''|""|0|0\.0|False|set\(\)|list\(\)|dict\(\)|str\(\)))?)$/.test(corpo(codice, id) ?? '-')

/** Le righe dell'esercizio nel file, per mostrarle da sole. Si ferma prima del blocco `__main__`. */
export function righeEsercizio(codice: string, ids: string[], id: string): { da: number; a: number } | null {
  const tutti = segmenti(codice, ids)
  const i = tutti.findIndex((s) => s.id === id)
  if (i < 0) return null
  const righe = codice.split(/\r?\n/)
  let a = i + 1 < tutti.length ? tutti[i + 1].inizio - 1 : righe.length
  const main = righe.findIndex((r, k) => k >= tutti[i].def && k < a && /^if\s+__name__/.test(r))
  if (main >= 0) a = main
  while (a > tutti[i].def && !righe[a - 1].trim()) a--
  // il testo dell'esercizio (l'ultima docstring prima della def) ha il suo riquadro: qui solo il codice
  let da = tutti[i].inizio
  for (let k = tutti[i].def - 2; k >= da - 1; k--)
    if (/("""|''')\s*$/.test(righe[k]) && !/^[ \t]/.test(righe[k])) {
      da = k + 2
      break
    }
  while (da < tutti[i].def && !righe[da - 1].trim()) da++
  return { da, a }
}

/** Stessa regola del motore (runner.dati_compilati). */
export const datiCompilati = (codice: string) => rigaDati(codice) === null

/** La riga del primo dato anagrafico da compilare (1 se manca del tutto), o null. */
export function rigaDati(codice: string): number | null {
  const valori: Record<string, string> = {}
  for (const m of codice.matchAll(/^(nome|cognome|matricola|name|surname|student_id)[ \t]*=[ \t]*(.+?)[ \t]*(?:#.*)?$/gm))
    valori[m[1]] = m[2]
  const manca = [
    ['nome', 'name'],
    ['cognome', 'surname'],
    ['matricola', 'student_id'],
  ].find((alias) => {
    const a = alias.find((x) => x in valori)
    const v = a ? valori[a].replace(/^["' \t]+|["' \t]+$/g, '') : ''
    return ['', ...alias.map((x) => x.toUpperCase())].includes(v.trim().toUpperCase())
  })
  if (!manca) return null
  const n = codice.split('\n').findIndex((r) => manca.some((x) => new RegExp(`^${x}[ \\t]*=`).test(r)))
  return n < 0 ? 1 : n + 1
}

/** Tutti i test falliti e la funzione ancora vuota: non svolto, non sbagliato. */
export function nonSvolti(codice: string, test: { esercizio: string; stato: string }[], ids: string[]): Set<string> {
  return new Set(ids.filter((id) => test.every((t) => t.esercizio !== id || t.stato !== 'ok') && corpoVuoto(codice, id)))
}

/** Perché "Ho finito" deve chiedere conferma; null = tutti i test passano sul codice di adesso. */
export function motivoConferma(
  lancio: { codice?: string; esito: { test: { esercizio: string; stato: string }[]; non_ricorsivi: string[] } } | null,
  codice: string, id: string,
): 'mai' | 'cambiato' | 'falliti' | null {
  if (!lancio) return 'mai'
  if (lancio.codice !== codice) return 'cambiato'
  const suoi = lancio.esito.test.filter((t) => t.esercizio === id)
  return suoi.length && suoi.every((t) => t.stato === 'ok') && !lancio.esito.non_ricorsivi.includes(id) ? null : 'falliti'
}

/** Il primo esercizio dopo `corrente` (poi da capo) che non ha mai avuto i punti pieni in una consegna di quella prova. */
export function prossimoNonRisolto(
  esercizi: { id: string; massimo: number; verificato: boolean }[], corrente: string, punti: Map<string, number>[],
): string | null {
  const i = esercizi.findIndex((e) => e.id === corrente)
  const giro = [...esercizi.slice(i + 1), ...esercizi.slice(0, Math.max(0, i))]
  return giro.find((e) => e.verificato && !punti.some((p) => (p.get(e.id) ?? 0) >= e.massimo - 1e-6))?.id ?? null
}
