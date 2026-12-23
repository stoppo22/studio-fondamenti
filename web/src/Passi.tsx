import { useEffect, useMemo, useRef, useState, type ReactNode } from 'react'
import type { Traccia } from './api'
import Albero from './Albero'
import Codice from './Codice'
import { numero } from './logica/formato'
import { cambiate, chiamate, nascita, partenza, RIENTRO_MASSIMO, stessoLivello, visibili } from './logica/passi'
import { useRichiesta } from './richiesta'
import { tasti } from './logica/tasti'

const ALTA = 22
const migliaia = (n: number) => n.toLocaleString('it-IT', { useGrouping: 'always' })

export default function Passi({ sid, test, codice, versione }: { sid: string; test: string; codice: string; versione?: number }) {
  const { dati, errore, secondi, riprova } = useRichiesta<Traccia>(`/sessioni/${sid}/passi/${test}${versione === undefined ? '' : `?versione=${versione}`}`)
  if (errore)
    return <div className="vuoto-analisi"><p className="errore" role="alert">{errore.message}</p><button onClick={riprova}>Riprova</button></div>
  if (!dati) return <div className="vuoto-analisi"><p className="tenue" role="status">Rieseguo {test} passo passo, {secondi} s</p></div>
  if (!dati.passi.length)
    return <div className="vuoto-analisi"><p>Non ci sono passi da mostrare: il codice non arriva a eseguire {dati.funzione}.</p></div>
  return <Traccia_ key={test} t={dati} codice={codice} />
}

function Traccia_({ t, codice }: { t: Traccia; codice: string }) {
  const [i, setI] = useState(() => partenza(t))
  const [scelti, setScelti] = useState<Set<number>>(new Set())
  const ultimo = t.passi.length - 1
  const passo = t.passi[i]
  const va = (j: number) => setI(Math.min(ultimo, Math.max(0, j)))
  const righe = useMemo(() => codice.split(/\r?\n/).length, [codice])
  const nate = useMemo(() => nascita(t), [t])
  const stampato = useMemo(() => Array.from(t.stampato), [t])

  useEffect(() => {
    const f = (e: KeyboardEvent) => {
      if (e.metaKey || e.ctrlKey || e.altKey || document.querySelector('dialog[open]')) return
      // nelle linguette e nelle finestre di scelta le frecce hanno già il loro significato
      if ((e.target as Element).closest?.('select, .albero')) return
      const livello = (verso: 1 | -1) => setI((k) => stessoLivello(t.passi, t.frame, k, verso))
      const azione = e.key === 'ArrowRight' ? () => (e.shiftKey ? livello(1) : setI((k) => Math.min(ultimo, k + 1)))
        : e.key === 'ArrowLeft' ? () => (e.shiftKey ? livello(-1) : setI((k) => Math.max(0, k - 1)))
          : e.key === 'Home' ? () => setI(0) : e.key === 'End' ? () => setI(ultimo) : null
      if (!azione) return
      e.preventDefault()
      e.stopPropagation()
      azione()
    }
    addEventListener('keydown', f, true)
    return () => removeEventListener('keydown', f, true)
  }, [t])

  const frame = t.frame.find((f) => f.id === passo.frame)
  const nuove = cambiate(t, i)
  const variabili = Object.entries(passo.var)
  const nodoCorrente = variabili.map(([, v]) => t.valori[v]?.nodo).find((n) => n !== null && n !== undefined)
  const albero = passo.albero === null ? null : t.alberi[passo.albero]
  const uscito = passo.evento === 'ritorno' && frame && frame.ritorno !== null ? t.valori[frame.ritorno] : null
  return (
    <div className="passi">
      {(t.fine === 'passi' || t.fine === 'tempo') && (
        <p className="avviso">{t.fine === 'passi' ? `Vedi i primi ${migliaia(t.passi.length)} passi: il codice ne fa molti di più.`
          : `Il codice ci mette troppo: vedi i ${migliaia(t.passi.length)} passi fatti prima che scadesse il tempo.`}</p>
      )}
      {t.fine === 'eccezione' && nate === null && <p className="avviso">La traccia si ferma dove il codice solleva l’eccezione: sei all’ultimo passo registrato.</p>}
      <div className="passi-corpo">
        <Codice codice={codice} da={1} a={righe} corrente={passo.riga} pieno nome="program.py" />
        <div className="stato">
          <section aria-label="Variabili" className="variabili">
            <p className="testata">Variabili di {frame?.funzione} {passo.evento === 'ritorno' ? '(sta uscendo)' : passo.evento === 'eccezione' ? <span className="errore">(eccezione{frame?.eccezione ? `: ${frame.eccezione}` : ''})</span> : ''}</p>
            <table>
              <tbody>
                {variabili.map(([nome, v]) => (
                  <tr key={nome} className={nuove.has(nome) ? 'nuova' : undefined}>
                    <th scope="row">{nome}{nuove.has(nome) && <span className="nascosto"> appena cambiata</span>}</th>
                    <td className="tenue">{t.valori[v]?.tipo}</td>
                    <td><code>{t.valori[v]?.testo}</code></td>
                  </tr>
                ))}
                {uscito && <tr className="nuova"><th scope="row">ritorna</th><td className="tenue">{uscito.tipo}</td><td><code>{uscito.testo}</code></td></tr>}
                {!variabili.length && !uscito && <tr><td className="tenue">Nessuna variabile.</td></tr>}
              </tbody>
            </table>
          </section>
          <Chiamate t={t} i={i} nate={nate} scelti={scelti}
            ribalta={(id) => setScelti((s) => { const n = new Set(s); if (!n.delete(id)) n.add(id); return n })} va={va} />
          {t.alberi.length > 0 && (
            <section aria-label="Albero dei dati" className="dati-albero">
              <p className="testata">Albero dei dati</p>
              {albero ? <Albero albero={albero} nome="Albero dei dati" corrente={nodoCorrente} />
                : <p className="tenue">A questo passo non c’è ancora un albero.</p>}
            </section>
          )}
          {t.stampato && (
            <section aria-label="Testo stampato" className="stampato">
              <p className="testata">Testo stampato</p>
              <pre className="lungo" tabIndex={0}>{stampato.slice(0, passo.stampato).join('') || ' '}</pre>
            </section>
          )}
        </div>
      </div>
      <div className="cursore">
        <input type="range" min={0} max={ultimo} value={i} aria-label="Passo" aria-valuetext={`Passo ${i + 1} di ${ultimo + 1}`}
          onChange={(e) => va(Number(e.target.value))} />
        <b>Passo {migliaia(i + 1)} di {migliaia(ultimo + 1)}</b>
        <button onClick={() => va(0)} disabled={i === 0} title="Home">Inizio</button>
        <button onClick={() => va(i - 1)} disabled={i === 0} title={tasti('← (⇧← stesso livello)')}>Indietro</button>
        <button onClick={() => va(i + 1)} disabled={i === ultimo} title={tasti('→ (⇧→ stesso livello)')}>Avanti</button>
        <button onClick={() => va(ultimo)} disabled={i === ultimo} title="End">Fine</button>
        <span className="tenue">{numero(t.frame.length)} {t.frame.length === 1 ? 'chiamata' : 'chiamate'}. {tasti('⇧← ⇧→')} restano allo stesso livello.</span>
      </div>
    </div>
  )
}

/** Elenco rientrato; si disegnano solo le righe visibili. */
function Chiamate({ t, i, nate, scelti, ribalta, va }: {
  t: Traccia; i: number; nate: number | null; scelti: Set<number>; ribalta(id: number): void; va(j: number): void
}) {
  const righe = useMemo(() => chiamate(t.frame, i, scelti), [t, i, scelti])
  const [scorso, setScorso] = useState(0)
  const [altezza, setAltezza] = useState(240)
  const nodo = useRef<HTMLDivElement>(null)
  const attiva = t.passi[i].frame
  const dove = righe.findIndex((r) => r.f.id === attiva)
  const colpevole = nate !== null && i >= nate ? t.passi[nate].frame : null

  useEffect(() => {
    const o = new ResizeObserver(([e]) => setAltezza(e.contentRect.height))
    o.observe(nodo.current!)
    return () => o.disconnect()
  }, [])
  // la chiamata attiva resta in vista
  useEffect(() => {
    const n = nodo.current!
    if (dove < 0) return
    const y = dove * ALTA
    if (y < n.scrollTop || y + ALTA > n.scrollTop + n.clientHeight) n.scrollTop = y - n.clientHeight / 2
    setScorso(n.scrollTop)
  }, [dove])

  const { da, a } = visibili(scorso, altezza, ALTA, righe.length)
  const pezzo: ReactNode[] = righe.slice(da, a).map((r, k) => {
    const finita = r.f.a !== null && r.f.a <= i && r.f.ritorno !== null
    const scritta = `${r.f.funzione}(${r.f.argomenti})${finita ? ` = ${t.valori[r.f.ritorno!]?.testo}` : ''}`
    return (
      <li key={r.f.id} style={{ top: (da + k) * ALTA, paddingLeft: 4 + Math.min(r.prof, RIENTRO_MASSIMO) * 12 }}
        className={`${r.f.id === attiva ? 'attiva' : ''}${r.f.id === colpevole ? ' colpevole' : ''}`}>
        {r.figli > 0 ? <button className="piega" aria-expanded={!r.chiuso} aria-label={`${r.chiuso ? 'Apri' : 'Chiudi'} ${r.f.funzione}(${r.f.argomenti})`}
          onClick={() => ribalta(r.f.id)}>{r.chiuso ? '▸' : '▾'}</button> : <span className="piega" />}
        <button className="chiamata-riga" aria-current={r.f.id === attiva || undefined} title={scritta} onClick={() => va(r.f.da)}>
          {r.prof > RIENTRO_MASSIMO && <span className="tenue">{r.prof + 1}. </span>}
          {/* si accorciano prima gli argomenti: il ritorno si vede */}
          <span>{r.f.funzione}(</span><span className="argomenti">{r.f.argomenti}</span><span>)</span>
          {finita && <span className="ritorno"> = {t.valori[r.f.ritorno!]?.testo}</span>}
          {r.f.id === colpevole && <span className="ritorno"> {r.f.eccezione}</span>}
          {r.chiuso && <span className="tenue"> {r.figli} dentro</span>}
        </button>
      </li>
    )
  })
  return (
    <section aria-label="Albero delle chiamate" className="chiamate">
      <p className="testata">Chiamate</p>
      <div ref={nodo} onScroll={(e) => setScorso(e.currentTarget.scrollTop)}>
        <ul style={{ height: righe.length * ALTA }}>{pezzo}</ul>
      </div>
    </section>
  )
}
