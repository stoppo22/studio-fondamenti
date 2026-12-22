import { useState } from 'react'
import { api, ErroreApi, posta, type Sessione } from './api'
import { Finestra, vai } from './ui'

/** Crea una sessione; se ce n'è già una chiede se riprenderla o abbandonarla. */
export function useAvvio() {
  const [occupata, setOccupata] = useState<{ provaId: string; sessioneId: string } | null>(null)
  const [errore, setErrore] = useState('')
  const [attende, setAttende] = useState(false)

  async function avvia(provaId: string) {
    if (attende) return
    setAttende(true)
    setErrore('')
    try {
      const s = await posta<Sessione>('/sessioni', { prova_id: provaId })
      vai(`/esame/${s.id}`)
    } catch (e) {
      const x = e as ErroreApi
      if (x.codice === 'sessione_in_corso' && x.sessioneId) setOccupata({ provaId, sessioneId: x.sessioneId })
      else setErrore(x.message)
    } finally {
      setAttende(false)
    }
  }

  async function ricomincia() {
    const { provaId, sessioneId } = occupata!
    setOccupata(null)
    try {
      await api(`/sessioni/${sessioneId}/abbandona`, { metodo: 'POST' })
    } catch (e) {
      return setErrore((e as Error).message)
    }
    await avvia(provaId)
  }

  const nodo = (
    <>
      {errore && <p className="avviso errore" role="alert">{errore}</p>}
      {occupata && (
        <Finestra titolo="C’è già una prova in corso" chiudi={() => setOccupata(null)}>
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
  return { avvia, attende, nodo }
}
