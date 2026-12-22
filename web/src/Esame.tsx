import { useEffect, useReducer, useRef, useState, type KeyboardEvent as TastoReact, type PointerEvent } from 'react'
import { api, ErroreApi, nomeProva, posta, urlFile, type FileLavoro, type Prova, type Sessione, type SessioneConCodice, type Esito } from './api'
import { Coda } from './logica/coda'
import { datiCompilati, esercizioAlRigo, nonSvolti, rigaCorpo, soloPass } from './logica/esercizio'
import { durata, numero, ora, punti } from './logica/formato'
import { dimenticaLancio, lancioSalvato, memoria, salvaLancio, type Lancio } from './memoria'
import { monaco, preparaTema } from './monaco'
import Terminale from './Terminale'
import Testo from './Testo'
import { PannelloTest } from './Test'
import { Attesa, Finestra, Regolo, Tema, vai } from './ui'

const IMMAGINE = /\.(png|jpe?g|gif|bmp|webp)$/i
const dopo = (ms: number) => new Promise((r) => setTimeout(r, ms))
const ricordato = (chiave: string, base: number) => Number(localStorage.getItem(chiave) ?? base) || base

/** Barra di ridimensionamento, anche da tastiera. */
function Divisore({ verso, valore, cambia, min, max, nome }: {
  verso: 'x' | 'y'; valore: number; cambia(v: number): void; min: number; max: number; nome: string
}) {
  const stringi = (v: number) => cambia(Math.min(max, Math.max(min, Math.round(v))))
  const giu = (e: PointerEvent<HTMLDivElement>) => {
    const inizio = verso === 'x' ? e.clientX : e.clientY
    const da = valore
    const nodo = e.currentTarget
    nodo.setPointerCapture(e.pointerId)
    nodo.onpointermove = (m) => stringi(da + (verso === 'x' ? m.clientX - inizio : inizio - m.clientY))
    nodo.onpointerup = () => (nodo.onpointermove = null)
  }
  const tasto = (e: TastoReact) => {
    const passo = { ArrowRight: 16, ArrowLeft: -16, ArrowUp: 16, ArrowDown: -16 }[e.key]
    if (!passo || (verso === 'x') !== /Left|Right/.test(e.key)) return
    e.preventDefault()
    stringi(valore + passo)
  }
  return (
    <div className={`divisore ${verso}`} role="separator" tabIndex={0} aria-label={nome} aria-valuenow={valore}
      aria-valuemin={min} aria-valuemax={max} aria-orientation={verso === 'x' ? 'vertical' : 'horizontal'}
      onPointerDown={giu} onKeyDown={tasto} />
  )
}

type Vista = { percorso: string; immagine?: boolean }

export default function Esame({ sid }: { sid: string }) {
  const [, ridisegna] = useReducer((x: number) => x + 1, 0)
  const [dati, setDati] = useState<{ prova: Prova; sessione: SessioneConCodice } | null>(null)
  const [erroreCarico, setErroreCarico] = useState('')
  const [spento, setSpento] = useState(false)
  const [avviso, setAvviso] = useState('')
  const [aperto, setAperto] = useState<string | null>(null)
  const [file, setFile] = useState<FileLavoro[]>([])
  const [vista, setVista] = useState<Vista>({ percorso: 'program.py' })
  const [grande, setGrande] = useState(false)
  const [sotto, setSotto] = useState<'terminale' | 'test'>('terminale')
  const [fuocoTerm, setFuocoTerm] = useState(0)
  const [lancio, setLancio] = useState<Lancio | null>(() => lancioSalvato(sid))
  const [inEsecuzione, setInEsecuzione] = useState<number | null>(null)
  const [consegna, setConsegna] = useState<null | { da?: number; errore?: string }>(null)
  const [aiuto, setAiuto] = useState(false)
  const [testoVisibile, setTestoVisibile] = useState(true)
  const [larghezza, setLarghezza] = useState(() => ricordato('larghezzaTesto', 468))
  const [altezza, setAltezza] = useState(() => ricordato('altezzaSotto', 236))
  const [corpo, setCorpo] = useState(() => ricordato('corpoCodice', 14))

  const nodoEditor = useRef<HTMLDivElement>(null)
  const editor = useRef<monaco.editor.IStandaloneCodeEditor>(null)
  const programma = useRef<monaco.editor.ITextModel>(null)
  const coda = useRef<Coda>(null)
  const orologio = useRef({ trascorso: 0, alle: Date.now(), durata: 10800 })
  const apertoRef = useRef<string | null>(null)
  const ids = useRef<string[]>([])
  const battendo = useRef(false)
  const ultimoBattito = useRef(0)
  const spentoRef = useRef(false)
  const vistaRef = useRef('program.py')
  const statoEditor = useRef<monaco.editor.ICodeEditorViewState | null>(null)

  /** Secondi rimasti: tra un battito e l'altro scorre in locale, al massimo 90 s (oltre, il server non li conta). */
  const rimasto = () => {
    const o = orologio.current
    return o.durata - o.trascorso - Math.min(90, (Date.now() - o.alle) / 1000)
  }
  const collegato = (ok: boolean) => {
    spentoRef.current = !ok
    setSpento(!ok)
  }

  async function batti() {
    if (battendo.current || !coda.current) return
    battendo.current = true
    ultimoBattito.current = Date.now()
    try {
      // prima della consegna automatica l'ultimo testo dev'essere sul server
      if (rimasto() < 10) await Promise.race([coda.current.salva(), dopo(4000)])
      const r = await posta<{ trascorso_s: number; durata_s: number; stato: Sessione['stato'] }>(
        `/sessioni/${sid}/battito`, { esercizio: apertoRef.current })
      orologio.current = { trascorso: r.trascorso_s, durata: r.durata_s, alle: Date.now() }
      collegato(true)
      if (r.stato === 'consegnata') { dimenticaLancio(sid); vai(`/report/${sid}`) }
      if (r.stato === 'abbandonata') vai('/')
    } catch (e) {
      const x = e as ErroreApi
      if (x.codice === 'server_spento') collegato(false)
      else setAvviso(x.message)
    } finally {
      battendo.current = false
    }
  }

  // caricamento, editor, coda dei salvataggi
  useEffect(() => {
    let vivo = true
    const via: (() => void)[] = []
    ;(async () => {
      try {
        const sessione = await api<SessioneConCodice>(`/sessioni/${sid}`)
        if (!vivo) return
        if (sessione.stato === 'consegnata') return vai(`/report/${sid}`)
        if (sessione.stato === 'abbandonata') return vai('/')
        const [prova, elenco] = await Promise.all([
          api<Prova>(`/prove/${sessione.prova_id}`),
          api<FileLavoro[]>(`/sessioni/${sid}/file`),
          // l'editor misura i caratteri: devono esserci prima
          document.fonts.load('14px "JetBrains Mono Variable"'),
        ])
        if (!vivo) return
        document.title = nomeProva(prova.id)
        ids.current = prova.esercizi.map((e) => e.id)
        orologio.current = { trascorso: sessione.trascorso_s, durata: sessione.durata_s, alle: Date.now() }
        const c = new Coda({
          invia: (codice, versione) => api(`/sessioni/${sid}/codice`, { metodo: 'PUT', corpo: { codice, versione }, attesa: 10000 })
            .then((r) => { collegato(true); return r as { versione: number; salvato_il: string } },
              (e: ErroreApi) => { if (e.codice === 'server_spento') collegato(false); throw e }),
          rileggi: () => api<SessioneConCodice>(`/sessioni/${sid}`, { attesa: 10000 }),
          memoria: memoria(sid),
          cambiato: ridisegna,
        })
        const testo = c.avvia(sessione)
        coda.current = c
        programma.current = monaco.editor.createModel(testo, 'python')
        setFile(elenco)
        setDati({ prova, sessione })
      } catch (e) {
        if (vivo) setErroreCarico((e as Error).message)
      }
    })()
    const salva = () => void coda.current?.salva()
    const nascosta = () => document.hidden && salva()
    addEventListener('blur', salva)
    addEventListener('pagehide', salva)
    document.addEventListener('visibilitychange', nascosta)
    via.push(() => {
      removeEventListener('blur', salva)
      removeEventListener('pagehide', salva)
      document.removeEventListener('visibilitychange', nascosta)
    })
    return () => {
      vivo = false
      via.forEach((f) => f())
      salva()
      coda.current?.ferma()
      editor.current?.getModel()?.dispose()
      programma.current?.dispose()
      editor.current?.dispose()
    }
  }, [sid])

  useEffect(() => {
    if (!dati) return
    const viaTema = preparaTema()
    const ed = monaco.editor.create(nodoEditor.current!, {
      model: programma.current, fontFamily: '"JetBrains Mono Variable", monospace', fontSize: corpo,
      lineHeight: Math.round(corpo * 1.5), fontLigatures: false, minimap: { enabled: false }, tabSize: 4,
      insertSpaces: true, detectIndentation: false, automaticLayout: true, wordBasedSuggestions: 'currentDocument',
      scrollBeyondLastLine: false, stickyScroll: { enabled: false }, matchBrackets: 'always',
      bracketPairColorization: { enabled: false }, fixedOverflowWidgets: true, padding: { top: 8 },
      ariaLabel: 'program.py', overviewRulerLanes: 0,
    })
    editor.current = ed
    // Esc lascia l'editor, così Tab torna a muoversi tra i controlli
    ed.addCommand(monaco.KeyCode.Escape, () => document.querySelector<HTMLElement>('.linguette [aria-selected=true]')?.focus(),
      '!suggestWidgetVisible && !findWidgetVisible && !editorHasSelection && !editorHasMultipleSelections')
    const segui = () => {
      if (ed.getModel() !== programma.current) return
      const id = esercizioAlRigo(programma.current!.getValue(), ids.current, ed.getPosition()?.lineNumber ?? 1)
      apertoRef.current = id
      setAperto(id)
    }
    const s1 = ed.onDidChangeCursorPosition(segui)
    const s2 = programma.current!.onDidChangeContent(() => {
      coda.current!.modifica(programma.current!.getValue(), rimasto() <= 10)
      segui()
      ridisegna()
    })
    ed.focus()
    void batti()
    const tic = setInterval(() => {
      const quanto = Date.now() - ultimoBattito.current
      if (quanto >= 5000 || (rimasto() <= 0 && quanto >= 1000)) void batti()
      ridisegna()
    }, 500)
    return () => {
      clearInterval(tic)
      s1.dispose()
      s2.dispose()
      viaTema()
    }
  }, [dati])

  const finito = !!dati && rimasto() <= 0 && !spento
  const bloccato = finito || consegna?.da !== undefined || coda.current?.stato === 'chiusa'
  useEffect(() => {
    editor.current?.updateOptions({ readOnly: bloccato || vista.percorso !== 'program.py', fontSize: corpo, lineHeight: Math.round(corpo * 1.5) })
  }, [bloccato, vista, corpo, dati])

  const esercizio = dati?.prova.esercizi.find((e) => e.id === aperto) ?? dati?.prova.esercizi[0]

  const aggiornaFile = () => api<FileLavoro[]>(`/sessioni/${sid}/file`).then(setFile, () => {})
  useEffect(() => { if (dati) void aggiornaFile() }, [esercizio?.id])

  async function apri(percorso: string) {
    const ed = editor.current
    if (!ed) return
    if (vistaRef.current === 'program.py') statoEditor.current = ed.saveViewState()
    vistaRef.current = percorso
    const vecchio = ed.getModel()
    const mostra = (modello: monaco.editor.ITextModel) => {
      ed.setModel(modello)
      if (vecchio && vecchio !== programma.current && vecchio !== modello) vecchio.dispose()
    }
    setGrande(false)
    if (percorso === 'program.py') {
      mostra(programma.current!)
      ed.restoreViewState(statoEditor.current)
      return setVista({ percorso })
    }
    void aggiornaFile()
    if (IMMAGINE.test(percorso)) return setVista({ percorso, immagine: true })
    let testo: string
    const byte = file.find((f) => f.percorso === percorso)?.byte ?? 0
    try {
      if (byte > 2_000_000) testo = `File di ${byte} byte: troppo grande per mostrarlo qui. Leggilo dal terminale.`
      else {
        const r = await fetch(urlFile(sid, percorso))
        if (!r.ok) throw new Error()
        testo = await r.text()
      }
    } catch {
      testo = 'Non riesco a leggere il file.'
    }
    if (vistaRef.current !== percorso) return
    const precedente = ed.getModel()
    ed.setModel(monaco.editor.createModel(testo, percorso.endsWith('.py') ? 'python' : 'plaintext'))
    if (precedente && precedente !== programma.current) precedente.dispose()
    setVista({ percorso })
  }

  function vaiARiga(riga: number) {
    void apri('program.py').then(() => {
      editor.current!.setPosition({ lineNumber: riga, column: programma.current!.getLineMaxColumn(Math.min(riga, programma.current!.getLineCount())) })
      editor.current!.revealLineInCenter(riga)
      editor.current!.focus()
    })
  }

  function vaiAEsercizio(id: string) {
    const riga = programma.current && rigaCorpo(programma.current.getValue(), id)
    if (riga) return vaiARiga(riga)
    setAvviso(`In program.py non trovo più la funzione ${id}.`)
  }

  async function lanciaGrade() {
    if (inEsecuzione !== null || !coda.current) return
    setInEsecuzione(Date.now())
    setSotto('test')
    setAvviso('')
    try {
      if (!(await coda.current.salva())) throw new Error('Non lancio grade.py: l’ultimo testo non è salvato sul server.')
      const codice = coda.current.testo
      const esito = await posta<Esito>(`/sessioni/${sid}/esegui`)
      const nuovo = { esito, nonSvolti: [...nonSvolti(codice, esito.test, ids.current)] }
      setLancio(nuovo)
      salvaLancio(sid, nuovo)
      void aggiornaFile()
    } catch (e) {
      setAvviso((e as Error).message)
    } finally {
      setInEsecuzione(null)
    }
  }

  async function consegnaOra() {
    setConsegna({ da: Date.now() })
    try {
      if (!(await coda.current!.salva()))
        throw new Error('Non consegno: l’ultimo testo non è salvato sul server. Torna alla prova e controlla gli avvisi.')
      await posta(`/sessioni/${sid}/consegna`)
      dimenticaLancio(sid)
      vai(`/report/${sid}`)
    } catch (e) {
      setConsegna({ errore: (e as Error).message })
    }
  }

  function terminale() {
    const dentro = document.activeElement?.closest('.terminale')
    if (dentro) return editor.current?.focus()
    setSotto('terminale')
    setFuocoTerm((n) => n + 1)
  }

  const tasti = useRef<(e: KeyboardEvent) => void>(() => {})
  tasti.current = (e) => {
    const finestra = !!document.querySelector('dialog[open]')
    const cifra = /^Digit([1-7])$/.exec(e.code)?.[1]
    let azione: (() => void) | undefined
    if (e.metaKey && e.key.toLowerCase() === 's') azione = () => void coda.current?.salva()
    else if (finestra) return
    else if (e.metaKey && e.key === 'Enter') azione = e.shiftKey ? () => setConsegna({}) : () => void lanciaGrade()
    else if ((e.metaKey || e.ctrlKey) && cifra) {
      const id = ids.current[Number(cifra) - 1]
      if (id) azione = () => vaiAEsercizio(id)
    } else if (e.ctrlKey && (e.code === 'Backquote' || e.key === '`')) azione = terminale
    else if (e.metaKey && e.key.toLowerCase() === 'b') azione = () => setTestoVisibile((v) => !v)
    else if (e.key === '?' && !(e.target as Element).closest('.monaco-editor, .xterm, input, textarea, select'))
      azione = () => setAiuto(true)
    if (!azione) return
    e.preventDefault()
    e.stopPropagation()
    if (!e.repeat) azione()
  }
  useEffect(() => {
    const f = (e: KeyboardEvent) => tasti.current(e)
    addEventListener('keydown', f, true)
    return () => removeEventListener('keydown', f, true)
  }, [])

  if (erroreCarico)
    return (
      <main className="prove">
        <p className="errore" role="alert">{erroreCarico} Il codice scritto resta nel browser.</p>
        <button onClick={() => location.reload()}>Riprova</button>{' '}
        <button onClick={() => vai('/')}>Torna alle prove</button>
      </main>
    )

  const c = coda.current
  const codice = programma.current?.isDisposed() === false ? programma.current.getValue() : ''
  const esito = lancio?.esito
  const saltati = new Set(lancio?.nonSvolti)
  const resta = dati ? rimasto() : null
  const segmenti = (dati?.prova.esercizi ?? []).map((e) => {
    const test = esito?.test.filter((t) => t.esercizio === e.id) ?? []
    const eseguito = test.some((t) => t.stato !== 'non_eseguito') && !saltati.has(e.id)
    return { id: e.id, massimo: e.massimo, presi: eseguito ? (esito!.esercizi.find((x) => x.id === e.id)?.punti ?? 0) : null }
  })
  const falliti = esito?.test.filter((t) => (t.stato === 'fallito' || t.stato === 'timeout') && !saltati.has(t.esercizio)).length ?? 0

  const suoi = esercizio && new RegExp(`(^|[^a-z0-9])${esercizio.id}([^0-9]|$)`, 'i')
  const datiEsercizio = file.filter((f) => suoi?.test(f.percorso) && !f.percorso.startsWith('backup/') && f.percorso !== 'program.py').slice(0, 6)
  const schede = ['program.py', ...(file.some((f) => f.percorso === 'grade.py') ? ['grade.py'] : []), ...datiEsercizio.map((f) => f.percorso)]
  if (!schede.includes(vista.percorso)) schede.push(vista.percorso)
  const altri = file.filter((f) => !schede.includes(f.percorso) && !f.percorso.split('/').some((p) => p.startsWith('.')))

  const salvataggio = !c ? ''
    : c.stato === 'salvato' ? (c.salvatoIl ? `Salvato alle ${ora(c.salvatoIl)}` : 'Salvato')
      : c.stato === 'errore' ? 'Non salvato: riprovo tra 3 s'
        : c.stato === 'conflitto' ? 'Non salvato: scegli il testo'
          : c.stato === 'chiusa' ? 'Sessione chiusa' : 'Salvataggio…'

  return (
    <div className="schermata">
      <header className="testa">
        <Regolo esercizi={segmenti} soglia={dati?.prova.soglia ?? 18} aperto={esercizio?.id ?? null} scegli={vaiAEsercizio} tasto="⌃" />
        <div className={`ora${resta !== null && resta < 300 ? ' ultimi' : resta !== null && resta < 900 ? ' poco' : ''}`} role="timer" aria-label="Tempo rimasto">
          <b>{resta === null ? '' : durata(Math.ceil(resta))}</b>
          <span>{!dati ? '' : esito ? `${punti(esito.totale)} su ${numero(esito.massimo)}, soglia ${numero(dati.prova.soglia)}` : `${punti(dati.prova.massimo)}, soglia ${numero(dati.prova.soglia)}`}</span>
        </div>
      </header>

      {finito && <p className="avviso" role="status">Tempo scaduto: consegno e calcolo il voto.</p>}
      {spento && <p className="avviso errore" role="alert">Il server non risponde. Il codice resta in questo browser e si salva appena torna: riavvialo con uv run simulatore.</p>}
      {c?.stato === 'errore' && !spento && <p className="avviso errore" role="alert">Salvataggio fallito: {c.errore} Il codice resta in questo browser.</p>}
      {c?.memoriaPiena && <p className="avviso errore" role="alert">La memoria del browser è piena: la copia locale non è aggiornata.</p>}
      {c?.stato === 'chiusa' && <p className="avviso errore" role="alert">La sessione è chiusa. <button className="link" onClick={() => vai(`/report/${sid}`)}>Vai al report</button></p>}
      {c?.conflitto && (
        <div className="avviso errore" role="alert">
          <p>Il server ha un testo diverso, salvato altrove. Quale tieni? L’altro viene messo da parte nel browser.</p>
          <button onClick={() => { c.risolvi('locale'); ridisegna() }}>
            Tieni il testo di questa finestra (modificato alle {ora(c.conflitto.quandoLocale)})
          </button>{' '}
          <button onClick={() => {
            const testo = c.risolvi('server')
            const m = programma.current!
            m.pushEditOperations([], [{ range: m.getFullModelRange(), text: testo }], () => null)
          }}>
            Usa quello del server ({c.conflitto.server.salvato_il ? `salvato alle ${ora(c.conflitto.server.salvato_il)}` : 'iniziale'})
          </button>
          <details><summary>Leggi il testo del server</summary><pre className="lungo">{c.conflitto.server.codice}</pre></details>
        </div>
      )}
      {avviso && <p className="avviso errore" role="alert">{avviso} <button className="link" onClick={() => setAvviso('')}>Chiudi</button></p>}
      {dati && !datiCompilati(codice) && <p className="avviso">Compila nome, cognome e matricola in program.py: senza, il voto è zero.</p>}

      <main className="corpo">
        {testoVisibile && (
          <>
            <section className="testo" style={{ width: larghezza }} aria-label="Testo dell’esercizio" tabIndex={0}>
              {esercizio ? <Testo key={esercizio.id} esercizio={esercizio} /> : <Attesa />}
            </section>
            <Divisore verso="x" nome="Larghezza del testo" valore={larghezza} min={280} max={800}
              cambia={(v) => { setLarghezza(v); localStorage.setItem('larghezzaTesto', String(v)) }} />
          </>
        )}
        <section className="destra">
          <div className="linguette">
            <div role="tablist" aria-label="File">
              {schede.map((p) => (
                <button key={p} role="tab" aria-selected={vista.percorso === p} onClick={() => void apri(p)}>{p}</button>
              ))}
            </div>
            {altri.length > 0 && (
              <select aria-label="Altri file" value="" onFocus={() => void aggiornaFile()} onChange={(e) => void apri(e.target.value)}>
                <option value="" disabled>Altri file</option>
                {altri.map((f) => <option key={f.percorso}>{f.percorso}</option>)}
              </select>
            )}
            <span className="fine">
              <span role="status" className={c?.stato === 'errore' || c?.stato === 'conflitto' ? 'errore' : undefined}>{salvataggio}</span>
              <button className="piccolo" aria-label="Scorciatoie e tema" onClick={() => setAiuto(true)}>?</button>
              <button className="primario" disabled={!dati} onClick={() => setConsegna({})}>Consegna</button>
            </span>
          </div>
          <div className="area-editor">
            <div ref={nodoEditor} className="editor" hidden={vista.immagine} />
            {vista.immagine && (
              <div className="immagine">
                <button onClick={() => setGrande(!grande)} aria-pressed={grande}>{grande ? 'Adatta al pannello' : 'Ingrandisci'}</button>
                <img className={grande ? 'grande' : undefined} src={urlFile(sid, vista.percorso)} alt={vista.percorso}
                  onLoad={(e) => e.currentTarget.style.setProperty('--w', `${e.currentTarget.naturalWidth}px`)} />
              </div>
            )}
          </div>
          <Divisore verso="y" nome="Altezza di terminale e test" valore={altezza} min={90} max={600}
            cambia={(v) => { setAltezza(v); localStorage.setItem('altezzaSotto', String(v)) }} />
          <div className="linguette">
            <div role="tablist" aria-label="Terminale e test">
              <button role="tab" aria-selected={sotto === 'terminale'} onClick={terminale}>Terminale</button>
              <button role="tab" aria-selected={sotto === 'test'} onClick={() => setSotto('test')}>
                {inEsecuzione !== null ? 'Test: in esecuzione' : !esito ? 'Test'
                  : falliti ? `Test: ${falliti} ${falliti === 1 ? 'fallito' : 'falliti'} su ${esito.test.length}`
                    : `Test: ${esito.test.filter((t) => t.stato === 'ok').length} passati su ${esito.test.length}`}
              </button>
            </div>
            <span className="fine">
              <button disabled={!dati || inEsecuzione !== null} onClick={() => void lanciaGrade()}>Lancia grade.py <kbd>⌘↵</kbd></button>
            </span>
          </div>
          <div className="sotto" style={{ height: altezza }}>
            <Terminale sid={sid} attivo={!!dati} visibile={sotto === 'terminale'} fuoco={fuocoTerm}
              primaDiInvio={() => coda.current!.salva()} />
            {sotto === 'test' && (
              <div role="tabpanel" aria-label="Test">
                {inEsecuzione !== null && <p role="status">In esecuzione, {Math.floor((Date.now() - inEsecuzione) / 1000)} s</p>}
                {inEsecuzione !== null && lancio && <p className="tenue">Sotto, l’esito precedente.</p>}
                {lancio
                  ? <PannelloTest esito={lancio.esito} ids={ids.current} nonSvolti={saltati} vaiAllaRiga={vaiARiga} />
                  : inEsecuzione === null && <p className="tenue">Non hai ancora lanciato grade.py.</p>}
              </div>
            )}
          </div>
        </section>
      </main>

      {consegna && dati && (
        <Finestra titolo="Consegnare la prova?" chiudi={() => consegna.da === undefined && setConsegna(null)}>
          <dl>
            <dt>Ultima esecuzione</dt>
            <dd>{esito ? `${numero(esito.totale)} su ${numero(esito.massimo)} punti` : 'non hai ancora lanciato grade.py'}</dd>
            <dt>Non svolti</dt>
            <dd>{ids.current.filter((id) => soloPass(codice, id)).join(', ') || 'nessuno'}</dd>
            <dt>Dati anagrafici</dt>
            <dd className={datiCompilati(codice) ? undefined : 'errore'}>{datiCompilati(codice) ? 'compilati' : 'Compila nome, cognome e matricola: senza, il voto è zero'}</dd>
            <dt>Tempo rimasto</dt>
            <dd>{durata(rimasto())}</dd>
          </dl>
          {consegna.errore && <p className="errore" role="alert">{consegna.errore}</p>}
          {consegna.da !== undefined && <p role="status">Sto calcolando il voto, {Math.floor((Date.now() - consegna.da) / 1000)} s</p>}
          <div className="azioni">
            <button className="primario" disabled={consegna.da !== undefined} onClick={() => void consegnaOra()}>Consegna</button>
            <button disabled={consegna.da !== undefined} onClick={() => setConsegna(null)} data-fuoco>Torna alla prova</button>
          </div>
        </Finestra>
      )}
      {aiuto && (
        <Finestra titolo="Scorciatoie e impostazioni" chiudi={() => setAiuto(false)}>
          <dl>
            {[['⌘S', 'salva'], ['⌘↵', 'lancia grade.py'], ['⌃1-7', 'vai all’esercizio'], ['⌃`', 'terminale ed editor'],
              ['⌘B', 'mostra o nascondi il testo'], ['⌘⇧↵', 'consegna'], ['⌘/', 'commenta'], ['⌘F, ⌥⌘F', 'cerca, sostituisci'],
              ['Esc', 'esci dall’editor per muoverti con Tab'], ['⌃⇧M', 'Tab rientra o sposta il fuoco'], ['?', 'questo elenco']]
              .map(([k, v]) => <div key={k}><dt><kbd>{k}</kbd></dt><dd>{v}</dd></div>)}
          </dl>
          <p className="corpo-codice">
            Corpo del codice {corpo}{' '}
            <button className="piccolo" aria-label="Codice più piccolo" disabled={corpo <= 12}
              onClick={() => { setCorpo(corpo - 1); localStorage.setItem('corpoCodice', String(corpo - 1)) }}>A−</button>
            <button className="piccolo" aria-label="Codice più grande" disabled={corpo >= 20}
              onClick={() => { setCorpo(corpo + 1); localStorage.setItem('corpoCodice', String(corpo + 1)) }}>A+</button>
          </p>
          <Tema />
          <div className="azioni"><button onClick={() => setAiuto(false)}>Chiudi</button></div>
        </Finestra>
      )}
    </div>
  )
}
