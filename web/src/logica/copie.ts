/** Testi che stanno solo in questo browser. Ogni scheda ha la sua copia: nessuna cancella quella di un'altra. */

export type Cassetto = { length: number; key(i: number): string | null; getItem(k: string): string | null; removeItem(k: string): void }

export type Messo = { chiave: string; codice: string; quando: string; origine: 'scartato' | 'copia' }

const chiavi = (c: Cassetto) => Array.from({ length: c.length }, (_, i) => c.key(i)!)

function copie(c: Cassetto, sid: string) {
  return chiavi(c)
    // "codice.<sid>" senza scheda è il formato di prima
    .filter((k) => k === `codice.${sid}` || k.startsWith(`codice.${sid}.`))
    .flatMap((chiave) => {
      try {
        const l = JSON.parse(c.getItem(chiave)!) as { codice: string; quando: string; sporco: boolean }
        return typeof l?.codice === 'string' ? [{ chiave, ...l }] : []
      } catch {
        return []
      }
    })
}

/** Vero se `codice` ha righe scritte che `ora` non ha: solo allora c'è qualcosa da perdere.
 *  shortcut: le stesse righe in altro ordine contano come già presenti. */
function daPerdere(codice: string, ora: string) {
  const ci = new Set(ora.split('\n').map((r) => r.trimEnd()))
  return codice.split('\n').map((r) => r.trimEnd()).some((r) => r.trim() && r.trim() !== 'pass' && !ci.has(r))
}

/** Testi scartati e copie non salvate delle altre schede, dal più recente. `mia` è la scheda corrente. */
export function messiDaParte(c: Cassetto, sid: string, server: string, mia?: string): Messo[] {
  const scartati: Messo[] = chiavi(c)
    .filter((k) => k.startsWith(`scartato.${sid}.`))
    .map((chiave) => ({ chiave, codice: c.getItem(chiave)!, quando: chiave.slice(`scartato.${sid}.`.length), origine: 'scartato' }))
  const altre: Messo[] = copie(c, sid)
    .filter((l) => l.sporco && l.codice !== server && l.chiave !== `codice.${sid}.${mia}`)
    .map((l) => ({ chiave: l.chiave, codice: l.codice, quando: l.quando, origine: 'copia' }))
  const visti = new Set<string>()
  return [...altre, ...scartati]
    .sort((a, b) => b.quando.localeCompare(a.quando))
    .filter((m) => daPerdere(m.codice, server) && !visti.has(m.codice) && !!visti.add(m.codice))
}

/** Toglie le copie identiche al testo del server: non c'è nulla da recuperare. */
export function sfoltisci(c: Cassetto, sid: string, server: string) {
  for (const l of copie(c, sid)) if (l.codice === server) c.removeItem(l.chiave)
}
