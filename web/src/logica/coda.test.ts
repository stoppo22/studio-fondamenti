import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { Coda, type DalServer, type Locale } from './coda'

const errore = (codice?: string) => Object.assign(new Error('no'), { codice })

function finto() {
  const s = {
    server: { codice: 'a', versione: 0, salvato_il: null, stato: 'in_corso' } as DalServer,
    spento: false,
    lento: 0,
    perdiRisposta: false,
    inCorso: 0,
    massimo: 0,
    puts: 0,
    locale: null as Locale | null,
    accantonati: [] as string[],
  }
  const coda = () =>
    new Coda({
      async invia(codice, versione) {
        s.puts++
        s.massimo = Math.max(s.massimo, ++s.inCorso)
        try {
          if (s.lento) await new Promise((r) => setTimeout(r, s.lento))
          if (s.spento) throw errore()
          if (s.server.stato !== 'in_corso') throw errore('sessione_chiusa')
          if (versione !== s.server.versione) throw errore('versione_vecchia')
          s.server = { ...s.server, codice, versione: versione + 1, salvato_il: 'ora' }
          if (s.perdiRisposta) {
            s.perdiRisposta = false
            throw errore()
          }
          return { versione: s.server.versione, salvato_il: 'ora' }
        } finally {
          s.inCorso--
        }
      },
      async rileggi() {
        return { ...s.server }
      },
      memoria: {
        leggi: () => s.locale,
        scrivi: (l) => (s.locale = l),
        accantona: (c) => s.accantonati.push(c),
      },
      cambiato: () => {},
    })
  return { s, coda }
}

beforeEach(() => vi.useFakeTimers())
afterEach(() => vi.useRealTimers())
const passa = (ms: number) => vi.advanceTimersByTimeAsync(ms)

describe('coda dei salvataggi', () => {
  it('salva 800 ms dopo l’ultimo tasto, scrivendo subito in memoria', async () => {
    const { s, coda } = finto()
    const c = coda()
    c.avvia(s.server)
    c.modifica('b')
    expect(s.locale).toMatchObject({ codice: 'b', versione: 0, sporco: true })
    await passa(500)
    c.modifica('bc')
    await passa(799)
    expect(s.puts).toBe(0)
    await passa(1)
    expect(s.server.codice).toBe('bc')
    expect(s.locale).toMatchObject({ sporco: false, versione: 1 })
  })

  it('server spento: riprova ogni 3 s senza perdere il testo', async () => {
    const { s, coda } = finto()
    const c = coda()
    c.avvia(s.server)
    s.spento = true
    c.modifica('b')
    await passa(800)
    expect(c.stato).toBe('errore')
    expect(s.locale).toMatchObject({ codice: 'b', sporco: true })
    await passa(6000)
    expect(s.puts).toBe(3)
    s.spento = false
    await passa(3000)
    expect([s.server.codice, c.stato]).toEqual(['b', 'salvato'])
  })

  it('risposta lenta: una sola richiesta alla volta, alla fine l’ultimo testo', async () => {
    const { s, coda } = finto()
    const c = coda()
    c.avvia(s.server)
    s.lento = 2000
    c.modifica('b')
    await passa(900)
    c.modifica('bc')
    c.modifica('bcd')
    const fatto = c.salva()
    await passa(10000)
    expect(await fatto).toBe(true)
    expect([s.server.codice, s.massimo, s.puts]).toEqual(['bcd', 1, 2])
  })

  it('409 vero: si ferma, non sovrascrive, e tiene il testo scartato', async () => {
    const { s, coda } = finto()
    const c = coda()
    c.avvia(s.server)
    s.server = { ...s.server, codice: 'altrove', versione: 5 }
    c.modifica('mio')
    await passa(800)
    expect(c.stato).toBe('conflitto')
    c.modifica('mio2')
    await passa(10000)
    expect([s.server.codice, s.puts]).toEqual(['altrove', 1])
    expect(await c.salva()).toBe(false)
    c.risolvi('locale')
    await passa(0)
    expect([s.server.codice, s.accantonati]).toEqual(['mio2', ['altrove']])
  })

  it('409 risolto col testo del server: il mio resta da parte', async () => {
    const { s, coda } = finto()
    const c = coda()
    c.avvia(s.server)
    s.server = { ...s.server, codice: 'altrove', versione: 5 }
    c.modifica('mio')
    await passa(800)
    expect(c.risolvi('server')).toBe('altrove')
    expect(s.accantonati).toEqual(['mio'])
    expect(s.server.codice).toBe('altrove')
  })

  it('risposta persa dopo una PUT riuscita: non è un conflitto', async () => {
    const { s, coda } = finto()
    const c = coda()
    c.avvia(s.server)
    s.perdiRisposta = true
    c.modifica('b')
    await passa(800)
    c.modifica('bc')
    await passa(800)
    expect([c.stato, s.server.codice]).toEqual(['salvato', 'bc'])
  })

  it('riapertura: testo locale più nuovo sulla stessa versione, lo usa e lo salva', async () => {
    const { s, coda } = finto()
    s.locale = { codice: 'nuovo', versione: 0, quando: 'x', sporco: true }
    const c = coda()
    expect(c.avvia(s.server)).toBe('nuovo')
    await passa(0)
    expect(s.server.codice).toBe('nuovo')
  })

  it('riapertura: versione diversa, chiede; locale già salvato, vince il server', async () => {
    const { s, coda } = finto()
    s.server = { ...s.server, codice: 'server', versione: 3 }
    s.locale = { codice: 'vecchio', versione: 1, quando: 'x', sporco: true }
    const c = coda()
    expect(c.avvia(s.server)).toBe('vecchio')
    await passa(5000)
    expect([c.stato, s.puts]).toEqual(['conflitto', 0])
    s.locale = { codice: 'vecchio', versione: 1, quando: 'x', sporco: false }
    expect(coda().avvia(s.server)).toBe('server')
  })

  it('sessione chiusa: smette di inviare ma tiene il testo', async () => {
    const { s, coda } = finto()
    const c = coda()
    c.avvia(s.server)
    s.server.stato = 'consegnata'
    c.modifica('b')
    await passa(10000)
    expect([c.stato, s.puts, s.locale?.codice, s.locale?.sporco]).toEqual(['chiusa', 1, 'b', true])
  })

  it('cambiato dal terminale e nulla in sospeso: adotta il testo e mette da parte il vecchio', async () => {
    const { s, coda } = finto()
    const c = coda()
    c.avvia(s.server)
    s.server = { ...s.server, codice: 'dal terminale', versione: 1 }
    expect(await c.altrove(1)).toBe('dal terminale')
    expect([c.testo, c.stato, c.sporco, s.accantonati, s.puts]).toEqual(['dal terminale', 'salvato', false, ['a'], 0])
  })

  it('cambiato dal terminale con modifiche in sospeso: conflitto', async () => {
    const { s, coda } = finto()
    const c = coda()
    c.avvia(s.server)
    c.modifica('mio')
    s.server = { ...s.server, codice: 'dal terminale', versione: 1 }
    expect(await c.altrove(1)).toBeNull()
    expect([c.stato, c.testo, s.server.codice]).toEqual(['conflitto', 'mio', 'dal terminale'])
  })

  it('con una PUT in volo la versione più alta è la propria: nessun conflitto', async () => {
    const { s, coda } = finto()
    const c = coda()
    c.avvia(s.server)
    s.lento = 1000
    c.modifica('b')
    await passa(900)
    expect(await c.altrove(1)).toBeNull()
    await passa(2000)
    expect([await c.altrove(1), c.stato]).toEqual([null, 'salvato'])
  })
})
