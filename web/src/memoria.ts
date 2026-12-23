import type { Esito } from './api'
import type { Locale, Memoria } from './logica/coda'
import { messiDaParte } from './logica/copie'

function leggi<T>(chiave: string): T | null {
  try {
    return JSON.parse(localStorage.getItem(chiave) ?? 'null') as T | null
  } catch {
    return null
  }
}

/** Vero se l'identità è nostra: un lucchetto resta preso finché la pagina vive. */
const tieni = (id: string) => new Promise<boolean>((si) => {
  void navigator.locks.request(`scheda.${id}`, { ifAvailable: true }, (l) => {
    si(!!l)
    return l ? new Promise<never>(() => {}) : undefined
  })
})

async function identifica(): Promise<string> {
  let id = sessionStorage.getItem('scheda')
  // alla ricarica il lucchetto della pagina di prima può metterci un attimo a liberarsi
  if (id && (await tieni(id) || await new Promise((r) => setTimeout(r, 300)).then(() => tieni(id!)))) return id
  // scheda nuova, o duplicata (sessionStorage è copiato ma il lucchetto è dell'originale)
  id = Math.random().toString(36).slice(2, 10)
  sessionStorage.setItem('scheda', id)
  await tieni(id)
  return id
}

let mia: Promise<string> | undefined
export const scheda = () => (mia ??= identifica())

export const memoria = (sid: string, id: string): Memoria => ({
  leggi: () => leggi<Locale>(`codice.${sid}.${id}`),
  scrivi: (l) => localStorage.setItem(`codice.${sid}.${id}`, JSON.stringify(l)),
  accantona(codice) {
    try {
      if (messiDaParte(localStorage, sid, '', id).some((m) => m.origine === 'scartato' && m.codice === codice)) return
      localStorage.setItem(`scartato.${sid}.${new Date().toISOString()}`, codice)
    } catch { /* memoria piena: il testo resta comunque annullabile nell'editor */ }
  },
})

/** `codice` = il testo su cui ha girato grade.py. */
export type Lancio = { esito: Esito; nonSvolti: string[]; codice?: string }
export const lancioSalvato = (sid: string) => leggi<Lancio>(`lancio.${sid}`)
export const dimenticaLancio = (sid: string) => localStorage.removeItem(`lancio.${sid}`)

export function salvaLancio(sid: string, l: Lancio) {
  try {
    // l'output intero non serve dopo una ricarica e toglierebbe spazio alle copie del codice
    localStorage.setItem(`lancio.${sid}`, JSON.stringify({ ...l, esito: { ...l.esito, output: l.esito.output.slice(0, 20000) } }))
  } catch { /* si rilancia grade.py */ }
}
