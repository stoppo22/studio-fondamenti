import { useState } from 'react'
import type { Prova, SessioneConCodice } from './api'
import { useAvvio } from './Avvio'
import Codice from './Codice'
import { righeEsercizio } from './logica/esercizio'
import { useRichiesta } from './richiesta'

/** Due colonne. L'API si chiama solo quando si sceglie di vedere: la richiesta segna la soluzione come vista. */
export default function Soluzione({ sessione: s, prova, esercizio, tuttiPassati, vista }: {
  sessione: SessioneConCodice; prova: Prova; esercizio: string; tuttiPassati: boolean; vista(): void
}) {
  // una sessione ancora aperta risponde "soluzione chiusa" senza segnare niente: si chiede subito la frase
  const [mostra, setMostra] = useState(s.stato !== 'consegnata' || tuttiPassati || !!s.aiuti[esercizio]?.soluzione_vista)
  const [altra, setAltra] = useState(0)
  const avvio = useAvvio()
  const { dati, errore, secondi, riprova } = useRichiesta<{ codice: string; altre: string[] }>(mostra ? `/sessioni/${s.id}/soluzione/${esercizio}` : null)
  const usabile = prova.esercizi.find((e) => e.id === esercizio)?.verificato

  if (!mostra)
    return (
      <div className="vuoto-analisi">
        {avvio.nodo}
        <p>Dopo averla vista, rifare l’esercizio vale meno. Prima puoi riprovare da solo.</p>
        <div className="azioni">
          {usabile && <button className="primario" disabled={avvio.attende} onClick={() => void avvio.esercizio(prova.id, { esercizio })}>Riprova l’esercizio</button>}
          <button onClick={() => { setMostra(true); vista() }}>Mostra la soluzione</button>
        </div>
      </div>
    )
  if (errore)
    return (
      <div className="vuoto-analisi">
        <p role="alert">{errore.message}</p>
        {!['soluzione_chiusa', 'soluzione_assente', 'prova_in_corso'].includes(errore.codice ?? '') && <button onClick={riprova}>Riprova</button>}
      </div>
    )
  if (!dati) return <div className="vuoto-analisi"><p className="tenue" role="status">Carico la soluzione, {secondi} s</p></div>

  const ids = prova.esercizi.map((e) => e.id)
  const righe = s.codice.split(/\r?\n/)
  const mie = righeEsercizio(s.codice, ids, esercizio) ?? { da: 1, a: righe.length }
  const ufficiale = dati.altre[altra - 1] ?? dati.codice
  return (
    <div className="soluzione">
      <section aria-label="La tua">
        <div className="intesta"><h2>La tua</h2></div>
        <Codice codice={s.codice} da={mie.da} a={mie.a} pieno />
      </section>
      <section aria-label="Ufficiale">
        <div className="intesta">
          <h2>Ufficiale</h2>
          {dati.altre.length > 0 && [dati.codice, ...dati.altre].map((_, k) => (
            <button key={k} className="piccolo" aria-pressed={altra === k} onClick={() => setAltra(k)}>
              {k ? `Altra soluzione ${k}` : 'Principale'}
            </button>
          ))}
        </div>
        <Codice key={altra} codice={ufficiale} da={1} a={ufficiale.split(/\r?\n/).length} pieno nome="Soluzione ufficiale" />
      </section>
    </div>
  )
}
