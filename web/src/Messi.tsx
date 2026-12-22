import { data, ora } from './logica/formato'
import type { Messo } from './logica/copie'
import { Finestra } from './ui'

/** L'unico posto in cui si ritrovano i testi scartati e le copie non salvate di altre schede. */
export default function Messi({ testi, chiudi, rimetti }: { testi: Messo[]; chiudi(): void; rimetti?(codice: string): void }) {
  return (
    <Finestra titolo="Testi messi da parte" chiudi={chiudi}>
      <p className="tenue">Stanno solo in questo browser.</p>
      <ul className="messi">
        {testi.map((m) => (
          <li key={m.chiave}>
            <p>{data(m.quando)} alle {ora(m.quando)}, {m.origine === 'copia' ? 'non salvato, di un’altra scheda' : 'scartato'}</p>
            <details><summary>Leggi</summary><pre className="lungo">{m.codice}</pre></details>
            <button className="piccolo" onClick={() => void navigator.clipboard.writeText(m.codice)}>Copia</button>{' '}
            {rimetti && <button className="piccolo" onClick={() => rimetti(m.codice)}>Rimetti nell’editor</button>}
          </li>
        ))}
        {!testi.length && <li>Nessun testo.</li>}
      </ul>
      <div className="azioni"><button data-fuoco onClick={chiudi}>Chiudi</button></div>
    </Finestra>
  )
}
