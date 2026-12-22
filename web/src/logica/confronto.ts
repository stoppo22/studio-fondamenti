import type { Chiamata, Riga } from '../api'

/** `func2([2, 2, 9])`: su più righe se gli argomenti sono lunghi. */
export function chiamataScritta(c: Pick<Chiamata, 'funzione' | 'argomenti'>): string {
  const valori = c.argomenti.map((a) => a.valore.testo)
  const breve = `${c.funzione}(${valori.join(', ')})`
  if (breve.length <= 100 && !breve.includes('\n')) return breve
  return `${c.funzione}(\n${valori.map((v) => `  ${v.replaceAll('\n', '\n  ')},`).join('\n')}\n)`
}

/** La riga a pezzi, con quelli segnati. Gli intervalli contano i caratteri come Python (punti di codice). */
export function pezzi(testo: string, segni: [number, number][]): { testo: string; segnato: boolean }[] {
  const c = Array.from(testo)
  const res: { testo: string; segnato: boolean }[] = []
  let k = 0
  for (const [da, a] of segni) {
    if (da > k) res.push({ testo: c.slice(k, da).join(''), segnato: false })
    res.push({ testo: c.slice(Math.max(k, da), a).join(''), segnato: true })
    k = Math.max(k, a)
  }
  if (k < c.length) res.push({ testo: c.slice(k).join(''), segnato: false })
  return res.filter((p) => p.testo)
}

/** Numeri di riga dei due lati e inizio di ogni blocco di righe diverse. */
export function numerate(righe: Riga[]) {
  let m = 0
  let a = 0
  return righe.map((r, i) => ({
    ...r,
    n_mio: r.mio === null ? null : ++m,
    n_atteso: r.atteso === null ? null : ++a,
    inizio: r.stato !== 'uguale' && (i === 0 || righe[i - 1].stato === 'uguale'),
  }))
}

const TIPI: Record<string, string> = {
  list: 'lista', tuple: 'tupla', dict: 'dizionario', set: 'insieme', str: 'stringa', int: 'intero', float: 'decimale', bool: 'booleano', NoneType: 'None',
}

/** Le testate "Tuo" e "Atteso": con il tipo solo se i due differiscono. */
export function testate(mio: string | null, atteso: string | null): [string, string] {
  const diversi = !!mio && !!atteso && mio !== atteso
  return diversi ? [`Tuo, ${TIPI[mio] ?? mio}`, `Atteso, ${TIPI[atteso] ?? atteso}`] : ['Tuo', 'Atteso']
}

export type Pixel = { data: Uint8ClampedArray; width: number; height: number }

export const colore = (i: Pixel, x: number, y: number): string | null => {
  if (x < 0 || y < 0 || x >= i.width || y >= i.height) return null
  const k = (y * i.width + x) * 4
  const [r, g, b, a] = i.data.subarray(k, k + 4)
  return a === 255 ? `(${r}, ${g}, ${b})` : `(${r}, ${g}, ${b}, ${a})`
}

/** L'immagine delle differenze: l'attesa schiarita, i pixel diversi (o presenti in una sola) pieni di `segno`. */
export function differenze(mio: Pixel, atteso: Pixel, segno: [number, number, number]): Pixel {
  const width = Math.max(mio.width, atteso.width)
  const height = Math.max(mio.height, atteso.height)
  const data = new Uint8ClampedArray(width * height * 4)
  for (let y = 0; y < height; y++)
    for (let x = 0; x < width; x++) {
      const k = (y * width + x) * 4
      const i = (y * mio.width + x) * 4
      const j = (y * atteso.width + x) * 4
      const uguali = x < mio.width && x < atteso.width && y < mio.height && y < atteso.height
        && mio.data[i] === atteso.data[j] && mio.data[i + 1] === atteso.data[j + 1]
        && mio.data[i + 2] === atteso.data[j + 2] && mio.data[i + 3] === atteso.data[j + 3]
      if (uguali) for (let c = 0; c < 3; c++) data[k + c] = 255 - (255 - atteso.data[j + c]) * 0.3 * (atteso.data[j + 3] / 255)
      else data.set(segno, k)
      data[k + 3] = 255
    }
  return { data, width, height }
}
