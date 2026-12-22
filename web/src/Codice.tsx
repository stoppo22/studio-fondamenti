import { useEffect, useRef } from 'react'
import { monaco, preparaTema } from './monaco'

/** Le righe `da`-`a` del file, in sola lettura, numerate come nel file. `riga` è quella da mostrare.
 *  `corrente` è la riga in esecuzione; `pieno` riempie il riquadro invece di misurarsi sulle righe. */
export default function Codice({ codice, da, a, riga, corrente, pieno, nome = 'Il tuo codice' }: {
  codice: string; da: number; a: number; riga?: { n: number }; corrente?: number; pieno?: boolean; nome?: string
}) {
  const nodo = useRef<HTMLDivElement>(null)
  const editor = useRef<monaco.editor.IStandaloneCodeEditor>(null)
  const righe = a - da + 1
  useEffect(() => {
    const viaTema = preparaTema()
    const modello = monaco.editor.createModel(codice.split(/\r?\n/).slice(da - 1, a).join('\n'), 'python')
    const ed = monaco.editor.create(nodo.current!, {
      model: modello, readOnly: true, domReadOnly: true, lineNumbers: (n) => String(n + da - 1), fontSize: 14, lineHeight: 21,
      fontFamily: '"JetBrains Mono Variable", monospace', fontLigatures: false, minimap: { enabled: false },
      scrollBeyondLastLine: false, automaticLayout: true, overviewRulerLanes: 0, ariaLabel: nome, renderLineHighlight: pieno ? 'none' : 'line',
      stickyScroll: { enabled: false }, bracketPairColorization: { enabled: false },
      scrollbar: { alwaysConsumeMouseWheel: !!pieno },
    })
    editor.current = ed
    return () => {
      viaTema()
      ed.dispose()
      modello.dispose()
    }
  }, [codice, da, a])
  useEffect(() => {
    const ed = editor.current
    if (!ed || !riga) return
    ed.setPosition({ lineNumber: riga.n - da + 1, column: 1 })
    ed.revealLineInCenter(riga.n - da + 1)
    ed.focus()
    nodo.current!.scrollIntoView({ block: 'nearest' })
  }, [riga])
  useEffect(() => {
    const ed = editor.current
    if (!ed || corrente === undefined) return
    const n = corrente - da + 1
    const segno = ed.createDecorationsCollection([{ range: new monaco.Range(n, 1, n, 1), options: { isWholeLine: true, className: 'riga-corrente', linesDecorationsClassName: 'barra-corrente' } }])
    ed.revealLineInCenterIfOutsideViewport(n)
    return () => segno.clear()
  }, [codice, da, a, corrente])
  return <div ref={nodo} className="solo-codice" style={pieno ? undefined : { height: Math.min(440, righe * 21 + 16) }} />
}
