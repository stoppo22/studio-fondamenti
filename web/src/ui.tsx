import { useEffect, useRef, useState, type CSSProperties, type KeyboardEvent, type ReactNode } from 'react'
import type { Test } from './api'
import { numero } from './logica/formato'
import { scegli, scelta, type Scelta } from './tema'

export function vai(percorso: string, sostituisci = false) {
  history[sostituisci ? 'replaceState' : 'pushState'](null, '', percorso)
  dispatchEvent(new PopStateEvent('popstate'))
}

export type Segmento = { id: string; massimo: number; presi: number | null }

export function Regolo({ esercizi, soglia, aperto, scegli, tasto }: {
  esercizi: Segmento[]; soglia: number; aperto: string | null; scegli(id: string): void; tasto?: string
}) {
  const totale = esercizi.reduce((s, e) => s + e.massimo, 0)
  return (
    <nav className="regolo" aria-label="Esercizi">
      {esercizi.map((e, i) => {
        const voto = e.presi === null ? `${numero(e.massimo)}` : `${numero(e.presi)}/${numero(e.massimo)}`
        const stato = e.presi === null ? `vale ${numero(e.massimo)}` : `${numero(e.presi)} su ${numero(e.massimo)}`
        return (
          <button key={e.id} className={`seg${aperto === e.id ? ' qui' : ''}`} onClick={() => scegli(e.id)}
            aria-current={aperto === e.id ? 'true' : undefined} aria-label={`${e.id}, ${stato} punti`}
            title={tasto && i < 7 ? `${e.id} (${tasto}${i + 1})` : e.id}
            style={{ '--p': e.massimo || 1, '--f': e.presi ?? 0, '--l': e.id.length } as CSSProperties}>
            <b>{e.id}</b><span>{voto}</span>
            <i className="tacche" /><i className="pieno" />
            {e.presi !== null && e.presi < e.massimo - 1e-6 && <i className="perso" />}
          </button>
        )
      })}
      {totale > 0 && soglia <= totale && (
        <div className="soglia" aria-hidden="true" style={{ left: `${(100 * soglia) / totale}%` }}><i>soglia {numero(soglia)}</i></div>
      )}
    </nav>
  )
}

const STATI = { ok: 'passato', fallito: 'fallito', timeout: 'bloccato', non_eseguito: 'non eseguito' }

export function Quadrati({ test, nonSvolto }: { test: Test[]; nonSvolto?: boolean }) {
  return (
    <span className="quadrati">
      {test.map((t) => {
        const stato = nonSvolto ? 'non_eseguito' : t.stato
        const nome = `${t.nome}: ${nonSvolto ? 'non svolto' : STATI[t.stato]}`
        return <span key={t.nome} className={`q ${stato}`} role="img" aria-label={nome} title={nome} />
      })}
    </span>
  )
}

/** Testo che può essere enorme: oltre 2.000 caratteri si mostra a richiesta. */
export function Lungo({ testo, classe }: { testo: string; classe?: string }) {
  const [tutto, setTutto] = useState(false)
  return (
    <>
      <pre className={`lungo ${classe ?? ''}`}>{tutto ? testo : testo.slice(0, 2000)}</pre>
      {!tutto && testo.length > 2000 && <button className="link" onClick={() => setTutto(true)}>Mostra tutto</button>}
    </>
  )
}

/** Dove va il fuoco se l'elemento di prima non c'è più: l'esame ci mette l'editor. */
export const ripiego = { fuoco: () => {} }

/** Dialogo modale nativo: il focus resta dentro, Esc annulla. Chiusa, il fuoco torna dov'era. */
export function Finestra({ titolo, chiudi, children }: { titolo: string; chiudi(): void; children: ReactNode }) {
  const ref = useRef<HTMLDialogElement>(null)
  const [prima] = useState(() => document.activeElement as HTMLElement | null)
  useEffect(() => {
    const d = ref.current!
    if (!d.open) d.showModal()
    // il fuoco va dove non fa danni se si preme Invio
    d.querySelector<HTMLElement>('[data-fuoco]')?.focus()
    return () => {
      d.close()
      requestAnimationFrame(() => {
        if (document.querySelector('dialog[open]')) return
        if (prima?.isConnected && prima !== document.body && !prima.matches(':disabled')) prima.focus()
        else ripiego.fuoco()
      })
    }
  }, [])
  return (
    <dialog ref={ref} aria-label={titolo}
      // Invio tenuto premuto non deve confermare ciò che ha appena aperto
      onKeyDown={(e) => { if (e.repeat && e.key === 'Enter') e.preventDefault() }} onCancel={(e) => { e.preventDefault(); chiudi() }}
      onClose={(e) => { if (!e.currentTarget.isConnected) return; chiudi(); requestAnimationFrame(() => { const d = ref.current; if (d && !d.open) d.showModal() }) }}>
      <h2>{titolo}</h2>
      {children}
    </dialog>
  )
}

export function Tema() {
  const [s, setS] = useState<Scelta>(scelta)
  return (
    <label className="tema">
      Tema{' '}
      <select value={s} onChange={(e) => { const v = e.target.value as Scelta; setS(v); scegli(v) }}>
        <option value="sistema">di sistema</option>
        <option value="chiaro">chiaro</option>
        <option value="scuro">scuro</option>
      </select>
    </label>
  )
}

/** Il testo di attesa compare solo dopo 400 ms. */
export function Attesa({ testo = 'Caricamento…' }: { testo?: string }) {
  const [visibile, setVisibile] = useState(false)
  useEffect(() => {
    const t = setTimeout(() => setVisibile(true), 400)
    return () => clearTimeout(t)
  }, [])
  return <p className="attesa" role="status">{visibile ? testo : ''}</p>
}

export function Navigazione({ qui }: { qui: 'Oggi' | 'Prove' }) {
  return (
    <nav className="navigazione" aria-label="Schermate">
      {(['Oggi', 'Prove'] as const).map((n) => (
        <button key={n} aria-current={n === qui ? 'page' : undefined} onClick={() => vai(n === 'Oggi' ? '/' : '/prove')}>{n}</button>
      ))}
    </nav>
  )
}

/** Su e giù fra le righe di una tabella. */
export function frecce(e: KeyboardEvent<HTMLTableRowElement>) {
  if (e.key !== 'ArrowDown' && e.key !== 'ArrowUp') return
  const riga = e.currentTarget
  const altra = (e.key === 'ArrowDown' ? riga.nextElementSibling : riga.previousElementSibling) as HTMLElement | null
  if (altra) {
    e.preventDefault()
    altra.focus()
  }
}
