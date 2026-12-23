import { useEffect, useRef, useState } from 'react'
import type { Albero as Dati } from './api'
import { ALTO, disponi, inVista } from './logica/albero'

/** `corrente`: nodo in fondo pieno. `diversi`: nodi con il fondo `segno` e il bordo tratteggiato.
 *  Il riquadro si scorre fino al nodo corrente, o al primo diverso, solo se non è in vista. */
export default function Albero({ albero, nome, corrente, diversi, segno }: {
  albero: Dati; nome: string; corrente?: number | null; diversi?: number[]; segno?: 'mio' | 'atteso'
}) {
  const d = disponi(albero)
  const nodo = useRef<HTMLDivElement>(null)
  const [oltre, setOltre] = useState({ sx: false, dx: false, giu: false })
  const diverso = new Set(diversi)
  // il primo diverso è il più in alto, poi il più a sinistra
  const bersaglio = corrente != null ? d.nodi.find((n) => n.id === corrente)
    : d.nodi.filter((n) => diverso.has(n.id)).sort((a, b) => a.y - b.y || a.x - b.x)[0]
  const guarda = () => {
    const e = nodo.current
    if (!e) return
    const n = { sx: e.scrollLeft > 1, dx: e.scrollLeft + e.clientWidth < e.scrollWidth - 1, giu: e.scrollTop + e.clientHeight < e.scrollHeight - 1 }
    setOltre((v) => (v.sx === n.sx && v.dx === n.dx && v.giu === n.giu ? v : n))
  }
  const segui = () => {
    const e = nodo.current
    if (!e || !bersaglio) return
    // +4: il margine del disegno dentro il riquadro
    e.scrollLeft = inVista(bersaglio.x - bersaglio.w / 2 + 4, bersaglio.x + bersaglio.w / 2 + 4, e.scrollLeft, e.clientWidth)
    e.scrollTop = inVista(bersaglio.y - ALTO / 2 + 4, bersaglio.y + ALTO / 2 + 4, e.scrollTop, e.clientHeight)
  }
  const ultimo = useRef(segui)
  ultimo.current = segui
  useEffect(segui, [bersaglio?.id, bersaglio?.x, bersaglio?.y])
  useEffect(() => {
    if (!nodo.current) return
    // se il riquadro cambia misura (compare la riga qui sotto) il nodo torna in vista
    const o = new ResizeObserver(() => { ultimo.current(); guarda() })
    o.observe(nodo.current)
    return () => o.disconnect()
  }, [!d.nodi.length])
  useEffect(guarda)
  if (!d.nodi.length) return <p className="tenue">Albero vuoto (None)</p>
  const scritto = d.nodi.map((n) => n.valore + (diverso.has(n.id) ? ' (diverso)' : '')).join(', ')
  return (
    <div className="albero-cornice">
    <div ref={nodo} className={`albero${oltre.sx ? ' oltre-sx' : ''}${oltre.dx ? ' oltre-dx' : ''}${oltre.giu ? ' oltre-giu' : ''}`}
      onScroll={guarda} tabIndex={0} role="group" aria-label={`${nome}, ${d.nodi.length} nodi`}>
      <svg width={d.larghezza + 4} height={d.altezza + 4} viewBox={`-2 -2 ${d.larghezza + 4} ${d.altezza + 4}`} role="img" aria-label={`${nome}: ${scritto}`}>
        {d.archi.map((a) => <line key={a.a.id} x1={a.da.x} y1={a.da.y + ALTO / 2} x2={a.a.x} y2={a.a.y - ALTO / 2} />)}
        {d.nodi.map((n) => (
          <g key={n.id} className={n.id === corrente ? 'corrente' : diverso.has(n.id) ? `diverso ${segno}` : undefined}
            data-diff={diverso.has(n.id) || undefined}>
            <title>{n.valore}</title>
            <rect x={n.x - n.w / 2} y={n.y - ALTO / 2} width={n.w} height={ALTO} />
            <text x={n.x} y={n.y}>{n.testo}</text>
          </g>
        ))}
      </svg>
    </div>
      {(oltre.sx || oltre.dx || oltre.giu) && <p className="tenue oltre">Continua oltre il bordo tratteggiato: scorri, anche con le frecce.</p>}
      {albero.troncato && <p className="tenue">Albero troncato: è più grande di quanto si disegna.</p>}
    </div>
  )
}
