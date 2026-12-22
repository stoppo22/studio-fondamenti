import type { Albero as Dati } from './api'
import { ALTO, disponi } from './logica/albero'

/** `corrente`: nodo in fondo pieno. `diversi`: nodi con il fondo `segno` e il bordo tratteggiato. */
export default function Albero({ albero, nome, corrente, diversi, segno }: {
  albero: Dati; nome: string; corrente?: number | null; diversi?: number[]; segno?: 'mio' | 'atteso'
}) {
  const d = disponi(albero)
  if (!d.nodi.length) return <p className="tenue">Albero vuoto (None)</p>
  const diverso = new Set(diversi)
  const scritto = d.nodi.map((n) => n.valore + (diverso.has(n.id) ? ' (diverso)' : '')).join(', ')
  return (
    <div className="albero" tabIndex={0} role="group" aria-label={`${nome}, ${d.nodi.length} nodi`}>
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
      {albero.troncato && <p className="tenue">Albero troncato: è più grande di quanto si disegna.</p>}
    </div>
  )
}
