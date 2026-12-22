import type { Esito } from './api'
import type { Locale, Memoria } from './logica/coda'

function leggi<T>(chiave: string): T | null {
  try {
    return JSON.parse(localStorage.getItem(chiave) ?? 'null') as T | null
  } catch {
    return null
  }
}

export const codiceLocale = (sid: string) => leggi<Locale>(`codice.${sid}`)
export const dimenticaCodice = (sid: string) => localStorage.removeItem(`codice.${sid}`)

export const memoria = (sid: string): Memoria => ({
  leggi: () => codiceLocale(sid),
  scrivi: (l) => localStorage.setItem(`codice.${sid}`, JSON.stringify(l)),
  accantona(codice) {
    try {
      localStorage.setItem(`scartato.${sid}.${new Date().toISOString()}`, codice)
    } catch { /* memoria piena: il testo resta comunque annullabile nell'editor */ }
  },
})

export type Lancio = { esito: Esito; nonSvolti: string[] }
export const lancioSalvato = (sid: string) => leggi<Lancio>(`lancio.${sid}`)
export const dimenticaLancio = (sid: string) => localStorage.removeItem(`lancio.${sid}`)

export function salvaLancio(sid: string, l: Lancio) {
  try {
    // l'output intero non serve dopo una ricarica e toglierebbe spazio alle copie del codice
    localStorage.setItem(`lancio.${sid}`, JSON.stringify({ ...l, esito: { ...l.esito, output: l.esito.output.slice(0, 20000) } }))
  } catch { /* si rilancia grade.py */ }
}
