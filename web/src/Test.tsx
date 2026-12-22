import type { Esito, Test } from './api'
import { numero } from './logica/formato'
import { Lungo, Quadrati } from './ui'

export function messaggioTimeout(esito: Esito): string | null {
  const bloccati = esito.test.filter((t) => t.stato === 'timeout').map((t) => t.nome)
  if (!bloccati.length) return esito.tipo === 'timeout' ? (esito.errore?.messaggio ?? 'Tempo massimo superato.') : null
  return `${bloccati.join(', ')} non ${bloccati.length > 1 ? 'finiscono' : 'finisce'} entro 10 s.`
    + (esito.ricostruito ? ' Gli altri test sono stati rieseguiti uno alla volta.' : '')
}

/** Errore che riguarda tutta la prova, con il collegamento alla riga quando c'è un editor. */
export function ErroreGenerale({ esito, vaiAllaRiga }: { esito: Esito; vaiAllaRiga?(riga: number): void }) {
  const tempo = messaggioTimeout(esito)
  const e = esito.errore
  return (
    <>
      {tempo && <p className="errore">{tempo}</p>}
      {e && esito.tipo !== 'timeout' && esito.tipo !== 'dati_mancanti' && (
        <div className="errore">
          <b>{e.tipo}</b>
          {e.riga !== null && (vaiAllaRiga
            ? <> alla <button className="link" onClick={() => vaiAllaRiga(e.riga!)}>riga {e.riga}</button></>
            : <> alla riga {e.riga}</>)}
          <Lungo testo={e.messaggio} />
          {esito.tipo === 'errore_import' && <p>Nessun test è stato eseguito.</p>}
        </div>
      )}
      {esito.non_ricorsivi.length > 0 && esito.totale_severo !== null && esito.totale_severo !== esito.totale && (
        <p className="errore">
          {esito.non_ricorsivi.join(', ')} non {esito.non_ricorsivi.length > 1 ? 'sono ricorsivi' : 'è ricorsivo'}.
          All’esame prenderesti {numero(esito.totale_severo)}, non {numero(esito.totale)}.
        </p>
      )}
    </>
  )
}

export function Falliti({ test }: { test: Test[] }) {
  return (
    <>
      {test.filter((t) => t.stato === 'fallito' || t.stato === 'timeout').map((t) => (
        <div key={t.nome} className="caso">
          <p><code>{t.nome}</code> <span className="tenue">{t.errore_tipo ?? (t.stato === 'timeout' ? 'bloccato' : 'fallito')}</span></p>
          {t.messaggio && <Lungo testo={t.messaggio} />}
        </div>
      ))}
    </>
  )
}

export function Grezzo({ esito }: { esito: Esito }) {
  return (
    <details className="grezzo">
      <summary>Output di grade.py{esito.output_troncato ? ' (troncato)' : ''}</summary>
      <Lungo testo={esito.output || '(nessun output)'} />
    </details>
  )
}

export function PannelloTest({ esito, ids, nonSvolti, vaiAllaRiga }: {
  esito: Esito; ids: string[]; nonSvolti: Set<string>; vaiAllaRiga(riga: number): void
}) {
  return (
    <div className="pannello-test">
      <p><b>{numero(esito.totale)} su {numero(esito.massimo)} punti</b>{esito.ricostruito && ', voto ricostruito'}</p>
      {esito.tipo === 'dati_mancanti' && <p className="errore">Compila nome, cognome e matricola: senza, il voto è zero.</p>}
      <ErroreGenerale esito={esito} vaiAllaRiga={vaiAllaRiga} />
      {ids.map((id) => {
        const test = esito.test.filter((t) => t.esercizio === id)
        const saltato = nonSvolti.has(id)
        return (
          <section key={id}>
            <h3>{id} <Quadrati test={test} nonSvolto={saltato} /> {saltato && <span className="tenue">non svolto</span>}</h3>
            {!saltato && <Falliti test={test} />}
          </section>
        )
      })}
      <Grezzo esito={esito} />
    </div>
  )
}
