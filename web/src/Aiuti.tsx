import { useEffect, useRef, useState } from 'react'
import { posta } from './api'
import { useRichiesta } from './richiesta'

const LIVELLI = [['Domanda', 'la domanda'], ['Idea', 'l’idea'], ['Schema', 'lo schema']]

/** Tre livelli, si aprono uno alla volta e restano aperti. */
export default function Aiuti({ sid, esercizio, chiesto, preso }: {
  sid: string; esercizio: string
  /** la scorciatoia: apri il prossimo appena si può */
  chiesto: boolean; preso(): void
}) {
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

  const nodo = useRef<HTMLElement>(null)
  // l'aiuto appena aperto va in vista e tiene il fuoco
  useEffect(() => {
    if (!nuovi.length) return
    const ultimo = nodo.current!.querySelector<HTMLElement>('.aiuto:last-of-type')
    ultimo?.focus()
    ultimo?.scrollIntoView({ block: 'nearest' })
  }, [nuovi])
  useEffect(() => {
    if (!chiesto || (!dati && !errore)) return
    preso()
    if (dati?.disponibili && aperti.length < 3 && !attende) void mostra()
    else nodo.current!.focus()
  }, [chiesto, dati, errore])

  return (
    <section className="aiuti" aria-label="Aiuti" ref={nodo} tabIndex={-1}>
      <h2>Aiuti</h2>
      {errore && <p className="errore">{errore.message} {errore.codice !== 'prova_in_corso' && <button className="link" onClick={riprova}>Riprova</button>}</p>}
      {dati && !dati.disponibili && <p className="tenue">Per questo esercizio non ci sono ancora aiuti.</p>}
      {aperti.map((testo, i) => (
        <div key={i} className="aiuto" aria-live="polite" tabIndex={-1}><h3>{LIVELLI[i][0]}</h3><p>{testo}</p></div>
      ))}
      {dati?.disponibili && aperti.length < 3 && <button disabled={attende} onClick={() => void mostra()}>Mostra {LIVELLI[aperti.length][1]}</button>}
      {problema && <p className="errore" role="alert">{problema}</p>}
    </section>
  )
}
