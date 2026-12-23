/** Disposizione degli alberi: pura, senza DOM. Coordinate = centro del nodo. */
import type { Albero } from '../api'

export const CARATTERE = 8
export const ALTO = 24
export const LIVELLO = 44
const SPAZIO = 12

export type Nodo = { id: number; testo: string; valore: string; x: number; y: number; w: number }
export type Disposizione = { nodi: Nodo[]; archi: { da: Nodo; a: Nodo }[]; larghezza: number; altezza: number }

const corto = (v: string) => (v.length > 16 ? `${v.slice(0, 15)}…` : v)
const largo = (v: string) => Math.max(28, corto(v).length * CARATTERE + 12)

export function disponi(albero: Albero): Disposizione {
  const dati = new Map(albero.nodi.map((n) => [n.id, n]))
  const res: Disposizione = { nodi: [], archi: [], larghezza: 0, altezza: 0 }
  const visti = new Set<number>()
  // un nodo si disegna una volta sola, anche se il dato ha un ciclo
  const prendi = (id: number | null) => {
    const n = id === null ? undefined : dati.get(id)
    if (!n || visti.has(n.id)) return undefined
    visti.add(n.id)
    return n
  }
  const metti = (n: Albero['nodi'][number], x: number, prof: number): Nodo => {
    const w = largo(n.valore)
    const nodo = { id: n.id, testo: corto(n.valore), valore: n.valore, x, y: prof * LIVELLO + ALTO / 2, w }
    res.nodi.push(nodo)
    res.larghezza = Math.max(res.larghezza, x + w / 2)
    res.altezza = Math.max(res.altezza, prof * LIVELLO + ALTO)
    return nodo
  }
  let libero = 0 // primo x non ancora occupato

  /** In ordine: sinistro, nodo, destro. Ogni nodo ha una colonna sua, quindi un figlio solo resta dal suo lato. */
  function binario(id: number | null, prof: number): Nodo | undefined {
    const n = prendi(id)
    if (!n) return undefined
    const sinistro = binario(n.figli[0] ?? null, prof + 1)
    const w = largo(n.valore)
    const nodo = metti(n, libero + w / 2, prof)
    libero += w + SPAZIO
    const destro = binario(n.figli[1] ?? null, prof + 1)
    for (const a of [sinistro, destro]) if (a) res.archi.push({ da: nodo, a })
    return nodo
  }

  /** Il padre sta al centro dei figli; il sottoalbero non è mai più stretto del suo nodo. */
  function generico(id: number | null, prof: number): Nodo | undefined {
    const n = prendi(id)
    if (!n) return undefined
    const da = libero
    const primoNodo = res.nodi.length
    const figli = n.figli.map((f) => generico(f, prof + 1)).filter((f) => !!f)
    const w = largo(n.valore)
    let x = figli.length ? (figli[0].x + figli.at(-1)!.x) / 2 : da + w / 2
    const manca = da + w / 2 - x
    if (manca > 0) {
      for (const d of res.nodi.slice(primoNodo)) d.x += manca
      x += manca
    }
    const nodo = metti(n, x, prof)
    for (const d of res.nodi.slice(primoNodo)) res.larghezza = Math.max(res.larghezza, d.x + d.w / 2)
    libero = Math.max(libero + Math.max(0, manca), x + w / 2 + SPAZIO)
    for (const a of figli) res.archi.push({ da: nodo, a })
    return nodo
  }

  ;(albero.binario ? binario : generico)(albero.radice, 0)
  return res
}

/** Nuovo scorrimento per vedere il tratto [da, a]: fermo se è già in vista, altrimenti lo centra. */
export const inVista = (da: number, a: number, scorso: number, vista: number) =>
  da >= scorso && a <= scorso + vista ? scorso : Math.max(0, (da + a) / 2 - vista / 2)
