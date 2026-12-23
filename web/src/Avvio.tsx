import { useState } from 'react'
import { api, ErroreApi, nomeProva, posta, type Prova, type Sessione } from './api'
import { numero, punti } from './logica/formato'
import { Finestra, vai } from './ui'

/** Le più recenti nel formato attuale: valgono come simulazioni finali solo se non le si è mai viste. */
export const DA_TENERE = ['2025-2026__2026-07-22', '2025-2026__2026-06-23', '2025-2026__2026-04-08-ALMZ']

/** Chiede conferma, poi crea la sessione; se ce n'è già una chiede se riprenderla o abbandonarla. */
export function useAvvio() {
  const [daConfermare, setDaConfermare] = useState<Prova | null>(null)
  const [occupata, setOccupata] = useState<{ provaId: string; sessioneId: string; esercizio?: string; da?: string; origine?: string } | null>(null)
  const [errore, setErrore] = useState('')
  const [attende, setAttende] = useState(false)

  /** `da`: si copia il codice di quella consegna; `origine`: testo vuoto, ma si ricorda da dove si viene. */
  async function avvia(provaId: string, esercizio?: string, da?: string, origine?: string) {
    if (attende) return
    setAttende(true)
    setErrore('')
    try {
      const s = await posta<Sessione>('/sessioni', { prova_id: provaId, esercizio, da, origine })
      vai(`/esame/${s.id}`)
    } catch (e) {
      const x = e as ErroreApi
      if (x.codice === 'sessione_in_corso' && x.sessioneId) setOccupata({ provaId, sessioneId: x.sessioneId, esercizio, da, origine })
      else setErrore(x.message)
    } finally {
      setAttende(false)
    }
  }

  async function ricomincia() {
    const { provaId, sessioneId, esercizio, da, origine } = occupata!
    setOccupata(null)
    try {
      await api(`/sessioni/${sessioneId}/abbandona`, { metodo: 'POST' })
    } catch (e) {
      return setErrore((e as Error).message)
    }
    await avvia(provaId, esercizio, da, origine)
  }

  const tenere = !!daConfermare && DA_TENERE.includes(daConfermare.id)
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
          {tenere && <p>È tra le più recenti: vale come simulazione finale solo se non l’hai mai vista.</p>}
          <div className="azioni">
            <button className="primario" data-fuoco={tenere ? undefined : true}
              onClick={() => { const id = daConfermare.id; setDaConfermare(null); void avvia(id) }}>Comincia</button>
            <button data-fuoco={tenere || undefined} onClick={() => setDaConfermare(null)}>Annulla</button>
          </div>
        </Finestra>
      )}
      {occupata && (
        <Finestra titolo={occupata.esercizio ? `${occupata.esercizio} è già in corso` : 'C’è già una prova in corso'} chiudi={() => setOccupata(null)}>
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
