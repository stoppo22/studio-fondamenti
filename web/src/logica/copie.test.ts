import { describe, expect, it } from 'vitest'
import { messiDaParte, sfoltisci } from './copie'

function cassetto(dati: Record<string, string>) {
  const m = new Map(Object.entries(dati))
  return { get length() { return m.size }, key: (i: number) => [...m.keys()][i] ?? null, getItem: (k: string) => m.get(k) ?? null, removeItem: (k: string) => void m.delete(k) }
}
const copia = (codice: string, sporco = true, quando = '2026-01-01T10:00:00Z') => JSON.stringify({ codice, sporco, quando, versione: 1 })

describe('testi solo nel browser', () => {
  const c = cassetto({
    'codice.s.A': copia('mio'),
    'codice.s.B': copia('di B', true, '2026-01-01T11:00:00Z'),
    'codice.s.C': copia('salvato', false),
    'codice.s': copia('vecchio formato', true, '2026-01-01T09:00:00Z'),
    'codice.s.D': copia('server'),
    'codice.altra.B': copia('no'),
    'scartato.s.2026-01-01T12:00:00Z': 'scartato',
    'scartato.s.2026-01-01T08:00:00Z': 'di B',
  })
  it('le altre schede e gli scartati, senza la mia, i salvati e i doppi', () => {
    expect(messiDaParte(c, 's', 'server', 'A').map((m) => [m.codice, m.origine])).toEqual([
      ['scartato', 'scartato'], ['di B', 'copia'], ['vecchio formato', 'copia'],
    ])
  })
  it('sfoltisce solo ciò che è uguale al server', () => {
    sfoltisci(c, 's', 'server')
    expect([c.getItem('codice.s.D'), c.getItem('codice.s.B') !== null]).toEqual([null, true])
  })
})
