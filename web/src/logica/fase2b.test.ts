import { inBreve } from './testo'
import { describe, expect, it, vi } from 'vitest'
import { inVista } from './albero'
import { Coda, type DalServer, type Locale } from './coda'
import { messiDaParte } from './copie'
import { motivoConferma, prossimoNonRisolto } from './esercizio'
import { vincoliMancati } from './formato'
import { riprendi, type Modello } from './ripresa'

/** Un modello dell'editor di una sola riga, con l'annulla. */
function modello(testo: string) {
  const prima: string[] = []
  const m = {
    testo,
    annulla: () => { m.testo = prima.pop() ?? m.testo },
    getValue: () => m.testo,
    getPositionAt: (o: number) => ({ lineNumber: 1, column: o + 1 }),
    pushStackElement() {},
    pushEditOperations(_: [], [e]: Parameters<Modello['pushEditOperations']>[1]) {
      prima.push(m.testo)
      m.testo = m.testo.slice(0, e.range.startColumn - 1) + e.text + m.testo.slice(e.range.endColumn - 1)
    },
  }
  return m
}

const server = (codice: string, versione: number): DalServer => ({ codice, versione, salvato_il: null, stato: 'in_corso' })
function coda(locale: Locale | null, invia = vi.fn()) {
  const accantonati: string[] = []
  const memoria = { leggi: () => locale, scrivi: () => {}, accantona: (c: string) => void accantonati.push(c) }
  return { c: new Coda({ invia, rileggi: async () => server('', 0), memoria, cambiato() {} }), accantonati, memoria, invia }
}

describe('andata e ritorno dal passo passo', () => {
  it('stesso testo: il modello non si tocca', () => {
    const m = modello('mio')
    const { c, accantonati, memoria } = coda(null)
    riprendi(m, c.avvia(server('mio', 3)), memoria.accantona)
    expect([m.testo, accantonati]).toEqual(['mio', []])
  })
  it('cambiato in un’altra scheda: entra quello del server, il mio è da parte e si può annullare', () => {
    const m = modello('a = 1')
    const { c, accantonati, memoria } = coda({ codice: 'a = 1', versione: 3, quando: 'x', sporco: false })
    riprendi(m, c.avvia(server('a = 2', 4)), memoria.accantona)
    expect([m.testo, accantonati]).toEqual(['a = 2', ['a = 1']])
    m.annulla()
    expect(m.testo).toBe('a = 1')
  })
  it('non salvato e il server è avanti: resta il mio e si chiede, senza inviare nulla', () => {
    const m = modello('mio')
    const { c, invia } = coda({ codice: 'mio', versione: 3, quando: 'x', sporco: true })
    riprendi(m, c.avvia(server('altro', 4)), () => {})
    expect([m.testo, c.stato, invia.mock.calls.length]).toEqual(['mio', 'conflitto', 0])
  })
})

const lancio = (stati: string[], non: string[] = []) => ({ codice: 'c', esito: { non_ricorsivi: non, test: stati.map((stato) => ({ esercizio: 'func1', stato })) } })

describe('Ho finito', () => {
  it('chiede conferma se non è tutto a posto', () => {
    expect(motivoConferma(lancio(['ok', 'ok']), 'c', 'func1')).toBeNull()
    expect(motivoConferma(lancio(['ok', 'fallito']), 'c', 'func1')).toBe('falliti')
    expect(motivoConferma(lancio(['ok'], ['func1']), 'c', 'func1')).toBe('falliti')
    expect(motivoConferma(lancio(['ok']), 'd', 'func1')).toBe('cambiato')
    expect(motivoConferma(null, 'c', 'func1')).toBe('mai')
  })
})

describe('report di un esercizio', () => {
  const e = ['func1', 'func2', 'func3', 'ex1'].map((id) => ({ id, massimo: 2, verificato: id !== 'func3' }))
  it('propone il primo non risolto dopo questo, poi da capo', () => {
    expect(prossimoNonRisolto(e, 'func1', [new Map([['func2', 1]])])).toBe('func2')
    expect(prossimoNonRisolto(e, 'func2', [new Map()])).toBe('ex1')
    expect(prossimoNonRisolto(e, 'ex1', [new Map([['func1', 2]])])).toBe('func2')
    expect(prossimoNonRisolto(e, 'func1', [new Map([['func2', 2], ['ex1', 2]])])).toBeNull()
  })
  it('dice solo i vincoli non rispettati', () => {
    expect(vincoliMancati([{ tipo: 'func', richiesti: 3, risolti: 2 }, { tipo: 'ex', richiesti: 1, risolti: 1 }])).toEqual(['2 func risolte su 3 richieste'])
    expect(vincoliMancati([{ tipo: 'ex', richiesti: 2, risolti: 1 }])).toEqual(['1 ex risolto su 2 richiesti'])
    expect(vincoliMancati(undefined)).toEqual([])
  })
})

describe('alberi', () => {
  it('lo scorrimento si muove solo se il nodo esce dalla vista', () => {
    expect(inVista(10, 30, 0, 100)).toBe(0)
    expect(inVista(200, 220, 0, 100)).toBe(160)
    expect(inVista(10, 30, 50, 100)).toBe(0)
  })
})

describe('messi da parte', () => {
  const cassetto = (codice: string) => ({ length: 1, key: () => 'scartato.s.2026', getItem: () => codice, removeItem() {} })
  const ora = 'def f():\n    x = 1\n    return x\n'
  it('compare solo se ci sono righe che il testo attuale non ha', () => {
    expect(messiDaParte(cassetto('def f():\n    pass\n'), 's', ora)).toEqual([])
    expect(messiDaParte(cassetto('def f():\n    return x\n'), 's', ora)).toEqual([])
    expect(messiDaParte(cassetto('def f():\n    y = 2\n'), 's', ora)).toHaveLength(1)
  })
})

it('una riga per riconoscere l’esercizio', () => {
  expect(inBreve('Ex 2: 6 punti (RICORSIVO) — Somma dei livelli\n\nDEFINIZIONE', 'ex2')).toBe('Somma dei livelli')
  expect(inBreve(' Ex2: 6 punti\n**Usa la ricorsione.**\n\nScrivere la funzione\nex2(L, k).\n\nEsempio', 'ex2')).toBe('Scrivere la funzione ex2(L, k).')
})
