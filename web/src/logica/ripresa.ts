/** Riprende un modello dell'editor tenuto vivo: si cambia solo il pezzo diverso, l'annulla resta. */

type Punto = { lineNumber: number; column: number }
export type Modello = {
  getValue(): string
  getPositionAt(offset: number): Punto
  pushStackElement(): void
  pushEditOperations(
    prima: [], modifiche: { range: { startLineNumber: number; startColumn: number; endLineNumber: number; endColumn: number }; text: string }[], dopo: () => null,
  ): unknown
}

/** Sostituisce solo il pezzo cambiato: cursore e annullamento restano. */
export function sostituisci(m: Modello, testo: string) {
  const vecchio = m.getValue()
  let a = 0
  while (a < vecchio.length && vecchio[a] === testo[a]) a++
  let b = 0
  while (b < vecchio.length - a && b < testo.length - a && vecchio[vecchio.length - 1 - b] === testo[testo.length - 1 - b]) b++
  const da = m.getPositionAt(a)
  const fine = m.getPositionAt(vecchio.length - b)
  m.pushStackElement()
  m.pushEditOperations([], [{
    range: { startLineNumber: da.lineNumber, startColumn: da.column, endLineNumber: fine.lineNumber, endColumn: fine.column },
    text: testo.slice(a, testo.length - b),
  }], () => null)
  m.pushStackElement()
}

/** `testo` è quello deciso dalla coda dei salvataggi; se il modello ha altro, quell'altro si mette da parte. */
export function riprendi<M extends Modello>(m: M, testo: string, accantona: (codice: string) => void): M {
  const vecchio = m.getValue()
  if (vecchio !== testo) {
    accantona(vecchio)
    sostituisci(m, testo)
  }
  return m
}
