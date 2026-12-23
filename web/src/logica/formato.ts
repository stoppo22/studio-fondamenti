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

export const senzaDati = (e: { tipo: string; dati_mancanti?: boolean }) => e.dati_mancanti ?? e.tipo === 'dati_mancanti'

/** I vincoli del testo della prova non rispettati, uno per frase: "2 func risolte su 3 richieste". */
export const vincoliMancati = (v: { tipo: 'func' | 'ex'; richiesti: number; risolti: number }[] = []) =>
  v.filter((x) => x.risolti < x.richiesti).map((x) => {
    const fine = x.tipo === 'func' ? (x.risolti === 1 ? 'a' : 'e') : x.risolti === 1 ? 'o' : 'i'
    return `${x.risolti} ${x.tipo} risolt${fine} su ${x.richiesti} richiest${x.tipo === 'func' ? 'e' : 'i'}`
  })

type ConPunti = { totale: number; totale_severo: number | null; non_ricorsivi: string[]; esercizi: { id: string; punti: number; punti_severi?: number | null }[] }

/** Vero se all'esame si prenderebbe meno di quanto dice grade.py (DEBUG = True spegne il controllo). */
export const scontato = (e: ConPunti) => e.totale_severo !== null && e.totale_severo < e.totale - 1e-6 && e.non_ricorsivi.length > 0

/** Punti per esercizio che varrebbero all'esame. */
export const puntiEsame = (e: ConPunti) =>
  new Map(e.esercizi.map((x) => [x.id, scontato(e) ? Math.min(x.punti, x.punti_severi ?? x.punti) : x.punti]))

/** Test dello stesso esercizio con lo stesso messaggio: una volta sola, con tutti i nomi. */
export function raggruppa<T extends { nome: string; stato: string; errore_tipo: string | null; messaggio: string | null; riga: number | null }>(test: T[]) {
  const m = new Map<string, T & { nomi: string[] }>()
  for (const t of test) {
    if (t.stato !== 'fallito' && t.stato !== 'timeout') continue
    const k = JSON.stringify([t.stato, t.errore_tipo, t.messaggio, t.riga ?? null])
    const g = m.get(k)
    if (g) g.nomi.push(t.nome)
    else m.set(k, { ...t, nomi: [t.nome] })
  }
  return [...m.values()]
}

type InElenco = { percorso: string }

/** Le linguette dei dati: file citati nel testo se ce ne sono, prima gli input poi gli attesi, al massimo 4. */
export function linguetteDati(file: InElenco[], id: string, testo: string): string[] {
  const suo = new RegExp(`(^|[^a-z0-9])${id}([^0-9]|$)`, 'i')
  const dati = file.map((f) => f.percorso).filter((p) => !p.startsWith('backup/') && !/(^|\/)\.|\.pyc$/.test(p) && !['program.py', 'grade.py'].includes(p))
  const citati = dati.filter((p) => testo.includes(p) || new RegExp(`(^|[\\s'"/(])${p.split('/').at(-1)!.replaceAll('.', '\\.')}($|[\\s'"),.:;])`).test(testo))
  const atteso = (p: string) => Number(/exp|atteso/i.test(p.split('/').at(-1)!))
  return (citati.length ? citati : dati.filter((p) => suo.test(p))).sort((a, b) => atteso(a) - atteso(b)).slice(0, 4)
}

/** Il fattore intero più grande con cui l'immagine sta nel riquadro. */
export const fattoreIntero = (w: number, h: number, W: number, H: number) => Math.max(1, Math.floor(Math.min(W / w, H / h)) || 1)
