import type { Esercizio } from './api'
import { punti } from './logica/formato'
import { blocchi } from './logica/testo'

export default function Testo({ esercizio }: { esercizio: Esercizio }) {
  return (
    <article>
      <h1>{esercizio.id} <span>{punti(esercizio.massimo)}{esercizio.ricorsivo ? ', ricorsivo' : ''}</span></h1>
      {esercizio.firma && <pre className="firma">{esercizio.firma}</pre>}
      {blocchi(esercizio.testo).map((b, i) =>
        b.tipo === 'vuota' ? <div key={i} className="vuota" />
          : b.tipo === 'prosa' ? <p key={i} className={b.rientro ? 'rientro' : undefined}>{b.testo}</p>
            : <pre key={i} tabIndex={0}>{b.testo}</pre>)}
    </article>
  )
}
