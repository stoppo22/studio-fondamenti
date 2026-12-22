/** Al massimo 2 decimali, con la virgola: 0,75  1,5  24 */
export const numero = (n: number) => String(Math.round(n * 100) / 100 || 0).replace('.', ',')

const due = (n: number) => String(n).padStart(2, '0')

/** H:MM:SS, mai negativo */
export function durata(secondi: number): string {
  const s = Math.max(0, Math.round(secondi))
  return `${Math.floor(s / 3600)}:${due(Math.floor(s / 60) % 60)}:${due(s % 60)}`
}

export const minuti = (s: number) => (s > 0 && s < 60 ? 'meno di 1 min' : `${Math.round(s / 60)} min`)

export const ora = (iso: string | number) =>
  new Date(iso).toLocaleTimeString('it-IT', { hour: '2-digit', minute: '2-digit' })

export const data = (iso: string) => new Date(iso).toLocaleDateString('it-IT', { day: 'numeric', month: 'long' })

export const punti = (n: number) => `${numero(n)} ${n === 1 ? 'punto' : 'punti'}`

/** Il voto che varrebbe all'esame: zero senza dati anagrafici, il più basso se un ex non è ricorsivo. */
export function votoEsame(e: { totale: number; totale_severo: number | null }, mancanoDati: boolean): number {
  if (mancanoDati) return 0
  return e.totale_severo === null ? e.totale : Math.min(e.totale, e.totale_severo)
}

/** Nell'elenco delle sessioni manca il codice: i dati mancanti si deducono dall'esito. */
export const senzaDati = (e: { tipo: string; superato: boolean; totale: number }, soglia: number) =>
  e.tipo === 'dati_mancanti' || (!e.superato && e.totale >= soglia - 1e-6)
