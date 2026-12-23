import { describe, expect, it } from 'vitest'
import type { Previsione } from '../api'
import { giorno, intervallo, lento, torna } from './oggi'

const adesso = new Date(2026, 11, 31, 23, 30)

describe('oggi', () => {
  it('quando torna, in giorni locali', () => {
    expect(giorno(adesso)).toBe('2026-12-31')
    expect(torna('2027-01-01', adesso)).toBe('Torna domani')
    expect(torna('2027-01-03', adesso)).toBe('Torna il 3 gennaio')
    expect(torna(null, adesso)).toBe('Ripasso finito')
  })
  it('il voto con il suo intervallo, o niente', () => {
    const p = { voto: 18.5, basso: 14, alto: 23 } as Previsione
    expect(intervallo(p)).toBe('Fra 14 e 23, al centro 18,5')
    expect(intervallo({ ...p, voto: null })).toBeNull()
  })
  it('lento solo oltre una volta e mezza', () => {
    expect([lento(15, 10), lento(16, 10), lento(null, 10), lento(16, null)]).toEqual([false, true, false, false])
  })
})
