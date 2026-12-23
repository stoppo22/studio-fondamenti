import { describe, expect, it } from 'vitest'
import type { Previsione } from '../api'
import { rigaDati } from './esercizio'
import { minuti } from './formato'
import { altroReport, giorno, intervallo, lento, prossimoDaConfermare, titoloEsame, torna } from './oggi'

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
  it('dopo la conferma: il seguente, poi da capo, poi un altro report', () => {
    const no = { confermata: null }, si = { confermata: 'logica' }
    const e = { func1: no, func2: si, ex1: no }
    expect(prossimoDaConfermare(['func1', 'func2', 'ex1'], e, 'func1')).toBe('ex1')
    expect(prossimoDaConfermare(['func1', 'func2', 'ex1'], e, 'ex1')).toBe('func1')
    expect(prossimoDaConfermare(['func1', 'func2'], { func1: no, func2: si }, 'func1')).toBeNull()
    const lista = [{ sessione_id: 'a', esercizio: 'ex1' }, { sessione_id: 'b', esercizio: 'func2' }]
    expect([altroReport(lista, 'a'), altroReport(lista.slice(0, 1), 'a')]).toEqual(['/report/b?es=func2', null])
  })
  it('giorno dell’esame e dopo', () => {
    expect([titoloEsame(1), titoloEsame(0), titoloEsame(-1)]).toEqual([null, 'Oggi c’è l’esame.', 'L’esame è passato.'])
  })
  it('tempi scritti in un modo solo', () => {
    expect([minuti(0), minuti(59), minuti(60)]).toEqual(['meno di 1 min', 'meno di 1 min', '1 min'])
  })
  it('la riga del dato anagrafico da compilare', () => {
    expect(rigaDati('# x\nnome = "Ada"\ncognome = "COGNOME"\nmatricola = "1"')).toBe(3)
    expect(rigaDati('nome = "Ada"\ncognome = "B"')).toBe(1)
    expect(rigaDati('nome = "Ada"\ncognome = "B"\nmatricola = "1"')).toBeNull()
  })
  it('lento solo oltre una volta e mezza', () => {
    expect([lento(15, 10), lento(16, 10), lento(null, 10), lento(16, null)]).toEqual([false, true, false, false])
  })
})
