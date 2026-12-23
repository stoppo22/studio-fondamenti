import { useEffect, useState, type KeyboardEvent as TastoReact } from 'react'
import { api, nomeProva, posta, type Prova, type SessioneConCodice, type Test } from './api'
import Confronto from './Confronto'
import { durata, numero, puntiEsame } from './logica/formato'
import { lancioSalvato } from './memoria'
import Passi from './Passi'
import Soluzione from './Soluzione'
import { Attesa, Finestra, Quadrati, Regolo, Tema, vai } from './ui'
import { tasti } from './logica/tasti'

const LINGUETTE = [['confronto', 'Confronto'], ['passo', 'Passo passo'], ['soluzione', 'Soluzione']] as const

export default function Analisi({ sid, test, linguetta }: { sid: string; test: string; linguetta?: string }) {
  const [dati, setDati] = useState<{ sessione: SessioneConCodice; prova: Prova } | null>(null)
  const [errore, setErrore] = useState('')
  const [giro, setGiro] = useState(0)
  const [aiuto, setAiuto] = useState(false)
  const scheda = LINGUETTE.find(([id]) => id === linguetta)?.[0] ?? 'confronto'
  const apri = (t: string, l: string = scheda) => vai(`/analisi/${sid}/${t}${l === 'confronto' ? '' : `/${l}`}`, true)

  useEffect(() => {
    let vivo = true
    ;(async () => {
      try {
        const sessione = await api<SessioneConCodice>(`/sessioni/${sid}`)
        const prova = await api<Prova>(`/prove/${sessione.prova_id}`)
        if (!vivo) return
        setDati({ sessione, prova })
        setErrore('')
      } catch (e) {
        if (vivo) setErrore((e as Error).message)
      }
    })()
    return () => { vivo = false }
  }, [sid, giro])

  const s = dati?.sessione
  const aperta = s?.stato === 'in_corso'
  const esercizi = dati?.prova.esercizi.filter((e) => !s!.esercizio || e.id === s!.esercizio) ?? []
  const suo = esercizi.find((e) => e.test.includes(test))
  // in un esercizio aperto gli esiti sono quelli dell'ultimo lancio, tenuti dal browser
  const lancio = aperta ? lancioSalvato(sid) : null
  const esito = (aperta ? lancio?.esito : s?.esito) ?? null
  // a sessione aperta si analizza il codice su cui ha girato grade.py, non l'ultimo salvato
  const versione = lancio?.esito.versione
  const risultato = (nome: string): Test => esito?.test.find((t) => t.nome === nome)
    ?? { nome, esercizio: '', punti: 0, massimo: 0, stato: 'non_eseguito', errore_tipo: null, messaggio: null, durata_ms: 0, riga: null }
  const scegli = (id: string) => {
    const e = esercizi.find((x) => x.id === id)
    if (!e?.test.length) return
    apri(e.test.find((t) => ['fallito', 'timeout'].includes(risultato(t).stato)) ?? e.test[0])
  }

  // il tempo di un esercizio aperto si conta anche qui
  const inEsercizio = aperta ? s!.esercizio : null
  useEffect(() => {
    if (!inEsercizio) return
    const batti = () => void posta(`/sessioni/${sid}/battito`, { esercizio: inEsercizio }).catch(() => {})
    batti()
    const tic = setInterval(batti, 5000)
    return () => clearInterval(tic)
  }, [sid, inEsercizio])

  useEffect(() => { if (dati) document.title = `${test}, ${nomeProva(dati.prova.id)}` }, [dati, test])
  useEffect(() => {
    const f = (e: KeyboardEvent) => {
      if (document.querySelector('dialog[open]')) return
      const cifra = /^Digit([1-7])$/.exec(e.code)?.[1]
      if ((e.metaKey || e.ctrlKey) && cifra) {
        e.preventDefault()
        if (esercizi[Number(cifra) - 1]) scegli(esercizi[Number(cifra) - 1].id)
      } else if (e.key === '?' && !(e.target as Element).closest('.monaco-editor, input, textarea, select')) {
        e.preventDefault()
        setAiuto(true)
      }
    }
    addEventListener('keydown', f, true)
    return () => removeEventListener('keydown', f, true)
  })

  const indietro = () => vai(aperta ? `/esame/${sid}` : `/report/${sid}`)
  if (errore || (dati && (!suo || (aperta && !s!.esercizio))))
    return (
      <main className="prove">
        <p className="errore" role="alert">
          {errore || (aperta && !s!.esercizio ? 'Durante una prova intera non puoi vedere confronti e passi.' : 'Questo test non esiste.')}
        </p>
        {errore && <><button onClick={() => { setErrore(''); setGiro(giro + 1) }}>Riprova</button>{' '}</>}
        <button onClick={errore ? () => vai('/prove') : indietro}>{errore ? 'Torna alle prove' : 'Torna indietro'}</button>
      </main>
    )
  if (!dati || !s || !suo) return <main className="prove"><Attesa /></main>

  const punti = esito && puntiEsame(esito)
  const frecce = (e: TastoReact) => {
    if (scheda === 'passo') return
    const d = e.key === 'ArrowRight' ? 1 : e.key === 'ArrowLeft' ? -1 : 0
    const k = LINGUETTE.findIndex(([id]) => id === scheda)
    if (!d) return
    e.preventDefault()
    const j = (k + d + 3) % 3
    apri(test, LINGUETTE[j][0])
    ;(e.currentTarget.children[j] as HTMLElement).focus()
  }
  return (
    <div className="schermata analisi">
      <header className="testa">
        <Regolo soglia={s.esercizio ? Infinity : dati.prova.soglia} aperto={suo.id} scegli={scegli} tasto={tasti('⌃')}
          esercizi={esercizi.map((e) => ({ id: e.id, massimo: e.massimo, presi: punti && esito!.test.some((t) => t.esercizio === e.id && t.stato !== 'non_eseguito') ? (punti.get(e.id) ?? 0) : null }))} />
        <div className="ora"><b>{durata(s.trascorso_s)}</b><span>{nomeProva(dati.prova.id).split('/').at(-1)}</span></div>
      </header>
      <div className="linguette barra-analisi">
        <button className="piccolo" onClick={indietro}>{aperta ? 'Torna all’esercizio' : 'Torna al report'}</button>
        <nav aria-label={`Test di ${suo.id}`}>
          {suo.test.map((nome, k) => (
            <button key={nome} className="scelta-test" aria-current={nome === test || undefined} aria-label={`Test ${k + 1}, ${nome}`}
              onClick={() => apri(nome)}>
              <Quadrati test={[risultato(nome)]} /> {numero(k + 1)}
            </button>
          ))}
        </nav>
        <div role="tablist" aria-label="Analisi" onKeyDown={frecce}>
          {LINGUETTE.map(([id, nome]) => (
            <button key={id} role="tab" aria-selected={scheda === id} onClick={() => apri(test, id)}>{nome}</button>
          ))}
        </div>
        <button className="piccolo fine-riga" aria-label="Scorciatoie e tema" onClick={() => setAiuto(true)}>?</button>
      </div>
      <main className="contenuto" role="tabpanel" aria-label={LINGUETTE.find(([id]) => id === scheda)![1]}>
        {scheda === 'confronto' ? <div className="scorre"><Confronto sid={sid} test={test} versione={versione} tasti /></div>
          : scheda === 'passo' ? <Passi sid={sid} test={test} versione={versione} codice={(versione !== undefined && lancio?.codice) || s.codice} />
            : <Soluzione key={suo.id} sessione={s} prova={dati.prova} esercizio={suo.id}
              tuttiPassati={suo.test.every((t) => risultato(t).stato === 'ok')}
              vista={() => setDati({ ...dati, sessione: { ...s, aiuti: { ...s.aiuti, [suo.id]: { livello: s.aiuti[suo.id]?.livello ?? 0, soluzione_vista: new Date().toISOString() } } } })} />}
      </main>
      {aiuto && (
        <Finestra titolo="Scorciatoie e impostazioni" chiudi={() => setAiuto(false)}>
          <dl>
            {[['⌃1-7', 'vai all’esercizio'], ['N, ⇧N', 'differenza successiva, precedente'], ['← →', 'passo indietro, avanti (linguette: cambia)'],
              ['⇧← ⇧→', 'stesso livello, senza entrare nelle chiamate'], ['Home, End', 'primo e ultimo passo'], ['?', 'questo elenco']]
              .map(([k, v]) => <div key={k}><dt><kbd>{tasti(k)}</kbd></dt><dd>{v}</dd></div>)}
          </dl>
          <Tema />
          <div className="azioni"><button data-fuoco onClick={() => setAiuto(false)}>Chiudi</button></div>
        </Finestra>
      )}
    </div>
  )
}
