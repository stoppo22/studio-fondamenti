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
  versione?: number; dati_mancanti?: boolean
  vincoli?: { tipo: 'func' | 'ex'; richiesti: number; risolti: number }[]
  errore: null | { tipo: string; messaggio: string; riga: number | null }
  esercizi: { id: string; punti: number; massimo: number }[]
  test: Test[]; output: string; output_troncato: boolean
}
export type Sessione = {
  id: string; prova_id: string; stato: 'in_corso' | 'consegnata' | 'abbandonata'
  iniziata: string; consegnata: string | null; durata_s: number | null; trascorso_s: number
  esercizio: string | null; aiuti: Record<string, { livello: number; soluzione_vista: string | null }>
  da?: string | null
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

export type Albero = { radice: number | null; nodi: { id: number; valore: string; figli: (number | null)[] }[]; binario: boolean; troncato: boolean }
export type Valore = { tipo: string; testo: string; troncato: boolean; albero: Albero | null }
export type Riga = { mio: string | null; atteso: string | null; stato: 'uguale' | 'diversa' | 'manca' | 'in_piu'; segni_mio: [number, number][]; segni_atteso: [number, number][] }
export type Immagine = { url: string; larghezza: number; altezza: number }
export type ParteRighe = { tipo: 'righe'; di: 'valore' | 'file'; titolo: string; uguale: boolean; mio_tipo: string | null; atteso_tipo: string | null; righe: Riga[]; tagliate: number }
export type ParteImmagine = { tipo: 'immagine'; titolo: string; uguale: boolean; mio: Immagine | null; atteso: Immagine; diversi: number | null; primo: [number, number] | null }
export type ParteAlbero = { tipo: 'albero'; titolo: string; uguale: boolean; mio: Albero | null; atteso: Albero; diversi_mio: number[]; diversi_atteso: number[] }
export type Parte = ParteRighe | ParteImmagine | ParteAlbero
export type Chiamata = {
  funzione: string; argomenti: { nome: string; valore: Valore }[]
  risultato: Valore | null; atteso: Valore | null; modificati: { nome: string; mio: Valore | null; atteso: Valore | null }[]
}
export type Confronto = {
  test: string; esercizio: string; stato: 'ok' | 'fallito' | 'errore' | 'timeout' | 'non_ricorsivo' | 'non_eseguito'
  errore: { tipo: string; messaggio: string; riga: number | null } | null
  frase: string; chiamate: Chiamata[]; parti: Parte[]; stampato: string
}
export type Passo = { riga: number; evento: 'chiamata' | 'riga' | 'ritorno' | 'eccezione'; frame: number; var: Record<string, number>; albero: number | null; stampato: number }
export type Frame = { id: number; genitore: number | null; funzione: string; argomenti: string; ritorno: number | null; eccezione: string | null; da: number; a: number | null }
export type Traccia = {
  test: string; esercizio: string; funzione: string; passi: Passo[]
  valori: { tipo: string; testo: string; nodo: number | null }[]; frame: Frame[]; alberi: Albero[]
  stampato: string; fine: 'ritorno' | 'eccezione' | 'passi' | 'tempo'
}
