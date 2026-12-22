import type { Frame, Passo, Traccia } from '../api'

const antenati = (frame: Frame[], id: number): Set<number> => {
  const per = new Map(frame.map((f) => [f.id, f]))
  const res = new Set<number>()
  for (let k: number | null = id; k !== null && !res.has(k); k = per.get(k)?.genitore ?? null) res.add(k)
  return res
}

/** La prossima (o precedente) riga dello stesso frame, senza entrare nelle chiamate; finito il frame, chi l'ha chiamato. */
export function stessoLivello(passi: Passo[], frame: Frame[], i: number, verso: 1 | -1): number {
  if (!passi[i]) return 0
  const su = antenati(frame, passi[i].frame)
  for (let j = i + verso; j >= 0 && j < passi.length; j += verso) if (su.has(passi[j].frame)) return j
  return verso > 0 ? passi.length - 1 : 0
}

/** Il frame in cui è nata l'eccezione che ha fatto uscire il test, e il passo. */
export function nascita(t: Pick<Traccia, 'passi' | 'frame' | 'fine'>): number | null {
  if (t.fine !== 'eccezione') return null
  const usciti = new Set(t.frame.filter((f) => f.eccezione !== null).map((f) => f.id))
  const i = t.passi.findIndex((p) => p.evento === 'eccezione' && usciti.has(p.frame))
  return i < 0 ? null : i
}

/** Se la traccia finisce in eccezione senza averla registrata (ricorsione infinita), si parte dal fondo. */
export const partenza = (t: Pick<Traccia, 'passi' | 'frame' | 'fine'>) =>
  t.fine === 'eccezione' ? nascita(t) ?? Math.max(0, t.passi.length - 1) : 0

export const RIENTRO_MASSIMO = 16

/** Nomi delle variabili il cui valore è diverso dal passo precedente dello stesso frame. */
export function cambiate(t: Pick<Traccia, 'passi' | 'valori'>, i: number): Set<string> {
  const ora = t.passi[i]
  let j = i - 1
  while (j >= 0 && t.passi[j].frame !== ora.frame) j--
  if (j < 0) return new Set()
  const prima = t.passi[j].var
  return new Set(Object.keys(ora.var).filter((n) => {
    const a = t.valori[prima[n]]
    const b = t.valori[ora.var[n]]
    return !a || a.testo !== b?.testo || a.tipo !== b.tipo
  }))
}

export const SOGLIA_CHIUSURA = 200
export type RigaChiamata = { f: Frame; prof: number; figli: number; chiuso: boolean }

/** Le chiamate da mostrare al passo `i`: quelle già iniziate; oltre 200 i rami finiti stanno chiusi.
 *  `scelti` ribalta la scelta automatica. */
export function chiamate(frame: Frame[], i: number, scelti: Set<number> = new Set()): RigaChiamata[] {
  const nati = frame.filter((f) => f.da <= i)
  const figli = new Map<number | null, Frame[]>()
  const noti = new Set(nati.map((f) => f.id))
  for (const f of nati) {
    const g = f.genitore !== null && noti.has(f.genitore) ? f.genitore : null
    const suoi = figli.get(g)
    if (suoi) suoi.push(f)
    else figli.set(g, [f])
  }
  const tanti = nati.length > SOGLIA_CHIUSURA
  const res: RigaChiamata[] = []
  const pila = (figli.get(null) ?? []).map((f) => ({ f, prof: 0 })).reverse()
  while (pila.length) {
    const { f, prof } = pila.pop()!
    const suoi = figli.get(f.id) ?? []
    const chiuso = suoi.length > 0 && (tanti && f.a !== null && f.a < i) !== scelti.has(f.id)
    res.push({ f, prof, figli: suoi.length, chiuso })
    if (!chiuso) for (let k = suoi.length - 1; k >= 0; k--) pila.push({ f: suoi[k], prof: prof + 1 })
  }
  return res
}

/** La finestra di righe alte `alta` da disegnare. */
export function visibili(scorso: number, altezza: number, alta: number, quante: number) {
  const da = Math.max(0, Math.min(quante - 1, Math.floor(scorso / alta)) - 5)
  return { da, a: Math.min(quante, da + Math.ceil(altezza / alta) + 10) }
}
