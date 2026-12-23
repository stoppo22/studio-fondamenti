import { useState } from 'react'
import { api, ErroreApi, nomeProva, posta, type Prova, type Sessione } from './api'
import { numero, punti } from './logica/formato'
import { Finestra, vai } from './ui'

export type Cosa = {
  esercizio?: string
  /** si copia il codice di quella consegna */
  da?: string
  /** testo vuoto, ma si ricorda da dove si viene */
  origine?: string
  ripasso_di?: { prova_id: string; esercizio: string }
  apri_sigillata?: boolean
}

/** Chiede conferma, poi crea la sessione; se ce n'è già una chiede se riprenderla o abbandonarla. */
export function useAvvio() {
  const [daConfermare, setDaConfermare] = useState<Prova | null>(null)
  const [occupata, setOccupata] = useState<{ provaId: string; sessioneId: string; cosa: Cosa } | null>(null)
  const [chiusa, setChiusa] = useState<{ provaId: string; cosa: Cosa; perche: string } | null>(null)
  const [errore, setErrore] = useState('')
  const [attende, setAttende] = useState(false)

  async function avvia(provaId: string, cosa: Cosa = {}) {
    if (attende) return
    setAttende(true)
    setErrore('')
    try {
      const s = await posta<Sessione>('/sessioni', { prova_id: provaId, ...cosa })
      vai(`/esame/${s.id}`)
    } catch (e) {
      const x = e as ErroreApi
      if (x.codice === 'sessione_in_corso' && x.sessioneId) setOccupata({ provaId, sessioneId: x.sessioneId, cosa })
      else if (x.codice === 'sigillata') setChiusa({ provaId, cosa, perche: x.message })
      else setErrore(x.message)
    } finally {
      setAttende(false)
    }
  }

  async function ricomincia() {
    const { provaId, sessioneId, cosa } = occupata!
    setOccupata(null)
    try {
      await api(`/sessioni/${sessioneId}/abbandona`, { metodo: 'POST' })
    } catch (e) {
      return setErrore((e as Error).message)
    }
    await avvia(provaId, cosa)
  }

  const tenere = !!daConfermare?.sigillata
  const nodo = (
    <>
      {errore && <p className="avviso errore" role="alert">{errore}</p>}
      {daConfermare && (
        <Finestra titolo="Cominciare la prova?" chiudi={() => setDaConfermare(null)}>
          <dl>
            <dt>Prova</dt><dd>{nomeProva(daConfermare.id)}</dd>
            <dt>Durata</dt><dd>{numero(daConfermare.durata_min / 60)} ore</dd>
            <dt>Punti</dt><dd>{punti(daConfermare.massimo)}, soglia {numero(daConfermare.soglia)}</dd>
            <dt>Esercizi</dt><dd>{daConfermare.esercizi.length}</dd>
          </dl>
          <p>Il tempo parte subito.</p>
          {tenere && <p>È sigillata: serve per il voto previsto, e vale solo se non l’hai mai vista. Aprirla ora le toglie quel valore.</p>}
          <div className="azioni">
            <button className="primario" data-fuoco={tenere ? undefined : true}
              onClick={() => { const id = daConfermare.id; setDaConfermare(null); void avvia(id, tenere ? { apri_sigillata: true } : {}) }}>Comincia</button>
            <button data-fuoco={tenere || undefined} onClick={() => setDaConfermare(null)}>Annulla</button>
          </div>
        </Finestra>
      )}
      {chiusa && (
        <Finestra titolo="Aprire una prova sigillata?" chiudi={() => setChiusa(null)}>
          <p>{chiusa.perche}</p>
          <div className="azioni">
            <button onClick={() => { const { provaId, cosa } = chiusa; setChiusa(null); void avvia(provaId, { ...cosa, apri_sigillata: true }) }}>Apri lo stesso</button>
            <button className="primario" data-fuoco onClick={() => setChiusa(null)}>Annulla</button>
          </div>
        </Finestra>
      )}
      {occupata && (
        <Finestra titolo={occupata.cosa.esercizio ? `${occupata.cosa.esercizio} è già in corso` : 'C’è già una prova in corso'} chiudi={() => setOccupata(null)}>
          <p>Puoi riprenderla da dove eri, oppure abbandonarla: non avrà un voto.</p>
          <div className="azioni">
            <button className="primario" onClick={() => vai(`/esame/${occupata.sessioneId}`)}>Riprendi</button>
            <button onClick={() => void ricomincia()}>Abbandona e ricomincia</button>
            <button data-fuoco onClick={() => setOccupata(null)}>Annulla</button>
          </div>
        </Finestra>
      )}
    </>
  )
  return { chiedi: setDaConfermare, esercizio: avvia, attende, nodo }
}
