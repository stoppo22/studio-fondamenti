/** Testo degli esercizi, ragionato per paragrafo: prosa (va a capo), codice (monospaziato che va a capo)
 *  e disegni (alberi, tabelle, matrici: monospaziato che scorre, mai riflesso). Nel dubbio fra prosa e disegno, disegno. */

export type Blocco =
  | { tipo: 'prosa'; testo: string; rientro: boolean }
  | { tipo: 'codice'; testo: string }
  | { tipo: 'disegno'; testo: string }
  | { tipo: 'vuota' }

type Tipo = 'prosa' | 'codice' | 'disegno'

const parole = (s: string) => (s.match(/\p{L}{2,}/gu) ?? []).length
const rientroDi = (r: string) => r.length - r.trimStart().length
const PUNTO = /^\s*([-*•]|\d+[.)])\s+(?=\S)/

function disegnata(riga: string): boolean {
  const t = riga.trim()
  if (/[│─┌┐└┘├┤┬┴]|-{3,}|={3,}|\t/.test(t) || /(^|\s|\d)_{3,}|_{3,}(\s|\d|$)/.test(t)) return true
  if (/^\|/.test(t) || (t.match(/\|/g)?.length ?? 0) >= 2 && parole(t.replace(/\|.*\|/, '')) < 6) return true
  if (/(^|\s)[/\\](\s|$)/.test(t) && parole(t) < 3) return true
  // colonne: spazi larghi non dopo la punteggiatura
  const larghi = t.match(/(?<=[^\s.:;,!?]) {2,}(?=\S)/g)?.length ?? 0
  if (larghi >= 2 && parole(t) <= 3 * (larghi + 1) && !/->|\w\(/.test(t)) return true
  if (larghi >= 1 && parole(t) < 3 && !/->|[=()[\]{}'"]/.test(t)) return true
  // righe di matrice o di soli numeri allineati
  if (/^(\[+[-\d.\s,]*\]+,?|([-\d.]{1,4}\s+){2,}[-\d.]{1,4})$/.test(t)) return true
  // immagine disegnata a caratteri: punti e lettere senza spazi
  if (/^(?=.*\.\.)[.#*\w]{5,}$/.test(t)) return true
  // elenco di file con la dimensione a fianco
  if (/ {2,}#\s*\d/.test(t) && parole(t) < 4) return true
  // un nodo da solo, in mezzo al foglio
  return rientroDi(riga) >= 4 && /^[\p{L}\d]{1,3}°?$/u.test(t)
}

/** Righe che sono codice anche in mezzo a una frase. */
const codiceCerto = (t: string) =>
  /^(>>>|#|print\(|[A-Za-z_][\w.]*(\[[^\]]*\])?\s*=(\s|$))/.test(t)
  || /^[{[]/.test(t) && (/[[\]{}(),]$/.test(t) || parole(t) < 2)
  // chiamata sola, o con il suo risultato: "-> str per gestire" è invece una frase che presenta la firma
  || /^[A-Za-z_][\w.]*\(.*\)\s*(->\s*([^A-Za-z\s]|(True|False|None)\b|\S+$).*|->)?$/.test(t)
  || /^[A-Za-z_][\w.]*\($/.test(t)
  // righe di un file di dati: "a: PAO pao", "ua;PAO,oA;wOA"
  || /^[A-Za-z]: [\w ]+$/.test(t) || /\w;\w+[,;]\w+;\w/.test(t)

function prosaDaSola(riga: string): boolean {
  const t = riga.trim()
  if (codiceCerto(t) || /\s->\s/.test(t) && parole(t) < 8 || /^['"(]/.test(t) && rientroDi(riga) > 0) return false
  const n = parole(t)
  if (PUNTO.test(riga) || /^\(?[+ \d]*(punti|points)\b/.test(t)) return n >= 1
  // titoletti e righe di sole parole
  if (rientroDi(riga) === 0) return (!/^[([{'"]/.test(t) || n >= 5 && !/\s->\s/.test(t)) && (n >= 3 || /^[\p{L}\d '’().,!?+-]+:?$/u.test(t) && n >= 1)
  if (/[[\]{}]| = /.test(t)) return n >= 8
  return rientroDi(riga) <= 4 ? n >= 3 : n >= 6
}

const sbilancio = (t: string) => (t.match(/[([{]/g)?.length ?? 0) - (t.match(/[)\]}]/g)?.length ?? 0)

/** La riga nuova continua la frase della precedente. */
const continua = (prima: string, riga: string) =>
  !/[.!?:;]$/.test(prima) && !PUNTO.test(riga) && !codiceCerto(riga.trim())
  && !/^\s*[\p{L}_]\w*\s*(\([^)]*\))?\s*:\s/u.test(riga)

/** La frase resta in sospeso: virgola, articolo o preposizione a fine riga. */
const sospesa = (p: string) => /,$|\s(e|o|di|a|da|in|con|per|il|la|lo|i|gli|le|un|una|che|del|della|dei)$/i.test(p)

type Riga = { testo: string; tipo: Tipo; unita: boolean }

function paragrafo(righe: string[]): Riga[] {
  const res: Riga[] = []
  let letterale = false // righe a margine dentro un testo rientrato: il contenuto di un file
  let aperte = 0 // parentesi lasciate aperte dal codice
  let stringa = '' // apice di una stringa lasciata aperta da un'assegnazione
  for (const testo of righe) {
    const prima = res.at(-1)
    const t = testo.trim()
    let tipo: Tipo
    let unita = false
    letterale = rientroDi(testo) === 0 && !/[.!?:;]$/.test(t)
      && (letterale || !!prima && rientroDi(prima.testo) >= 4 && prima.testo.trim().endsWith(':'))
    if (disegnata(testo)) tipo = 'disegno'
    else if (letterale) tipo = 'codice'
    else if (stringa) tipo = 'codice'
    else if (prima?.tipo === 'codice' && (aperte > 0 || rientroDi(testo) > 0 && rientroDi(testo) >= rientroDi(prima.testo) && /^\p{Ll}/u.test(t) && !codiceCerto(t))) tipo = 'codice'
    else if (prima?.tipo === 'prosa' && continua(prima.testo.trim(), testo)) {
      tipo = 'prosa'
      // si ricompone solo ciò che era andato a capo nel file
      const p = prima.testo.trim()
      unita = sospesa(p)
        || p.length >= 45 && !/^\p{Lu}\p{Ll}/u.test(t)
    } else tipo = prosaDaSola(testo) ? 'prosa' : 'codice'
    aperte = tipo === 'codice' ? Math.max(0, aperte + sbilancio(t)) : 0
    const apice = stringa || /^[\w.]+\s*=\s*(['"])/.exec(t)?.[1] || ''
    // dispari apre, e dentro la stringa dispari chiude
    stringa = tipo === 'codice' && apice && (t.split(apice).length - 1) % 2 === (stringa ? 0 : 1) ? apice : ''
    res.push({ testo, tipo, unita })
  }
  // tra due righe di disegno, o accanto a una, le righe senza frasi sono disegno anche loro
  const debole = (r: Riga) => r.tipo === 'codice' && parole(r.testo) < 3 && !codiceCerto(r.testo.trim()) && !/->/.test(r.testo)
  for (let i = 1; i < res.length; i++) if (res[i - 1].tipo === 'disegno' && debole(res[i])) res[i].tipo = 'disegno'
  for (let i = res.length - 2; i >= 0; i--) if (res[i + 1].tipo === 'disegno' && debole(res[i])) res[i].tipo = 'disegno'
  // l'intestazione a colonne sopra un disegno ("root        expected root") sta con il disegno
  for (let i = res.length - 2; i >= 0; i--) if (res[i + 1].tipo === 'disegno' && /\S {4,}\S/.test(res[i].testo)) res[i].tipo = 'disegno'
  // un elenco puntato è tutto dello stesso tipo
  for (let i = 0; i < res.length;) {
    if (!PUNTO.test(res[i].testo)) { i++; continue }
    const margine = rientroDi(res[i].testo)
    let j = i + 1
    while (j < res.length && (PUNTO.test(res[j].testo) || rientroDi(res[j].testo) > margine || res[j].unita)) j++
    const gruppo = res.slice(i, j)
    const tipo: Tipo = gruppo.some((r) => r.tipo === 'disegno') ? 'disegno' : gruppo.some((r) => r.tipo === 'prosa') ? 'prosa' : 'codice'
    gruppo.forEach((r, k) => {
      // la riga rientrata sotto un punto ne continua la frase, ma dopo una riga corta è di solito una voce a sé
      if (k && !PUNTO.test(r.testo)) {
        const p = gruppo[k - 1].testo.trim()
        r.unita = tipo === 'prosa' && !/\s=\s/.test(r.testo) && continua(p, r.testo) && (sospesa(p) || p.length >= 60 || /^\s*\(/.test(r.testo))
      }
      r.tipo = tipo
    })
    i = j
  }
  return res
}

/** La riga "Func 1: 2 punti" ripete il titolo: via, tenendo l'eventuale resto. */
export function senzaTitolo(testo: string, id: string): string {
  const [, nome, n] = /^([a-z]+)(\d+)$/i.exec(id) ?? []
  if (!nome) return testo
  const titolo = new RegExp(`^[ \\t]*${nome}[ \\t.]*${n}[ \\t]*[:–—-]?[ \\t]*\\(?\\d+([.,]\\d+)?([ \\t]*\\+[ \\t]*\\d+)*[ \\t]*(punti|punto|points|pt)\\b\\)?[ \\t]*[.:;–—-]?[ \\t]*`, 'im')
  return testo.replace(titolo, '').replace(/^(\s*\n)+/, '')
}

export function blocchi(testo: string): Blocco[] {
  const res: Blocco[] = []
  let gruppo: string[] = []
  const chiudi = () => {
    let ultimo: Blocco | undefined
    for (const r of paragrafo(gruppo)) {
      if (r.tipo === 'prosa') {
        if (r.unita && ultimo?.tipo === 'prosa') ultimo.testo += ' ' + r.testo.trim()
        else res.push(ultimo = { tipo: 'prosa', testo: r.testo.trim(), rientro: rientroDi(r.testo) > 0 })
      } else if (ultimo?.tipo === r.tipo) ultimo.testo += '\n' + r.testo
      else res.push(ultimo = { tipo: r.tipo, testo: r.testo })
    }
    gruppo = []
  }
  for (const riga of testo.replace(/\t/g, '    ').split(/\r?\n/)) {
    if (riga.trim()) gruppo.push(riga.trimEnd())
    else {
      chiudi()
      res.push({ tipo: 'vuota' })
    }
  }
  chiudi()
  // le righe vuote dentro un disegno restano nel disegno: così scorre tutto insieme
  for (let i = res.length - 2; i > 0; i--) {
    const [a, v, b] = [res[i - 1], res[i], res[i + 1]]
    if ((a.tipo === 'disegno' || a.tipo === 'codice') && v.tipo === 'vuota' && b.tipo === a.tipo) {
      a.testo += '\n\n' + b.testo
      res.splice(i, 2)
    }
  }
  return res
}

/** Una riga per riconoscere l'esercizio in un elenco: il primo paragrafo, senza ciò che l'elenco dice già. */
export const inBreve = (testo: string, id: string) =>
  senzaTitolo(testo, id).replace(/^\s*\*\*.*\*\*\s*$/gm, '').trim().split(/\n\s*\n/)[0]
    .replace(/\s+/g, ' ').replace(/^\(RICORSIVO\)\s*[—-]\s*/i, '')
