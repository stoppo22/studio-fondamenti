import { useEffect, useRef } from 'react'
import { monaco, preparaTema } from './monaco'

/** Le righe `da`-`a` del file, in sola lettura, numerate come nel file. `riga` è quella da mostrare. */
export default function Codice({ codice, da, a, riga }: { codice: string; da: number; a: number; riga?: { n: number } }) {
  const nodo = useRef<HTMLDivElement>(null)
  const editor = useRef<monaco.editor.IStandaloneCodeEditor>(null)
  const righe = a - da + 1
  useEffect(() => {
    const viaTema = preparaTema()
    const modello = monaco.editor.createModel(codice.split(/\r?\n/).slice(da - 1, a).join('\n'), 'python')
    const ed = monaco.editor.create(nodo.current!, {
      model: modello, readOnly: true, domReadOnly: true, lineNumbers: (n) => String(n + da - 1), fontSize: 14, lineHeight: 21,
      fontFamily: '"JetBrains Mono Variable", monospace', fontLigatures: false, minimap: { enabled: false },
      scrollBeyondLastLine: false, automaticLayout: true, overviewRulerLanes: 0, ariaLabel: 'Il tuo codice',
      stickyScroll: { enabled: false }, bracketPairColorization: { enabled: false },
      scrollbar: { alwaysConsumeMouseWheel: false },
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
  return <div ref={nodo} className="solo-codice" style={{ height: Math.min(440, righe * 21 + 16) }} />
}
