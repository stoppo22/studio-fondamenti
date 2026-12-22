import { useState } from 'react'
import { posta } from './api'
import { useRichiesta } from './richiesta'

const LIVELLI = [['Domanda', 'la domanda'], ['Idea', 'l’idea'], ['Schema', 'lo schema']]

/** Tre livelli, si aprono uno alla volta e restano aperti. */
export default function Aiuti({ sid, esercizio }: { sid: string; esercizio: string }) {
  const { dati, errore, riprova } = useRichiesta<{ disponibili: boolean; aperti: string[] }>(`/sessioni/${sid}/aiuti/${esercizio}`)
  const [nuovi, setNuovi] = useState<string[]>([])
  const [problema, setProblema] = useState('')
  const [attende, setAttende] = useState(false)
  const aperti = [...(dati?.aperti ?? []), ...nuovi]

  async function mostra() {
    setAttende(true)
    setProblema('')
    try {
      const r = await posta<{ testo: string }>(`/sessioni/${sid}/aiuti/${esercizio}`, { livello: aperti.length + 1 })
      setNuovi((n) => [...n, r.testo])
    } catch (e) {
      setProblema((e as Error).message)
    } finally {
      setAttende(false)
    }
  }

  return (
    <section className="aiuti" aria-label="Aiuti">
      <h2>Aiuti</h2>
      {errore && <p className="errore">{errore.message} {errore.codice !== 'prova_in_corso' && <button className="link" onClick={riprova}>Riprova</button>}</p>}
      {dati && !dati.disponibili && <p className="tenue">Per questo esercizio non ci sono ancora aiuti.</p>}
      {aperti.map((testo, i) => (
        <div key={i} className="aiuto" aria-live="polite"><h3>{LIVELLI[i][0]}</h3><p>{testo}</p></div>
      ))}
      {dati?.disponibili && aperti.length < 3 && <button disabled={attende} onClick={() => void mostra()}>Mostra {LIVELLI[aperti.length][1]}</button>}
      {problema && <p className="errore" role="alert">{problema}</p>}
    </section>
  )
}
