import { describe, expect, it } from 'vitest'
import type { Albero, Frame, Passo, Riga, Traccia } from '../api'
import { disponi, ALTO } from './albero'
import { chiamataScritta, colore, differenze, numerate, pezzi, testate, type Pixel } from './confronto'
import { cambiate, chiamate, nascita, partenza, stessoLivello, visibili } from './passi'

const nodo = (id: number, figli: (number | null)[] = [], valore = String(id)) => ({ id, valore, figli })
const bin = (nodi: ReturnType<typeof nodo>[]): Albero => ({ radice: nodi[0]?.id ?? null, nodi, binario: true, troncato: false })

function senzaSovrapposizioni(a: Albero) {
  const { nodi, larghezza } = disponi(a)
  expect(nodi.length).toBe(a.nodi.length)
  for (const n of nodi) {
    expect(n.x - n.w / 2).toBeGreaterThanOrEqual(0)
    expect(n.x + n.w / 2).toBeLessThanOrEqual(larghezza)
  }
  const perRiga = new Map<number, typeof nodi>()
  for (const n of nodi) perRiga.set(n.y, [...(perRiga.get(n.y) ?? []), n])
  for (const riga of perRiga.values()) {
    riga.sort((x, y) => x.x - y.x)
    for (let i = 1; i < riga.length; i++) expect(riga[i].x - riga[i].w / 2).toBeGreaterThanOrEqual(riga[i - 1].x + riga[i - 1].w / 2)
  }
}

describe('alberi', () => {
  it('un figlio solo resta dal suo lato', () => {
    const x = (a: Albero) => new Map(disponi(a).nodi.map((n) => [n.id, n.x]))
    const destro = x(bin([nodo(1, [null, 2]), nodo(2, [null, null])]))
    expect(destro.get(2)!).toBeGreaterThan(destro.get(1)!)
    const sinistro = x(bin([nodo(1, [2, null]), nodo(2, [null, null])]))
    expect(sinistro.get(2)!).toBeLessThan(sinistro.get(1)!)
  })
  it('200 nodi: completo, catena e n-ario senza sovrapposizioni', () => {
    senzaSovrapposizioni(bin(Array.from({ length: 200 }, (_, i) => nodo(i, [2 * i + 1 < 200 ? 2 * i + 1 : null, 2 * i + 2 < 200 ? 2 * i + 2 : null], 'x'.repeat(i % 30)))))
    senzaSovrapposizioni(bin(Array.from({ length: 200 }, (_, i) => nodo(i, [null, i < 199 ? i + 1 : null]))))
    const nario = Array.from({ length: 200 }, (_, i) => nodo(i, [1, 2, 3].map((k) => 3 * i + k).filter((k) => k < 200), i % 7 ? '1' : 'un nome lunghissimo'))
    senzaSovrapposizioni({ ...bin(nario), binario: false })
    senzaSovrapposizioni({ ...bin([nodo(0, [1], 'una radice molto larga'), nodo(1, [2]), nodo(2)]), binario: false })
  })
  it('vuoto, e un ciclo non blocca', () => {
    expect(disponi(bin([]))).toMatchObject({ nodi: [], larghezza: 0, altezza: 0 })
    expect(disponi(bin([nodo(1, [1, null])])).nodi).toHaveLength(1)
    expect(disponi(bin([nodo(1)])).altezza).toBe(ALTO)
  })
})

describe('confronto', () => {
  const v = (testo: string) => ({ nome: 'a', valore: { tipo: 'list', testo, troncato: false, albero: null } })
  it('la chiamata come si scriverebbe', () => {
    expect(chiamataScritta({ funzione: 'func2', argomenti: [v('[2, 2, 9]')] })).toBe('func2([2, 2, 9])')
    expect(chiamataScritta({ funzione: 'f', argomenti: [v('[\n  1,\n]'), v('2')] })).toBe('f(\n  [\n    1,\n  ],\n  2,\n)')
  })
  it('pezzi segnati, anche con caratteri fuori dal piano base', () => {
    expect(pezzi('a😀bc', [[2, 3]])).toEqual([{ testo: 'a😀', segnato: false }, { testo: 'b', segnato: true }, { testo: 'c', segnato: false }])
  })
  it('numeri di riga e inizi dei blocchi diversi', () => {
    const r = (stato: Riga['stato'], mio: string | null, atteso: string | null): Riga => ({ stato, mio, atteso, segni_mio: [], segni_atteso: [] })
    const n = numerate([r('uguale', 'a', 'a'), r('manca', null, 'b'), r('diversa', 'x', 'c'), r('uguale', 'd', 'd'), r('in_piu', 'e', null)])
    expect(n.map((x) => [x.n_mio, x.n_atteso, x.inizio])).toEqual([[1, 1, false], [null, 2, true], [2, 3, false], [3, 4, false], [4, null, true]])
  })
  it('il tipo in testata solo se cambia', () => {
    expect(testate('tuple', 'list')).toEqual(['Tuo, tupla', 'Atteso, lista'])
    expect(testate('list', 'list')).toEqual(['Tuo', 'Atteso'])
  })
  it('differenze fra immagini, anche di altre dimensioni', () => {
    const img = (width: number, ...px: number[][]): Pixel => ({ width, height: px.length / width, data: new Uint8ClampedArray(px.flat()) })
    const d = differenze(img(1, [0, 0, 0, 255]), img(2, [0, 0, 0, 255], [9, 9, 9, 255]), [1, 2, 3])
    expect([d.width, d.height, colore(d, 0, 0), colore(d, 1, 0), colore(d, 2, 0)]).toEqual([2, 1, '(178, 178, 178)', '(1, 2, 3)', null])
  })
})

const fr = (id: number, genitore: number | null, da: number, a: number | null, eccezione: string | null = null): Frame =>
  ({ id, genitore, funzione: 'ex1', argomenti: String(id), ritorno: null, eccezione, da, a })
const passo = (frame: number, evento: Passo['evento'] = 'riga', varr: Record<string, number> = {}): Passo =>
  ({ riga: 1, evento, frame, var: varr, albero: null, stampato: 0 })

describe('passo passo', () => {
  // 0 chiama 1 (che chiama 2), poi 0 continua
  const passi = [passo(0), passo(0), passo(1), passo(2), passo(2, 'ritorno'), passo(1), passo(1, 'ritorno'), passo(0), passo(0, 'ritorno')]
  const frame = [fr(0, null, 0, 8), fr(1, 0, 2, 6), fr(2, 1, 3, 4)]
  it('stesso livello salta le chiamate e, finito il frame, torna al chiamante', () => {
    expect(stessoLivello(passi, frame, 1, 1)).toBe(7)
    expect(stessoLivello(passi, frame, 7, -1)).toBe(1)
    expect(stessoLivello(passi, frame, 2, 1)).toBe(5)
    expect(stessoLivello(passi, frame, 4, 1)).toBe(5)
    expect(stessoLivello(passi, frame, 3, -1)).toBe(2)
    expect(stessoLivello(passi, frame, 8, 1)).toBe(8)
    expect(stessoLivello(passi, frame, 0, -1)).toBe(0)
  })
  it('si parte da dove nasce l’errore, ignorando le eccezioni catturate', () => {
    const t = { passi: [passo(0), passo(0, 'eccezione'), passo(1), passo(1, 'eccezione'), passo(0, 'eccezione')], frame: [fr(0, null, 0, 4, 'KeyError'), fr(1, 0, 2, 3, 'KeyError')], fine: 'eccezione' } as const
    expect(partenza({ ...t, passi: [...t.passi], frame: [...t.frame] })).toBe(1)
    const catturata = { passi: [passo(1, 'eccezione'), passo(0, 'eccezione')], frame: [fr(0, null, 0, 1, 'E'), fr(1, 0, 0, 0)], fine: 'eccezione' as const }
    expect(nascita(catturata)).toBe(1)
    expect(partenza({ ...catturata, fine: 'ritorno' })).toBe(0)
    expect(partenza({ passi: [passo(0), passo(1)], frame: [fr(0, null, 0, null), fr(1, 0, 1, null)], fine: 'eccezione' })).toBe(1)
  })
  it('variabili appena cambiate', () => {
    const valori = [{ tipo: 'int', testo: '1', nodo: null }, { tipo: 'int', testo: '2', nodo: null }]
    const t: Pick<Traccia, 'passi' | 'valori'> = { valori, passi: [passo(0, 'riga', { a: 0 }), passo(1, 'riga', { z: 1 }), passo(0, 'riga', { a: 0, b: 1 })] }
    expect([...cambiate(t, 2)]).toEqual(['b'])
    expect([...cambiate(t, 0)]).toEqual([])
  })
  it('le chiamate future non si vedono', () => {
    expect(chiamate(frame, 2).map((r) => [r.f.id, r.prof])).toEqual([[0, 0], [1, 1]])
  })
  it('oltre 200 i rami finiti si chiudono, e si possono riaprire; 2.000 chiamate subito', () => {
    const molti = [fr(0, null, 0, null), fr(1, 0, 1, 500), ...Array.from({ length: 2000 }, (_, i) => fr(i + 2, 1, i + 2, i + 2)), fr(3000, 0, 4000, null)]
    const inizio = performance.now()
    expect(chiamate(molti, 4000).map((r) => r.f.id)).toEqual([0, 1, 3000])
    expect(chiamate(molti, 4000, new Set([1]))).toHaveLength(2003)
    expect(chiamate(molti, 150)).toHaveLength(151)
    expect(performance.now() - inizio).toBeLessThan(300)
  })
  it('si disegna solo la finestra', () => {
    expect(visibili(0, 220, 22, 5000)).toEqual({ da: 0, a: 20 })
    expect(visibili(2200, 220, 22, 5000)).toEqual({ da: 95, a: 115 })
    expect(visibili(99999, 220, 22, 3)).toEqual({ da: 0, a: 3 })
  })
})
