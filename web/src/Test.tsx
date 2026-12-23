import type { ReactNode } from 'react'
import type { Esito, Test } from './api'
import { numero, puntiEsame, raggruppa, scontato } from './logica/formato'
import { Lungo, Quadrati } from './ui'
import { tasti } from './logica/tasti'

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
      {scontato(esito) && <p className="errore">{fraseSevera(esito)}</p>}
    </>
  )
}

export const fraseSevera = (e: Esito) =>
  `grade.py dice ${numero(e.totale)} perché ha DEBUG = True, ma ${e.non_ricorsivi.join(', ')} non ${e.non_ricorsivi.length > 1 ? 'sono ricorsivi' : 'è ricorsivo'}.`

type Dettagli = { analisi?(nome: string): void; sotto?(nome: string): ReactNode }

/** Con `sotto` (modalità esercizio) ogni test fallito sta per conto suo, col suo confronto. */
export function Falliti({ test, vaiAllaRiga, analisi, sotto }: { test: Test[]; vaiAllaRiga?(riga: number): void } & Dettagli) {
  const gruppi = sotto
    ? test.filter((t) => t.stato === 'fallito' || t.stato === 'timeout').map((t) => ({ ...t, nomi: [t.nome] }))
    : raggruppa(test)
  return (
    <>
      {gruppi.map((t) => (
        <div key={t.nome} className="caso">
          <p>
            {analisi && !sotto
              ? t.nomi.map((n, i) => <span key={n}>{i > 0 && ', '}<button className="link" onClick={() => analisi(n)} aria-label={`Analizza ${n}`}><code>{n}</code></button></span>)
              : <code>{t.nomi.join(', ')}</code>}{t.nomi.length > 1 && ` (${t.nomi.length} test)`}{' '}
            {/* col confronto sotto, tipo e riga li dice lui */}
            {!sotto && <span className="tenue">{t.errore_tipo ?? (t.stato === 'timeout' ? 'bloccato' : 'fallito')}</span>}
            {!sotto && t.riga != null && (vaiAllaRiga
              ? <> <button className="link" onClick={() => vaiAllaRiga(t.riga!)}>riga {t.riga}</button></>
              : <span className="tenue"> riga {t.riga}</span>)}
            {sotto && analisi && <> <button className="piccolo" aria-label={`Passo passo di ${t.nome}`} onClick={() => analisi(t.nome)}>Passo passo</button></>}
          </p>
          {sotto ? sotto(t.nome) : t.messaggio && <Lungo testo={t.messaggio} />}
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

export function PannelloTest({ esito, ids, nonSvolti, vaiAllaRiga, analisi, sotto, vecchio }: {
  esito: Esito; ids: string[]; nonSvolti: Set<string>; vaiAllaRiga(riga: number): void; vecchio?: boolean
} & Dettagli) {
  const voto = [...puntiEsame(esito).values()].reduce((s, x) => s + x, 0)
  return (
    <div className="pannello-test">
      {vecchio && <p role="status">Il codice è cambiato dopo questi test. Rilancia con {tasti('⌘↵')}.</p>}
      <p><b>{numero(scontato(esito) ? esito.totale_severo! : voto)} su {numero(esito.massimo)} punti</b>{esito.ricostruito && ', voto ricostruito'}</p>
      {esito.tipo === 'dati_mancanti' && <p className="errore">Compila nome, cognome e matricola: senza, il voto è zero.</p>}
      <ErroreGenerale esito={esito} vaiAllaRiga={vaiAllaRiga} />
      {ids.map((id) => {
        const test = esito.test.filter((t) => t.esercizio === id)
        const saltato = nonSvolti.has(id)
        return (
          <section key={id}>
            <h3>{id} <Quadrati test={test} nonSvolto={saltato} /> {saltato ? <span className="tenue">non svolto</span>
              : scontato(esito) && esito.non_ricorsivi.includes(id) && <span className="errore">non ricorsivo: punti persi</span>}</h3>
            {!saltato && <Falliti test={test} vaiAllaRiga={vaiAllaRiga} analisi={analisi} sotto={sotto} />}
          </section>
        )
      })}
      <Grezzo esito={esito} />
    </div>
  )
}
