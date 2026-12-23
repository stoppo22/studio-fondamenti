import type { Classe, Previsione } from '../api'
import { numero } from './formato'

export const CLASSI: [Classe, string][] = [
  ['logica', 'Logica'], ['caso_limite', 'Caso limite'], ['lettura', 'Lettura del testo'], ['tempo', 'Tempo'], ['sintassi', 'Sintassi'],
]

/** La data locale come la scrive il server: "2026-12-24". */
export const giorno = (d: Date) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`

const daGiorno = (g: string) => new Date(`${g}T12:00:00`)
export const dataLunga = (g: string) => daGiorno(g).toLocaleDateString('it-IT', { day: 'numeric', month: 'long' })
export const dataBreve = (g: string) => daGiorno(g).toLocaleDateString('it-IT', { weekday: 'short', day: 'numeric' })

export function torna(quando: string | null, adesso: Date) {
  if (!quando) return 'Ripasso finito'
  const domani = new Date(adesso.getFullYear(), adesso.getMonth(), adesso.getDate() + 1)
  return quando === giorno(domani) ? 'Torna domani' : quando === giorno(adesso) ? 'Torna oggi' : `Torna il ${dataLunga(quando)}`
}

/** Il primo esercizio, dopo quello appena confermato e poi da capo, che aspetta ancora una conferma. */
export function prossimoDaConfermare(ordine: string[], errori: Record<string, { confermata: unknown }>, dopo: string) {
  const i = ordine.indexOf(dopo) + 1
  return [...ordine.slice(i), ...ordine.slice(0, i)].find((id) => id !== dopo && errori[id] && !errori[id].confermata) ?? null
}

/** Il primo errore da classificare di un altro report. */
export function altroReport(lista: { sessione_id: string; esercizio: string }[], sid: string) {
  const x = lista.find((v) => v.sessione_id !== sid)
  return x ? `/report/${x.sessione_id}?es=${x.esercizio}` : null
}

/** Dal giorno dell'esame non c'è più niente da fare: solo il titolo. */
export const titoloEsame = (giorni: number) => (giorni > 0 ? null : giorni === 0 ? 'Oggi c’è l’esame.' : 'L’esame è passato.')

/** Il voto previsto non compare mai da solo. */
export const intervallo = (p: Previsione) =>
  p.voto === null || p.basso === null || p.alto === null ? null : `Fra ${numero(p.basso)} e ${numero(p.alto)}, al centro ${numero(p.voto)}`

/** Il tempo si colora solo se supera l'atteso di oltre metà. */
export const lento = (minuti: number | null, attesi: number | null) => !!minuti && !!attesi && minuti > attesi * 1.5
