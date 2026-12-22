/** Testo degli esercizi: la prosa va a capo, tutto ciò che è allineato resta monospaziato. */

export type Blocco = { tipo: 'prosa'; testo: string; rientro: boolean } | { tipo: 'mono'; testo: string } | { tipo: 'vuota' }

const parole = (s: string) => (s.match(/\p{L}{2,}/gu) ?? []).length

/** Allineamenti a colonne o pezzi di disegno. */
const disegno = (t: string) => /\S {2,}\S|\t|[|\\─│┌┐└┘├┤┬┴]|(^|\s)\/(\s|$)|-{3,}|={3,}|_{3,}|^>>>/.test(t)

export function eProsa(riga: string, dopoProsa: boolean): boolean {
  const rientro = riga.length - riga.trimStart().length
  const t = riga.trim()
  if (!t || disegno(t)) return false
  // titoletti come "INPUT:"
  if (rientro === 0 && /^[\p{L} '’().-]+:$/u.test(t)) return true
  const codice = /[[\]{}]|->| = /.test(t)
  if (dopoProsa && rientro <= 4 && t.endsWith(':') && parole(t) >= 2) return !codice
  if (parole(t) < 3) return false
  if (rientro === 0) return !/^[[({'"]/.test(t)
  // continuazione di un punto elenco o di una frase
  if (/^([-*•]|\d+[.)])\s/.test(t)) return rientro <= 4 && !codice
  return dopoProsa && rientro <= 4 && !codice
}

export function blocchi(testo: string): Blocco[] {
  const res: Blocco[] = []
  let dopoProsa = false
  for (const riga of testo.replace(/\t/g, '    ').split(/\r?\n/)) {
    const ultimo = res.at(-1)
    if (!riga.trim()) {
      res.push({ tipo: 'vuota' })
      dopoProsa = false
      continue
    }
    dopoProsa = eProsa(riga, dopoProsa)
    if (dopoProsa) res.push({ tipo: 'prosa', testo: riga.trim(), rientro: /^\s/.test(riga) })
    else if (ultimo?.tipo === 'mono') ultimo.testo += '\n' + riga
    else res.push({ tipo: 'mono', testo: riga })
  }
  // le righe vuote dentro un disegno restano nel disegno: così scorre tutto insieme
  for (let i = res.length - 2; i > 0; i--) {
    const [a, v, b] = [res[i - 1], res[i], res[i + 1]]
    if (a.tipo === 'mono' && v.tipo === 'vuota' && b.tipo === 'mono') {
      a.testo += '\n\n' + b.testo
      res.splice(i, 2)
    }
  }
  return res
}
