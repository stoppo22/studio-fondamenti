import { useEffect, useReducer, useRef, useState, type KeyboardEvent as TastoReact, type PointerEvent } from 'react'
import Aiuti from './Aiuti'
import Confronto from './Confronto'
import { api, ErroreApi, nomeProva, posta, urlFile, type FileLavoro, type Prova, type Sessione, type SessioneConCodice, type Esito } from './api'
import { Coda } from './logica/coda'
import { messiDaParte } from './logica/copie'
import { datiCompilati, esercizioAlRigo, motivoConferma, nonSvolti, rigaCorpo, rigaDati, soloPass } from './logica/esercizio'
import { riprendi, sostituisci } from './logica/ripresa'
import { durata, fattoreIntero, linguetteDati, numero, ora, punti, puntiEsame, scontato, votoEsame } from './logica/formato'
import { dimenticaLancio, lancioSalvato, memoria, salvaLancio, scheda, type Lancio } from './memoria'
import Messi from './Messi'
import { monaco, preparaTema } from './monaco'
import Terminale from './Terminale'
import Testo from './Testo'
import { fraseSevera, PannelloTest } from './Test'
import { Attesa, Finestra, Regolo, ripiego, Tema, vai } from './ui'
import { comando, tasti as scorciatoia } from './logica/tasti'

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

/** program.py (col suo annulla) e il pannello di sotto restano vivi mentre si guarda il passo passo.
 *  shortcut: se ne tiene uno solo, finché non si apre un'altra sessione. */
let tenuto: { sid: string; modello: monaco.editor.ITextModel; sotto: 'terminale' | 'test'; altezza: number } | null = null

export default function Esame({ sid }: { sid: string }) {
  const [, ridisegna] = useReducer((x: number) => x + 1, 0)
  const [dati, setDati] = useState<{ prova: Prova; sessione: SessioneConCodice } | null>(null)
  const [erroreCarico, setErroreCarico] = useState('')
  const [spento, setSpento] = useState(false)
  const [avviso, setAvviso] = useState('')
  const [aperto, setAperto] = useState<string | null>(null)
  const [file, setFile] = useState<FileLavoro[]>([])
  const [vista, setVista] = useState<Vista>({ percorso: 'program.py' })
  const [grande, setGrande] = useState(0) // larghezza ingrandita in px, 0 = adattata
  const [sottoChiuso, setSottoChiuso] = useState(() => localStorage.getItem('sottoChiuso') === '1')
  const [messi, setMessi] = useState(false)
  const [orfane, setOrfane] = useState(false)
  const [nota, setNota] = useState('')
  const [sotto, setSotto] = useState<'terminale' | 'test'>(() => (tenuto?.sid === sid ? tenuto.sotto : 'terminale'))
  const [fuocoTerm, setFuocoTerm] = useState(0)
  const [lancio, setLancio] = useState<Lancio | null>(() => lancioSalvato(sid))
  const [inEsecuzione, setInEsecuzione] = useState<number | null>(null)
  const [consegna, setConsegna] = useState<null | { da?: number; errore?: string; chiede?: boolean }>(null)
  const [aiutoChiesto, setAiutoChiesto] = useState(false)
  const [aiuto, setAiuto] = useState(false)
  const [testoVisibile, setTestoVisibile] = useState(true)
  const [larghezza, setLarghezza] = useState(() => ricordato('larghezzaTesto', 468))
  const [altezza, setAltezza] = useState(() => (tenuto?.sid === sid ? tenuto.altezza : ricordato('altezzaSotto', innerHeight < 800 ? 150 : 236)))
  const [corpo, setCorpo] = useState(() => ricordato('corpoCodice', 14))

  const nodoEditor = useRef<HTMLDivElement>(null)
  const editor = useRef<monaco.editor.IStandaloneCodeEditor>(null)
  const programma = useRef<monaco.editor.ITextModel>(null)
  const coda = useRef<Coda>(null)
  // durata null = esercizio: il tempo si conta ma non scade
  const orologio = useRef<{ trascorso: number; alle: number; durata: number | null }>({ trascorso: 0, alle: Date.now(), durata: 10800 })
  const soloEsercizio = useRef<string | null>(null)
  const apertoRef = useRef<string | null>(null)
  const ids = useRef<string[]>([])
  const battendo = useRef(false)
  const ultimoBattito = useRef(0)
  const spentoRef = useRef(false)
  const vistaRef = useRef('program.py')
  const idScheda = useRef('')
  const interrotto = useRef(false)
  const [giro, setGiro] = useState(0)
  const statoEditor = useRef<monaco.editor.ICodeEditorViewState | null>(null)
  const sottoRef = useRef({ sotto, altezza })
  sottoRef.current = { sotto, altezza }

  /** Secondi passati: tra un battito e l'altro scorre in locale, al massimo 90 s (oltre, il server non li conta). */
  const passato = () => orologio.current.trascorso + Math.min(90, (Date.now() - orologio.current.alle) / 1000)
  const rimasto = () => (orologio.current.durata ?? Infinity) - passato()
  const alFuoco = () => editor.current?.focus()
  const apriSotto = (chiuso = false) => {
    setSottoChiuso(chiuso)
    localStorage.setItem('sottoChiuso', chiuso ? '1' : '0')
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
      const r = await posta<{ trascorso_s: number; durata_s: number | null; stato: Sessione['stato']; versione?: number }>(
        `/sessioni/${sid}/battito`, { esercizio: soloEsercizio.current ?? apertoRef.current })
      orologio.current = { trascorso: r.trascorso_s, durata: r.durata_s, alle: Date.now() }
      collegato(true)
      if (r.stato === 'consegnata') { dimenticaLancio(sid); vai(`/report/${sid}`) }
      if (r.stato === 'abbandonata') vai(soloEsercizio.current ? '/' : '/prove')
      if (r.stato === 'in_corso' && r.versione !== undefined) {
        const nuovo = await coda.current.altrove(r.versione)
        if (nuovo !== null && programma.current?.isDisposed() === false) sostituisci(programma.current, nuovo)
      }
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
        const id = await scheda()
        const sessione = await api<SessioneConCodice>(`/sessioni/${sid}`)
        if (!vivo) return
        if (sessione.stato === 'consegnata') return vai(`/report/${sid}`)
        if (sessione.stato === 'abbandonata') return vai(sessione.esercizio ? '/' : '/prove')
        const [prova, elenco] = await Promise.all([
          api<Prova>(`/prove/${sessione.prova_id}`),
          api<FileLavoro[]>(`/sessioni/${sid}/file`),
          // l'editor misura i caratteri: devono esserci prima
          document.fonts.load('14px "JetBrains Mono Variable"'),
        ])
        if (!vivo) return
        document.title = nomeProva(prova.id)
        ids.current = prova.esercizi.map((e) => e.id)
        soloEsercizio.current = sessione.esercizio
        orologio.current = { trascorso: sessione.trascorso_s, durata: sessione.durata_s, alle: Date.now() }
        const c = new Coda({
          invia: (codice, versione) => api(`/sessioni/${sid}/codice`, { metodo: 'PUT', corpo: { codice, versione }, attesa: 10000 })
            .then((r) => { collegato(true); return r as { versione: number; salvato_il: string } },
              (e: ErroreApi) => { if (e.codice === 'server_spento') collegato(false); throw e }),
          rileggi: () => api<SessioneConCodice>(`/sessioni/${sid}`, { attesa: 10000 }),
          memoria: memoria(sid, id),
          cambiato: ridisegna,
        })
        const testo = c.avvia(sessione)
        coda.current = c
        idScheda.current = id
        setOrfane(messiDaParte(localStorage, sid, sessione.codice, id).some((m) => m.origine === 'copia'))
        const prima = tenuto
        tenuto = null
        if (prima && prima.sid !== sid) prima.modello.dispose()
        programma.current = prima?.sid === sid
          ? riprendi(prima.modello, testo, memoria(sid, id).accantona)
          : monaco.editor.createModel(testo, 'python')
        setFile(elenco)
        setDati({ prova, sessione })
      } catch (e) {
        if (vivo) setErroreCarico((e as Error).message)
      }
    })()
    const salva = () => void coda.current?.salva()
    // cursore e scorrimento per la ricarica
    const ricordaVista = () => {
      const stato = vistaRef.current === 'program.py' ? editor.current?.saveViewState() : statoEditor.current
      if (stato) sessionStorage.setItem(`vista.${sid}`, JSON.stringify(stato))
    }
    addEventListener('pagehide', ricordaVista)
    const nascosta = () => document.hidden && salva()
    addEventListener('blur', salva)
    addEventListener('pagehide', salva)
    document.addEventListener('visibilitychange', nascosta)
    via.push(() => {
      removeEventListener('blur', salva)
      removeEventListener('pagehide', salva)
      removeEventListener('pagehide', ricordaVista)
      document.removeEventListener('visibilitychange', nascosta)
    })
    return () => {
      vivo = false
      via.forEach((f) => f())
      salva()
      ricordaVista()
      ripiego.fuoco = () => {}
      coda.current?.ferma()
      const mostrato = editor.current?.getModel()
      if (mostrato !== programma.current) mostrato?.dispose()
      if (programma.current && location.pathname.startsWith(`/analisi/${sid}/`))
        tenuto = { sid, modello: programma.current, ...sottoRef.current }
      else programma.current?.dispose()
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
    ripiego.fuoco = () => ed.focus()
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
    let alta = ed.getLayoutInfo().height
    const s3 = ed.onDidLayoutChange(({ height }) => {
      const p = ed.getPosition()
      if (height < alta && p && ed.hasTextFocus()) ed.revealPositionInCenterIfOutsideViewport(p) // il pannello che sale non copre la riga
      alta = height
    })
    const prima = sessionStorage.getItem(`vista.${sid}`)
    if (prima) ed.restoreViewState(JSON.parse(prima))
    else if (soloEsercizio.current) vaiAEsercizio(soloEsercizio.current)
    segui()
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
      s3.dispose()
      viaTema()
    }
  }, [dati])

  const finito = !!dati && rimasto() <= 0 && !spento
  const bloccato = finito || consegna?.da !== undefined || coda.current?.stato === 'chiusa'
  useEffect(() => {
    editor.current?.updateOptions({ readOnly: bloccato || vista.percorso !== 'program.py', fontSize: corpo, lineHeight: Math.round(corpo * 1.5) })
  }, [bloccato, vista, corpo, dati])

  const solo = dati?.sessione.esercizio ?? null
  const miei = dati?.prova.esercizi.filter((e) => !solo || e.id === solo) ?? []
  const esercizio = miei.find((e) => e.id === aperto) ?? miei[0]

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
    setGrande(0)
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

  function vaiARiga(riga: number, scelta?: monaco.Range) {
    void apri('program.py').then(() => {
      editor.current!.setPosition({ lineNumber: riga, column: programma.current!.getLineMaxColumn(Math.min(riga, programma.current!.getLineCount())) })
      if (scelta) editor.current!.setSelection(scelta)
      editor.current!.revealLineInCenter(riga)
      editor.current!.focus()
    })
  }

  function vaiAEsercizio(id: string) {
    const testo = programma.current?.getValue() ?? ''
    const riga = rigaCorpo(testo, id)
    if (riga) {
      // `pass` selezionato: scrivendo lo si sostituisce
      const m = soloPass(testo, id) && programma.current!.findNextMatch('\\bpass\\b', { lineNumber: riga, column: 1 }, true, true, null, false)
      return vaiARiga(riga, m && m.range.startLineNumber >= riga ? m.range : undefined)
    }
    alFuoco()
    setAvviso(`In program.py non trovo più la funzione ${id}.`)
  }

  async function lanciaGrade() {
    if (inEsecuzione !== null || !coda.current) return
    setInEsecuzione(Date.now())
    setSotto('test')
    apriSotto()
    // in esercizio sotto ci sta il confronto: serve spazio (non si ricorda, il divisore resta libero)
    if (soloEsercizio.current) setAltezza((a) => Math.max(a, Math.round(innerHeight * 0.5)))
    setAvviso('')
    setNota('')
    interrotto.current = false
    try {
      if (!(await coda.current.salva())) throw new Error('Non lancio grade.py: l’ultimo testo non è salvato sul server.')
      const codice = coda.current.testo
      if (interrotto.current) return setNota('Esecuzione interrotta.')
      const esito = await posta<Esito>(`/sessioni/${sid}/esegui`)
      const nuovo = { esito, codice, nonSvolti: [...nonSvolti(codice, esito.test, soloEsercizio.current ? [soloEsercizio.current] : ids.current)] }
      setLancio(nuovo)
      setGiro((g) => g + 1)
      salvaLancio(sid, nuovo)
      void aggiornaFile()
    } catch (e) {
      if ((e as ErroreApi).codice === 'interrotto') setNota('Esecuzione interrotta.')
      else setAvviso((e as Error).message)
    } finally {
      setInEsecuzione(null)
    }
  }

  async function interrompi() {
    interrotto.current = true
    alFuoco()
    try {
      await posta(`/sessioni/${sid}/interrompi`)
    } catch (e) {
      setAvviso((e as Error).message)
    }
  }

  async function consegnaOra() {
    const chiede = consegna?.chiede
    setConsegna({ da: Date.now(), chiede })
    try {
      if (!(await coda.current!.salva()))
        throw new Error('Non consegno: l’ultimo testo non è salvato sul server. Torna alla prova e controlla gli avvisi.')
      await posta(`/sessioni/${sid}/consegna`)
      dimenticaLancio(sid)
      vai(`/report/${sid}`)
    } catch (e) {
      setConsegna({ errore: (e as Error).message, chiede })
    }
  }

  // in un esercizio "Ho finito" chiede conferma solo se non è tutto a posto
  function consegnaChiesta() {
    const id = soloEsercizio.current
    if (!id) return setConsegna({})
    if (consegna?.da !== undefined) return
    if (motivoConferma(lancio, programma.current!.getValue(), id)) setConsegna({ chiede: true })
    else void consegnaOra()
  }

  function prossimoAiuto() {
    setTestoVisibile(true)
    setAiutoChiesto(true)
  }

  function passoDelPrimo() {
    const t = lancio?.esito.test.find((x) => x.esercizio === soloEsercizio.current && (x.stato === 'fallito' || x.stato === 'timeout'))
    if (t) return void analizza(t.nome)
    setSotto('test')
    apriSotto()
    setNota(lancio ? 'Nessun test fallito da seguire passo passo.' : `Prima lancia grade.py con ${scorciatoia('⌘↵')}.`)
  }

  async function analizza(test: string) {
    await coda.current?.salva()
    vai(`/analisi/${sid}/${test}/passo`)
  }

  function terminale() {
    const dentro = document.activeElement?.closest('.terminale')
    if (dentro) return editor.current?.focus()
    setSotto('terminale')
    apriSotto()
    setFuocoTerm((n) => n + 1)
  }

  const tasti = useRef<(e: KeyboardEvent) => void>(() => {})
  tasti.current = (e) => {
    const finestra = !!document.querySelector('dialog[open]')
    const cifra = /^Digit([1-7])$/.exec(e.code)?.[1]
    let azione: (() => void) | undefined
    if (comando(e) && e.key.toLowerCase() === 's') azione = () => void coda.current?.salva()
    else if (finestra) return
    else if (comando(e) && e.key === 'Enter') azione = e.shiftKey ? consegnaChiesta : () => void lanciaGrade()
    else if ((e.metaKey || e.ctrlKey) && cifra) {
      const id = ids.current[Number(cifra) - 1]
      if (id) azione = () => vaiAEsercizio(id)
    } else if (soloEsercizio.current && e.ctrlKey && e.shiftKey && !e.metaKey && !e.altKey && (e.code === 'KeyH' || e.code === 'KeyY'))
      azione = e.code === 'KeyH' ? prossimoAiuto : passoDelPrimo
    else if (e.ctrlKey && (e.code === 'Backquote' || e.key === '`')) azione = terminale
    else if (comando(e) && e.key.toLowerCase() === 'j') azione = () => { apriSotto(!sottoChiuso); if (!sottoChiuso) alFuoco() }
    else if (comando(e) && e.key.toLowerCase() === 'b') azione = () => setTestoVisibile((v) => !v)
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
        <button onClick={() => vai('/prove')}>Torna alle prove</button>
      </main>
    )

  const codice = programma.current?.isDisposed() === false ? programma.current.getValue() : ''
  const esito = lancio?.esito
  const saltati = new Set(lancio?.nonSvolti)
  const resta = dati && !solo ? rimasto() : null
  const c = coda.current
  const severi = esito && puntiEsame(esito)
  const voto = esito && votoEsame(esito, false)
  const nonEseguiti = !!esito && esito.test.every((t) => t.stato === 'non_eseguito')
  const daParte = dati ? messiDaParte(localStorage, sid, c?.testo ?? '', idScheda.current) : []
  const segmenti = miei.map((e) => {
    const test = esito?.test.filter((t) => t.esercizio === e.id) ?? []
    const eseguito = test.some((t) => t.stato !== 'non_eseguito') && !saltati.has(e.id)
    return { id: e.id, massimo: e.massimo, presi: eseguito ? (severi!.get(e.id) ?? 0) : null }
  })
  const falliti = esito?.test.filter((t) => (t.stato === 'fallito' || t.stato === 'timeout') && !saltati.has(t.esercizio)).length ?? 0

  const datiEsercizio = esercizio ? linguetteDati(file, esercizio.id, esercizio.testo) : []
  const schede = ['program.py', ...(file.some((f) => f.percorso === 'grade.py') ? ['grade.py'] : []), ...datiEsercizio]
  if (!schede.includes(vista.percorso)) schede.push(vista.percorso)
  const altri = file.filter((f) => !schede.includes(f.percorso) && !f.percorso.split('/').some((p) => p.startsWith('.')))
  const cartelle = new Map<string, FileLavoro[]>()
  for (const f of altri) {
    const cartella = f.percorso.split('/').slice(0, -1).join('/')
    cartelle.set(cartella, [...(cartelle.get(cartella) ?? []), f])
  }

  const salvataggio = !c ? ''
    : c.stato === 'salvato' ? (c.salvatoIl ? `Salvato alle ${ora(c.salvatoIl)}` : 'Salvato')
      : c.stato === 'errore' ? 'Non salvato: riprovo tra 3 s'
        : c.stato === 'conflitto' ? 'Non salvato: scegli il testo'
          : c.stato === 'chiusa' ? 'Sessione chiusa' : 'Salvataggio…'

  return (
    <div className="schermata">
      <header className="testa">
        {solo && <button className="torna" title="L’esercizio resta in corso"
          onClick={() => void (coda.current?.salva() ?? Promise.resolve()).then(() => vai('/prove'))}>Prove</button>}
        <Regolo esercizi={segmenti} soglia={solo ? Infinity : dati?.prova.soglia ?? 18} aperto={esercizio?.id ?? null} scegli={vaiAEsercizio} tasto={scorciatoia('⌃')} />
        <div className={`ora${resta !== null && resta < 300 ? ' ultimi' : resta !== null && resta < 900 ? ' poco' : ''}`} role="timer" aria-label={solo ? 'Tempo trascorso' : 'Tempo rimasto'}>
          <b>{!dati ? '' : solo ? durata(Math.floor(passato())) : durata(Math.ceil(resta!))}</b>
          <span>{dati?.prova.tipo === 'generata' && 'Generata, '}{!dati ? '' : solo ? `${esito ? `${numero(voto!)} su ` : ''}${punti(miei[0].massimo)}` : esito ? `${punti(voto!)} su ${numero(esito.massimo)}, soglia ${numero(dati.prova.soglia)}` : `${punti(dati.prova.massimo)}, soglia ${numero(dati.prova.soglia)}`}</span>
        </div>
      </header>

      {finito && <p className="avviso" role="status">Tempo scaduto: consegno e calcolo il voto.</p>}
      {spento && <p className="avviso errore" role="alert">Il server non risponde. Il codice resta in questo browser e si salva appena torna: riavvialo dal terminale.</p>}
      {c?.stato === 'errore' && !spento && <p className="avviso errore" role="alert">Salvataggio fallito: {c.errore} Il codice resta in questo browser.</p>}
      {c?.memoriaPiena && <p className="avviso errore" role="alert">La memoria del browser è piena: la copia locale non è aggiornata.</p>}
      {c?.stato === 'chiusa' && <p className="avviso errore" role="alert">La sessione è chiusa. <button className="link" onClick={() => vai(`/report/${sid}`)}>Vai al report</button></p>}
      {c?.conflitto && (
        <div className="avviso errore" role="alert">
          <p>Il server ha un testo diverso, salvato altrove: un’altra scheda, o un comando nel terminale che ha modificato program.py. Quale tieni? L’altro finisce nei testi messi da parte.</p>
          <button onClick={() => { c.risolvi('locale'); ridisegna(); alFuoco() }}>
            Tieni il testo di questa finestra (modificato alle {ora(c.conflitto.quandoLocale)})
          </button>{' '}
          <button onClick={() => { sostituisci(programma.current!, c.risolvi('server')); alFuoco() }}>
            Usa quello del server ({c.conflitto.server.salvato_il ? `salvato alle ${ora(c.conflitto.server.salvato_il)}` : 'iniziale'})
          </button>
          <details><summary>Leggi il testo del server</summary><pre className="lungo">{c.conflitto.server.codice}</pre></details>
        </div>
      )}
      {avviso && <p className="avviso errore" role="alert">{avviso} <button className="link" onClick={() => { setAvviso(''); alFuoco() }}>Chiudi</button></p>}
      {orfane && daParte.some((m) => m.origine === 'copia') && (
        <p className="avviso errore" role="alert">Un’altra scheda ha lasciato del testo non salvato.{' '}
          <button className="link" onClick={() => { setOrfane(false); setMessi(true) }}>Guardalo</button>{' '}
          <button className="link" onClick={() => { setOrfane(false); alFuoco() }}>Chiudi</button></p>
      )}
      {solo && !consegna?.chiede && consegna?.da !== undefined && <p className="avviso" role="status">Sto calcolando il voto, {Math.floor((Date.now() - consegna.da) / 1000)} s</p>}
      {solo && !consegna?.chiede && consegna?.errore && <p className="avviso errore" role="alert">{consegna.errore} <button className="link" onClick={() => { setConsegna(null); alFuoco() }}>Chiudi</button></p>}
      {dati && !solo && !datiCompilati(codice) && <p className="avviso">Compila nome, cognome e matricola in program.py: senza, il voto è zero.</p>}

      <main className="corpo">
        {testoVisibile && (
          <>
            <section className={solo ? 'testo con-aiuti' : 'testo'} style={{ width: larghezza }} aria-label="Testo dell’esercizio" tabIndex={solo ? undefined : 0}>
              {solo ? (
                <>
                  <div tabIndex={0}>{esercizio ? <Testo key={esercizio.id} esercizio={esercizio} /> : <Attesa />}</div>
                  <Aiuti sid={sid} esercizio={solo} chiesto={aiutoChiesto} preso={() => setAiutoChiesto(false)} />
                </>
              ) : esercizio ? <Testo key={esercizio.id} esercizio={esercizio} /> : <Attesa />}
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
                {[...cartelle].map(([cartella, suoi]) => {
                  const voci = suoi.map((f) => <option key={f.percorso} value={f.percorso}>{f.percorso.split('/').at(-1)}</option>)
                  return cartella ? <optgroup key={cartella} label={cartella}>{voci}</optgroup> : voci
                })}
              </select>
            )}
            <span className="fine">
              <span role="status" className={c?.stato === 'errore' || c?.stato === 'conflitto' ? 'errore' : undefined}>{salvataggio}</span>
              <button className="piccolo" aria-label="Scorciatoie e tema" onClick={() => setAiuto(true)}>?</button>
              <button className="primario" disabled={!dati || (!!solo && consegna?.da !== undefined)} onClick={consegnaChiesta}>{solo ? 'Ho finito' : 'Consegna'}</button>
            </span>
          </div>
          <div className="area-editor">
            <div ref={nodoEditor} className="editor" hidden={vista.immagine} />
            {vista.immagine && (
              <div className="immagine">
                <button aria-pressed={grande > 0} onClick={(e) => {
                  if (grande) return setGrande(0)
                  const riquadro = e.currentTarget.parentElement!
                  const img = riquadro.querySelector('img')!
                  // 32 di margine interno, 48 per il pulsante
                  setGrande(img.naturalWidth * fattoreIntero(img.naturalWidth, img.naturalHeight, riquadro.clientWidth - 32, riquadro.clientHeight - 80))
                }}>{grande ? 'Adatta al pannello' : 'Ingrandisci'}</button>
                <img className={grande ? 'grande' : undefined} style={grande ? { width: grande } : undefined}
                  src={urlFile(sid, vista.percorso)} alt={vista.percorso} />
              </div>
            )}
          </div>
          {!sottoChiuso && <Divisore verso="y" nome="Altezza di terminale e test" valore={altezza} min={90} max={600}
            cambia={(v) => { setAltezza(v); localStorage.setItem('altezzaSotto', String(v)) }} />}
          <div className="linguette">
            <div role="tablist" aria-label="Terminale e test">
              <button role="tab" aria-selected={sotto === 'terminale'} onClick={terminale}>Terminale</button>
              <button role="tab" aria-selected={sotto === 'test'} onClick={() => { setSotto('test'); apriSotto() }}>
                {inEsecuzione !== null ? 'Test: in esecuzione' : !esito ? 'Test' : nonEseguiti ? 'Test: non eseguiti'
                  : falliti ? `Test: ${falliti} ${falliti === 1 ? 'fallito' : 'falliti'} su ${esito.test.length}`
                    : `Test: ${esito.test.filter((t) => t.stato === 'ok').length} passati su ${esito.test.length}`}
              </button>
            </div>
            <span className="fine">
              {daParte.length > 0 && <button onClick={() => setMessi(true)} aria-label={`Testi messi da parte: ${daParte.length}`}>Messi da parte ({daParte.length})</button>}
              <button disabled={!dati || inEsecuzione !== null} onClick={() => void lanciaGrade()}>Lancia grade.py <kbd>{scorciatoia('⌘↵')}</kbd></button>
            </span>
          </div>
          <div className="sotto" style={{ height: altezza }} hidden={sottoChiuso}>
            <Terminale sid={sid} attivo={!!dati} visibile={sotto === 'terminale'} fuoco={fuocoTerm}
              primaDiInvio={() => coda.current!.salva()} />
            {sotto === 'test' && (
              <div role="tabpanel" aria-label="Test">
                {inEsecuzione !== null && (
                  <p><span role="status">In esecuzione, {Math.floor((Date.now() - inEsecuzione) / 1000)} s</span>{' '}
                    <button className="piccolo" onClick={() => void interrompi()}>Interrompi</button></p>
                )}
                {nota && <p role="status">{nota}</p>}
                {inEsecuzione !== null && lancio && <p className="tenue">Sotto, l’esito precedente.</p>}
                {lancio
                  ? <PannelloTest vecchio={!!solo && lancio.codice !== codice} esito={lancio.esito} ids={solo ? [solo] : [...ids.current].sort((a, b) => Number(b === esercizio?.id) - Number(a === esercizio?.id))} nonSvolti={saltati} vaiAllaRiga={vaiARiga}
                    // il confronto riesegue il test: la chiave lo rifà dopo ogni lancio
                    {...(solo && { analisi: (t: string) => void analizza(t), sotto: (t: string) => inEsecuzione === null && <Confronto key={`${t}.${giro}`} sid={sid} test={t} versione={lancio.esito.versione} vaiAllaRiga={vaiARiga} /> })} />
                  : inEsecuzione === null && <p className="tenue">Non hai ancora lanciato grade.py.</p>}
              </div>
            )}
          </div>
        </section>
      </main>

      {messi && (
        <Messi testi={daParte} chiudi={() => setMessi(false)} rimetti={c?.stato === 'chiusa' || finito ? undefined : (testo) => {
          // ciò che c'è ora non deve perdersi nemmeno dopo una ricarica
          memoria(sid, idScheda.current).accantona(programma.current!.getValue())
          // il fuoco va all'editor, non al pulsante di prima: ⌘Z deve annullare subito
          void apri('program.py').then(() => { sostituisci(programma.current!, testo); setMessi(false); setTimeout(alFuoco, 60) })
        }} />
      )}
      {consegna?.chiede && solo && (
        <Finestra titolo="Chiudere l’esercizio?" chiudi={() => consegna.da === undefined && setConsegna(null)}>
          <p>{{ mai: 'Non hai ancora lanciato grade.py.', cambiato: 'Il codice è cambiato dopo l’ultima esecuzione.', falliti: 'Non tutti i test passano.' }[motivoConferma(lancio, codice, solo) ?? 'falliti']}</p>
          {consegna.errore && <p className="errore" role="alert">{consegna.errore}</p>}
          {consegna.da !== undefined && <p role="status">Sto calcolando il voto, {Math.floor((Date.now() - consegna.da) / 1000)} s</p>}
          <div className="azioni">
            <button className="primario" disabled={consegna.da !== undefined} onClick={() => void consegnaOra()}>Ho finito</button>
            <button disabled={consegna.da !== undefined} onClick={() => setConsegna(null)} data-fuoco>Torna all’esercizio</button>
          </div>
        </Finestra>
      )}
      {consegna && dati && !solo && (
        <Finestra titolo="Consegnare la prova?" chiudi={() => consegna.da === undefined && setConsegna(null)}>
          {!datiCompilati(codice) && <p className="errore">Mancano nome, cognome o matricola: senza, il voto è zero.</p>}
          <dl>
            <dt>Ultima esecuzione</dt>
            <dd>{esito ? `${numero(voto!)} su ${numero(esito.massimo)} punti` : 'non hai ancora lanciato grade.py'}
              {esito && scontato(esito) && <p className="errore">{fraseSevera(esito)}</p>}</dd>
            <dt>Non svolti</dt>
            <dd>{[...nonSvolti(codice, esito?.test ?? [], ids.current)].join(', ') || 'nessuno'}</dd>
            {datiCompilati(codice) && <><dt>Dati anagrafici</dt><dd>compilati</dd></>}
            <dt>Tempo rimasto</dt>
            <dd>{durata(rimasto())}</dd>
          </dl>
          {consegna.errore && <p className="errore" role="alert">{consegna.errore}</p>}
          {consegna.da !== undefined && <p role="status">Sto calcolando il voto, {Math.floor((Date.now() - consegna.da) / 1000)} s</p>}
          <div className="azioni">
            {datiCompilati(codice) ? (
              <button className="primario" disabled={consegna.da !== undefined} onClick={() => void consegnaOra()}>Consegna</button>
            ) : (
              <>
                <button className="primario" data-fuoco disabled={consegna.da !== undefined} onClick={() => {
                  const riga = rigaDati(codice)!
                  setConsegna(null)
                  // dopo che la finestra, chiudendosi, ha rimesso il fuoco dov'era
                  requestAnimationFrame(() => requestAnimationFrame(() => vaiARiga(riga)))
                }}>Compila i dati</button>
                <button disabled={consegna.da !== undefined} onClick={() => void consegnaOra()}>Consegna lo stesso</button>
              </>
            )}
            <button disabled={consegna.da !== undefined} onClick={() => setConsegna(null)} data-fuoco={datiCompilati(codice) || undefined}>Torna alla prova</button>
          </div>
        </Finestra>
      )}
      {aiuto && (
        <Finestra titolo="Scorciatoie e impostazioni" chiudi={() => setAiuto(false)}>
          <dl>
            {[['⌘S', 'salva'], ['⌘↵', 'lancia grade.py'], ['⌃1-7', 'vai all’esercizio'], ['⌃`', 'terminale ed editor'],
              ['⌘B', 'mostra o nascondi il testo'], ['⌘J', 'apre o chiude terminale e test'], ['⌘⇧↵', solo ? 'ho finito' : 'consegna'], ['⌘/', 'commenta'], ['⌘F, ⌥⌘F', 'cerca, sostituisci'],
              ['⌃⇧M', 'nell’editor, Tab rientra oppure esce'],
              ...(solo ? [['⌃⇧H', 'apre il prossimo aiuto'], ['⌃⇧Y', 'passo passo del primo test fallito']] : []), ['?', 'questo elenco']]
              .map(([k, v]) => <div key={k}><dt><kbd>{scorciatoia(k)}</kbd></dt><dd>{v}</dd></div>)}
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
