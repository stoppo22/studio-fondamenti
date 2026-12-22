export type Esercizio = { id: string; massimo: number; ricorsivo: boolean; verificato: boolean; firma: string | null; testo: string; test: string[] }
export type Prova = {
  id: string; anno: string; nome: string; tipo: 'appello' | 'simulazione'
  stato: 'verificata' | 'parziale' | 'esclusa' | 'doppione'; motivo: string | null; formato_attuale: boolean
  durata_min: number; soglia: number; massimo: number
  simili: { prova_id: string }[]; esercizi: Esercizio[]
}
export type Test = {
  nome: string; esercizio: string; punti: number; massimo: number
  stato: 'ok' | 'fallito' | 'timeout' | 'non_eseguito'
  errore_tipo: string | null; messaggio: string | null; durata_ms: number; riga: number | null
}
export type Esito = {
  tipo: 'ok' | 'timeout' | 'errore_import' | 'dati_mancanti' | 'errore_grader'
  totale: number; massimo: number; superato: boolean; ricostruito: boolean
  totale_severo: number | null; non_ricorsivi: string[]; durata_ms: number
  errore: null | { tipo: string; messaggio: string; riga: number | null }
  esercizi: { id: string; punti: number; massimo: number }[]
  test: Test[]; output: string; output_troncato: boolean
}
export type Sessione = {
  id: string; prova_id: string; stato: 'in_corso' | 'consegnata' | 'abbandonata'
  iniziata: string; consegnata: string | null; durata_s: number; trascorso_s: number
  tempi: Record<string, number>; interruzioni: { da: string; a: string }[]
  versione: number; salvato_il: string | null; scaduta: boolean; esito: Esito | null
}
export type SessioneConCodice = Sessione & { codice: string }
export type FileLavoro = { percorso: string; byte: number }

export class ErroreApi extends Error {
  constructor(message: string, public codice?: string, public stato?: number, public sessioneId?: string) {
    super(message)
  }
}

export async function api<T>(percorso: string, opzioni: { metodo?: string; corpo?: unknown; attesa?: number } = {}): Promise<T> {
  let r: Response
  try {
    r = await fetch(`/api${percorso}`, {
      method: opzioni.metodo ?? 'GET',
      body: opzioni.corpo === undefined ? undefined : JSON.stringify(opzioni.corpo),
      signal: opzioni.attesa ? AbortSignal.timeout(opzioni.attesa) : undefined,
    })
  } catch {
    throw new ErroreApi('Il server non risponde.', 'server_spento')
  }
  const dati = await r.json().catch(() => null)
  if (!r.ok || dati === null)
    throw new ErroreApi(dati?.errore ?? `Il server ha risposto ${r.status}.`, dati?.codice, r.status, dati?.sessione_id)
  return dati as T
}

export const posta = <T>(percorso: string, corpo: unknown = {}, attesa?: number) => api<T>(percorso, { metodo: 'POST', corpo, attesa })
export const urlFile = (sid: string, percorso: string) =>
  `/api/sessioni/${sid}/file/${percorso.split('/').map(encodeURIComponent).join('/')}`
export const nomeProva = (id: string) => id.replaceAll('__', '/')
