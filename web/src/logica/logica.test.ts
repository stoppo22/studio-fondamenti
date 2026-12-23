import { describe, expect, it } from 'vitest'
import { datiCompilati, esercizioAlRigo, rigaCorpo, segmenti, soloPass, nonSvolti, righeEsercizio } from './esercizio'
import { durata, fattoreIntero, linguetteDati, numero, puntiEsame, raggruppa, senzaDati, votoEsame } from './formato'
import { blocchi, senzaTitolo } from './testo'

const P = [
  'nome = "NOME"', //                      1
  '', //                                   2
  '# %% ---- FUNC.1 ----', //              3
  '"""', //                                4
  'Func 1: testo di prova', //             5
  '"""', //                                6
  'def func1(a: int) -> int:', //          7
  '    pass', //                           8
  '', //                                   9
  'def aiuto(x):', //                     10
  '    return x', //                      11
  '', //                                  12
  '"""', //                               13
  'Ex 1: testo', //                       14
  '"""', //                               15
  'import tree', //                       16
  'def ex1(t,', //                        17
  '        k):', //                       18
  '    """doc"""', //                     19
  '    # niente', //                      20
  '    return ex1(t, k)', //              21
  '', //                                  22
  "if __name__ == '__main__':", //        23
  '    pass',
].join('\n')
const ids = ['func1', 'ex1']

describe('esercizio dal cursore', () => {
  it('il segmento parte dal testo che precede la def e comprende gli aiuti', () => {
    expect(segmenti(P, ids)).toEqual([
      { id: 'func1', inizio: 3, def: 7 },
      { id: 'ex1', inizio: 12, def: 17 },
    ])
    expect([1, 3, 8, 11, 13, 16, 21].map((r) => esercizioAlRigo(P, ids, r))).toEqual([
      null, 'func1', 'func1', 'func1', 'ex1', 'ex1', 'ex1',
    ])
  })
  it('un aiuto scritto sotto l’intestazione %% resta all’esercizio', () => {
    const c = 'def func1():\n    pass\n# %% FUNC.2\n"""t"""\ndef aiuto():\n    pass\ndef func2():\n    pass'
    expect(esercizioAlRigo(c, ['func1', 'func2'], 6)).toBe('func2')
  })
  it('se il file è cambiato molto conta la def più vicina sopra', () => {
    const c = 'def ex1():\n    x = 1\n\ndef func1():\n    y = 2'
    expect([2, 5].map((r) => esercizioAlRigo(c, ids, r))).toEqual(['ex1', 'func1'])
    expect(esercizioAlRigo('x = 1', ids, 1)).toBeNull()
  })
  it('riga del corpo, anche con la firma su più righe', () => {
    expect([rigaCorpo(P, 'func1'), rigaCorpo(P, 'ex1'), rigaCorpo(P, 'ex9')]).toEqual([8, 19, null])
  })
  it('solo pass = non svolto', () => {
    expect([soloPass(P, 'func1'), soloPass(P, 'ex1')]).toEqual([true, false])
    expect(soloPass('def func1(a) -> int:\n    """d"""\n    # c\n    pass\n\n"""\ntesto\n"""\ndef x():\n  return 1', 'func1')).toBe(true)
    expect(soloPass('def func1(a,\n          b):\n    pass\n', 'func1')).toBe(true)
    expect(soloPass('def func1(a: int): pass', 'func1')).toBe(true)
    expect(soloPass('def func1(a):\n    if a:\n        pass\n    return 0', 'func1')).toBe(false)
  })
  it('non svolto solo se nessun test passa e c’è ancora pass', () => {
    const t = (stato: string) => [{ esercizio: 'func1', stato }, { esercizio: 'ex1', stato: 'fallito' }]
    expect([...nonSvolti(P, t('fallito'), ids)]).toEqual(['func1'])
    expect([...nonSvolti(P, t('ok'), ids)]).toEqual([])
  })
  it('return di una costante vuota = non svolto se nessun test passa', () => {
    const c = 'def func1(a):\n    return []  # da fare\n\ndef ex1(a):\n    return a'
    expect([...nonSvolti(c, [], ids)]).toEqual(['func1'])
    expect(soloPass(c, 'func1')).toBe(false)
  })
  it('righe dell’esercizio, senza il __main__', () => {
    expect([righeEsercizio(P, ids, 'func1'), righeEsercizio(P, ids, 'ex1')]).toEqual([{ da: 7, a: 11 }, { da: 16, a: 21 }])
  })
  it('dati anagrafici come il motore', () => {
    expect(datiCompilati(P)).toBe(false)
    expect(datiCompilati('nome = "Ada"\ncognome = "B" # x\nmatricola = "1"')).toBe(true)
    expect(datiCompilati('nome = "Ada"\ncognome = "B"\nmatricola = "MATRICOLA"')).toBe(false)
  })
})

describe('numeri e tempi', () => {
  it('virgola e al massimo due decimali', () => {
    expect([0.75, 1.5, 32, 0.1 + 0.2, 17.999999, -0].map(numero)).toEqual(['0,75', '1,5', '32', '0,3', '18', '0'])
    expect([10800, 5724.4, -3, 59.6].map(durata)).toEqual(['3:00:00', '1:35:24', '0:00:00', '0:01:00'])
  })
  it('voto che varrebbe all’esame', () => {
    expect(votoEsame({ totale: 32, totale_severo: 26 }, false)).toBe(26)
    expect(votoEsame({ totale: 32, totale_severo: null }, true)).toBe(0)
    expect(senzaDati({ tipo: 'ok', dati_mancanti: true })).toBe(true)
    expect(senzaDati({ tipo: 'ok', dati_mancanti: false })).toBe(false)
    expect(senzaDati({ tipo: 'dati_mancanti' })).toBe(true)
  })
})

describe('testo dell’esercizio per paragrafo', () => {
  const tipi = (t: string) => blocchi(t).map((b) => b.tipo)
  it('prosa a capo, alberi nel disegno', () => {
    const t = [
      'Il valore del percorso è la somma dei nodi.',
      '- Un percorso valido parte dalla radice',
      '  (nodo senza altri figli sotto).',
      '',
      '      5',
      '     /    -2   7',
      '       /',
      '',
      '      1',
      'percorsi:',
      '  5 -> -2  somma = 3',
    ].join('\n')
    expect(tipi(t)).toEqual(['prosa', 'prosa', 'vuota', 'disegno', 'prosa', 'codice'])
    expect(blocchi(t)[3]).toMatchObject({ testo: '      5\n     /    -2   7\n       /\n\n      1' })
  })
  it('una frase non si divide fra due tipi', () => {
    for (const t of [
      "Esempio: se a='ciao' l'invocazione di f(a) dovrà\n         restituire la stringa 'oaic'",
      "La funzione prende in ingresso una stringa\n'b_string' e restituisce la lista [1, 2] delle\n   posizioni con X>=1.",
      "Esempio: nel file img/x.png ci sono i punti del\n   quadrato (1,1), (2,2) con area 4\n   e uno in (9, 9), per cui deve uscire [4].",
    ]) expect(new Set(tipi(t))).toEqual(new Set(['prosa']))
  })
  it('un elenco è tutto dello stesso tipo, i parametri non si fondono', () => {
    const b = blocchi('- nome: una stringa abbastanza lunga da sembrare andata a capo\n- k: un intero\n- [a, b]')
    expect(b.map((x) => x.tipo)).toEqual(['prosa', 'prosa', 'prosa'])
    expect(tipi('primo_valore: la lista dei numeri che arrivano dal file letto\nsecondo (int): quanti tenerne')).toEqual(['prosa', 'prosa'])
  })
  it('codice che continua resta codice; tabelle, matrici e alberi sono disegni', () => {
    expect(tipi("    atteso = {'a': [1, 2],\n              'b': [3]}")).toEqual(['codice'])
    for (const t of ['nome   cognome   voto', '| a | b |', '[[0, 1],\n [1, 0]]\n[0, 1]\n[1, 1]'])
      expect(tipi(t)).toContain('disegno')
    expect(tipi('      __A__\n     |     |\n     B     C')).toEqual(['disegno'])
    for (const t of ['    punti = 50 + 10', 'f([1]) -> 2']) expect(tipi(t)).toEqual(['codice'])
  })
  it('un titolo tra parentesi con una freccia attaccata è prosa', () => {
    expect(tipi('(RICORSIVO) — Cammino più lungo radice->foglia')).toEqual(['prosa'])
  })
  it('immagini a caratteri e contenuti di file restano monospaziati', () => {
    expect(tipi('..x..\n.x.x.\n..x..')).toEqual(['disegno', 'disegno', 'disegno'].slice(0, 1))
    expect(tipi('    Il file contiene due righe:\nuno due tre\nquattro')).toEqual(['prosa', 'codice'])
    expect(senzaTitolo('Func 4: 4+3 punti\nResto', 'func4')).toBe('Resto')
  })
  it('sotto un punto, le voci a sé restano su righe loro', () => {
    const t = '- quanti: numero di pezzi nella scatola iniziale\n  scatola iniziale = [1, 2, 3]\n- "GIRA k" se k > 0: gira k pezzi\n           se k < 0: li rimette\n- cerca nel testo tutte le parole che cominciano con la stessa\n  lettera'
    expect(blocchi(t).map((b) => 'testo' in b && b.testo)).toEqual([
      '- quanti: numero di pezzi nella scatola iniziale', 'scatola iniziale = [1, 2, 3]', '- "GIRA k" se k > 0: gira k pezzi',
      'se k < 0: li rimette', '- cerca nel testo tutte le parole che cominciano con la stessa lettera'])
  })
  it('ricompone le frasi andate a capo nel file', () => {
    expect(blocchi('Moltiplica tra loro i coefficienti di ogni tipo contro\nogni tipo del difensore.')).toHaveLength(1)
  })
  it('toglie il titolo ripetuto, tiene il resto', () => {
    expect(senzaTitolo('Func 1: 2 punti\n\nScrivi.', 'func1')).toBe('Scrivi.')
    expect(senzaTitolo(' ex2: 6 punti\nScrivi.', 'ex2')).toBe('Scrivi.')
    expect(senzaTitolo('Ex 1: 7 punti - albero binario', 'ex1')).toBe('albero binario')
    expect(senzaTitolo('Func 1: 2 punti — Combo', 'func1')).toBe('Combo')
    expect(senzaTitolo('Scrivi func1.', 'func1')).toBe('Scrivi func1.')
  })
})

describe('esito', () => {
  const e = { totale: 16, totale_severo: 10, non_ricorsivi: ['ex1'], esercizi: [{ id: 'func1', punti: 8, punti_severi: 8 }, { id: 'ex1', punti: 8, punti_severi: 2 }] }
  it('l’esercizio non ricorsivo è perso', () => {
    expect([...puntiEsame(e).values()]).toEqual([8, 2])
    expect([...puntiEsame({ ...e, totale_severo: null }).values()]).toEqual([8, 8])
  })
  it('raggruppa i messaggi uguali', () => {
    const t = (nome: string, messaggio: string, stato = 'fallito') => ({ nome, messaggio, stato, errore_tipo: 'E', riga: 3 })
    expect(raggruppa([t('a', 'x'), t('b', 'x'), t('c', 'y'), t('d', 'x', 'ok')]).map((g) => g.nomi)).toEqual([['a', 'b'], ['c']])
  })
  it('linguette: citati, prima gli input, al massimo 4', () => {
    const f = ['func4/a_exp.txt', 'func4/a.txt', 'func4/b.txt', 'func4/c.txt', 'func4/d.txt', 'func4/e.txt', 'backup/func4/a.txt', 'func5/x.png'].map((percorso) => ({ percorso }))
    expect(linguetteDati(f, 'func4', 'niente')).toEqual(['func4/a.txt', 'func4/b.txt', 'func4/c.txt', 'func4/d.txt'])
    expect(linguetteDati(f, 'func4', "apri 'func4/a_exp.txt' e e.txt.")).toEqual(['func4/e.txt', 'func4/a_exp.txt'])
  })
  it('ingrandimento intero', () => {
    expect([fattoreIntero(10, 10, 700, 300), fattoreIntero(900, 100, 700, 300)]).toEqual([30, 1])
  })
})
