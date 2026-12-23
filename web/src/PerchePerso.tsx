import { useEffect, useRef, useState } from 'react'
import { vai } from './ui'
import { api, type Classe, type Errore } from './api'
import { CLASSI, torna } from './logica/oggi'
import type { useRichiesta } from './richiesta'

/** "Perché hai perso i punti": la riga c'è subito, anche mentre la proposta si calcola. */
export default function PerchePerso({ sid, esercizio, errori, salvato, confermato, fuoco, preso, fine }: {
  sid: string; esercizio: string; errori: ReturnType<typeof useRichiesta<Record<string, Errore>>>
  salvato?: Errore; confermato(e: Errore): void
  /** mettere il fuoco sulla causa proposta appena c'è */
  fuoco: boolean; preso(): void
  /** non resta niente da confermare in questo report */
  fine?: { prossimo: string | null }
}) {
  const gruppo = useRef<HTMLDivElement>(null)
  const causa = (i: number) => gruppo.current?.querySelectorAll('button')[i]
  const [scelta, setScelta] = useState<Classe>()
  const [problema, setProblema] = useState('')
  const e = salvato ?? errori.dati?.[esercizio]
  const classe = scelta ?? e?.confermata ?? e?.proposta

  async function conferma() {
    if (!e || !classe) return
    setProblema('')
    try {
      confermato(await api<Errore>(`/sessioni/${sid}/errori/${esercizio}`, { metodo: 'PUT', corpo: { classe } }))
    } catch (x) {
      setProblema((x as Error).message)
    }
  }

  const confermata = !!e && classe === e.confermata
  useEffect(() => {
    if (!fuoco || !e) return
    document.querySelector('tr[aria-selected="true"]')?.scrollIntoView({ block: 'nearest' })
    causa(CLASSI.findIndex(([id]) => id === classe))?.focus()
    preso()
  }, [fuoco, !!e])

  // 1-5 cambia, Invio conferma: ovunque, tranne che su un altro comando
  useEffect(() => {
    if (!e) return
    const f = (k: KeyboardEvent) => {
      if (k.metaKey || k.ctrlKey || k.altKey || k.repeat || document.querySelector('dialog[open]')) return
      const su = k.target as Element
      if (su.closest('input, textarea, select, .monaco-editor')) return
      const n = CLASSI[Number(k.key) - 1]
      if (n) {
        setScelta(n[0])
        causa(Number(k.key) - 1)?.focus()
      } else if (k.key === 'Enter' && !confermata && (su.closest('.cause, .conferma') || !su.closest('button, a, summary, tr'))) void conferma()
      else return
      k.preventDefault()
    }
    addEventListener('keydown', f)
    return () => removeEventListener('keydown', f)
  })

  if (errori.errore)
    return <p className="errore nota">{errori.errore.message} <button className="link" onClick={errori.riprova}>Riprova</button></p>
  if (errori.dati && !e) return null
  return (
    <section className="perche" aria-label="Perché hai perso i punti">
      <p role="status">{e ? e.perche : <span className="tenue">Perché hai perso i punti: sto guardando i test…</span>}</p>
      <div className="scelte">
        <div className="cause" role="group" aria-label="Perché hai perso i punti" ref={gruppo}>
          {CLASSI.map(([id, nome], i) => (
          <button key={id} disabled={!e} aria-pressed={classe === id} aria-keyshortcuts={`${i + 1}`} onClick={() => setScelta(id)}>
            <kbd>{i + 1}</kbd> {nome}
          </button>
        ))}
        </div>
        <button className="conferma" disabled={!e || confermata} aria-keyshortcuts="Enter" onClick={() => void conferma()}>
          {confermata ? 'Confermata' : <>Conferma <kbd>Invio</kbd></>}
        </button>
      </div>
      <p className="tenue">{e ? torna(e.torna, new Date()) : '\u00a0'}</p>
      {fine && (
        <p role="status">{fine.prossimo
          ? <button className="primario" autoFocus onClick={() => vai(fine.prossimo!)}>Prossimo report da classificare</button>
          : <>Hai classificato tutto. <button className="link" autoFocus onClick={() => vai('/')}>Torna a Oggi</button></>}</p>
      )}
      {problema && <p className="errore" role="alert">{problema}</p>}
    </section>
  )
}
