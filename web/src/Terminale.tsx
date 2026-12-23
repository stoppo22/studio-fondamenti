import { useEffect, useRef, useState } from 'react'
import { Terminal } from '@xterm/xterm'
import { FitAddon } from '@xterm/addon-fit'
import '@xterm/xterm/css/xterm.css'
import { alCambio, token } from './tema'
import { mac } from './logica/tasti'

function colori() {
  const [ink, tenue, ok, ko, tempo, kw, str, alto, linea] = ['ink', 'tenue', 'ok', 'ko', 'tempo', 'kw', 'str', 'alto', 'linea'].map(token)
  return {
    background: alto, foreground: ink, cursor: ink, cursorAccent: alto, selectionBackground: linea,
    black: ink, red: ko, green: ok, yellow: tempo, blue: kw, magenta: str, cyan: kw, white: tenue,
    brightBlack: tenue, brightRed: ko, brightGreen: ok, brightYellow: tempo, brightBlue: kw, brightMagenta: str,
    brightCyan: kw, brightWhite: ink,
  }
}

/** `primaDiInvio` salva il codice: `python grade.py` deve vedere l'ultima versione. */
export default function Terminale({ sid, attivo, visibile, fuoco, primaDiInvio }: {
  sid: string; attivo: boolean; visibile: boolean; fuoco: number; primaDiInvio(): Promise<unknown>
}) {
  const nodo = useRef<HTMLDivElement>(null)
  const term = useRef<Terminal>(null)
  const prima = useRef(primaDiInvio)
  prima.current = primaDiInvio
  const [scollegato, setScollegato] = useState(false)

  useEffect(() => {
    if (!attivo) return
    const t = new Terminal({
      fontFamily: '"JetBrains Mono Variable", monospace', fontSize: 13.5, lineHeight: 1.15,
      theme: colori(), cursorBlink: false, scrollback: 5000, minimumContrastRatio: 4.5,
    })
    term.current = t
    // Ctrl+V incolla e, con del testo selezionato, Ctrl+C copia: lo fa il browser
    t.attachCustomKeyEventHandler((e) => mac || !e.ctrlKey || e.shiftKey || !(e.key === 'v' || (e.key === 'c' && t.hasSelection())))
    const misura = new FitAddon()
    t.loadAddon(misura)
    t.open(nodo.current!)
    let ws: WebSocket
    let riprova: ReturnType<typeof setTimeout>
    let chiuso = false
    let coda: Promise<unknown> = Promise.resolve()
    const manda = (m: object) => ws.readyState === WebSocket.OPEN && ws.send(JSON.stringify(m))
    const dimensioni = () => manda({ t: 'r', c: t.cols, r: t.rows })
    const collega = () => {
      ws = new WebSocket(`ws://${location.host}/api/sessioni/${sid}/terminale`)
      ws.binaryType = 'arraybuffer'
      ws.onopen = () => { setScollegato(false); dimensioni() }
      ws.onmessage = (e) => t.write(new Uint8Array(e.data as ArrayBuffer))
      ws.onclose = () => {
        if (chiuso) return
        setScollegato(true)
        riprova = setTimeout(collega, 2000)
      }
    }
    collega()
    t.onData((d) => {
      // ⌃C non aspetta un salvataggio lento
      if (d === '\x03') return void manda({ t: 'i', d })
      coda = coda.then(async () => {
        if (d.includes('\r')) await prima.current()
        manda({ t: 'i', d })
      }).catch(() => {})
    })
    t.onResize(dimensioni)
    const osserva = new ResizeObserver(() => {
      if (nodo.current?.offsetHeight) misura.fit()
    })
    osserva.observe(nodo.current!)
    const via = alCambio(() => (t.options.theme = colori()))
    return () => {
      chiuso = true
      clearTimeout(riprova)
      ws.close()
      osserva.disconnect()
      via()
      t.dispose()
      term.current = null
    }
  }, [sid, attivo])

  useEffect(() => {
    if (fuoco) term.current?.focus()
  }, [fuoco])

  return (
    <div className="terminale" hidden={!visibile} role="group" aria-label="Terminale">
      {scollegato && <p className="errore" role="status">Terminale scollegato: riprovo a collegarlo.</p>}
      <div ref={nodo} className="xterm-nodo" />
    </div>
  )
}
