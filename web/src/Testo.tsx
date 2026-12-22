import type { Esercizio } from './api'
import { punti } from './logica/formato'
import { blocchi, senzaTitolo } from './logica/testo'

export default function Testo({ esercizio }: { esercizio: Esercizio }) {
  return (
    <article>
      <h1>{esercizio.id} <span>{punti(esercizio.massimo)}{esercizio.ricorsivo ? ', ricorsivo' : ''}</span></h1>
      {esercizio.firma && (
        <pre className="firma">{esercizio.firma.split(/(-> .*)/).map((p, i) => i % 2 ? <span key={i}>{p}</span> : p)}</pre>
      )}
      {blocchi(senzaTitolo(esercizio.testo, esercizio.id)).map((b, i) =>
        b.tipo === 'vuota' ? <div key={i} className="vuota" />
          : b.tipo === 'prosa' ? <p key={i} className={b.rientro ? 'rientro' : undefined}>{b.testo}</p>
            : b.tipo === 'disegno' ? <pre key={i} className="disegno" tabIndex={0}>{b.testo}</pre>
              : <pre key={i} className="codice">{b.testo.split('\n').map((r, j) => {
                // le righe che vanno a capo rientrano di 4 rispetto alla loro
                const n = `${r.length - r.trimStart().length + 4}ch`
                return <span key={j} style={{ paddingLeft: n, textIndent: `-${n}` }}>{`${r}\n`}</span>
              })}</pre>)}
    </article>
  )
}
