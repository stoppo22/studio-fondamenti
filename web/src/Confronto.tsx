import { useEffect, useRef, useState, type KeyboardEvent, type MouseEvent } from 'react'
import type { Chiamata, Confronto as Dati, ParteImmagine, ParteRighe, Valore } from './api'
import Albero from './Albero'
import { chiamataScritta, colore, differenze, numerate, pezzi, testate, type Pixel } from './logica/confronto'
import { useRichiesta } from './richiesta'
import { alCambio, token } from './tema'
import { Lungo } from './ui'
import { tasti as scorciatoia } from './logica/tasti'

/** Perché un test è fallito. `tasti`: N e ⇧N vanno alla differenza successiva e precedente. */
export default function Confronto({ sid, test, tasti, versione, vaiAllaRiga }: {
  sid: string; test: string; tasti?: boolean; versione?: number; vaiAllaRiga?(riga: number): void
}) {
  const { dati, errore, secondi, riprova } = useRichiesta<Dati>(`/sessioni/${sid}/confronti/${test}${versione === undefined ? '' : `?versione=${versione}`}`)
  const nodo = useRef<HTMLDivElement>(null)
  const dove = useRef(-1)
  const vai = (verso: 1 | -1) => {
    const tutte = [...nodo.current!.querySelectorAll<HTMLElement>('[data-diff]')]
    if (!tutte.length) return
    dove.current = (dove.current + verso + tutte.length) % tutte.length
    if (dove.current < 0) dove.current = tutte.length - 1
    tutte.forEach((t, i) => t.classList.toggle('qui', i === dove.current))
    tutte[dove.current].scrollIntoView({ block: 'center', inline: 'nearest' })
  }
  useEffect(() => { dove.current = -1 }, [test])
  useEffect(() => {
    if (!tasti) return
    const f = (e: globalThis.KeyboardEvent) => {
      if (e.key.toLowerCase() !== 'n' || e.metaKey || e.ctrlKey || e.altKey || document.querySelector('dialog[open]')) return
      e.preventDefault()
      vai(e.shiftKey ? -1 : 1)
    }
    addEventListener('keydown', f)
    return () => removeEventListener('keydown', f)
  }, [tasti])

  if (errore)
    return (
      <div className="confronto">
        <p className="errore" role="alert">{errore.message}</p>
        {errore.codice !== 'prova_in_corso' && <button className="piccolo" onClick={riprova}>Riprova</button>}
      </div>
    )
  if (!dati)
    return (
      <div className="confronto">
        <p className="frase tenue" role="status">Rieseguo {test}, {secondi} s</p>
        <div className="colonne vuote" aria-hidden="true"><span>Tuo</span><span>Atteso</span></div>
      </div>
    )

  // la chiamata che conta è la prima in cui il risultato non torna
  const prima = dati.chiamate.find((c) => JSON.stringify([c.risultato, c.modificati.map((m) => m.mio)])
    !== JSON.stringify([c.atteso, c.modificati.map((m) => m.atteso)])) ?? dati.chiamate[0]
  const altre = dati.chiamate.filter((c) => c !== prima)
  return (
    <div className="confronto" ref={nodo}>
      <h2 className="frase">{dati.frase}</h2>
      {prima && <Lungo testo={chiamataScritta(prima)} classe="chiamata" />}
      {dati.errore && dati.stato === 'fallito' && dati.errore.riga === null ? (
        <details><summary>Messaggio di grade.py</summary><Lungo testo={`${dati.errore.tipo}: ${dati.errore.messaggio}`} /></details>
      ) : dati.errore && (
        <div className="errore">
          {/* la frase di solito dice già tipo e riga */}
          {!dati.frase.includes(dati.errore.tipo) && <><b>{dati.errore.tipo}</b>{dati.errore.riga !== null && ` alla riga ${dati.errore.riga}`}</>}
          <Lungo testo={dati.errore.messaggio} />
        </div>
      )}
      {vaiAllaRiga && dati.errore?.riga != null && <button className="link" onClick={() => vaiAllaRiga(dati.errore!.riga!)}>Vai a quella riga</button>}
      {dati.parti.some((p) => !p.uguale) && tasti && (
        <p className="tenue salti">
          <button className="piccolo" onClick={() => vai(1)}>Differenza successiva <kbd>N</kbd></button>{' '}
          <button className="piccolo" onClick={() => vai(-1)}>Precedente <kbd>{scorciatoia('⇧N')}</kbd></button>
        </p>
      )}
      {dati.parti.map((p, i) => (
        <section key={i} className="parte" aria-label={p.titolo}>
          <h3>{p.titolo}{p.uguale && <span className="tenue">, uguale</span>}</h3>
          {p.tipo === 'righe' ? <Righe parte={p} />
            : p.tipo === 'immagine' ? <Immagini parte={p} />
              : (
                <div className="colonne">
                  <div><p className="testata">Tuo</p>
                    {p.mio ? <Albero albero={p.mio} nome={`${p.titolo}, tuo`} diversi={p.diversi_mio} segno="mio" /> : <p className="tenue">Nessun albero</p>}</div>
                  <div><p className="testata">Atteso</p><Albero albero={p.atteso} nome={`${p.titolo}, atteso`} diversi={p.diversi_atteso} segno="atteso" /></div>
                </div>
              )}
        </section>
      ))}
      {!dati.parti.length && prima?.atteso && <Atteso c={prima} />}
      {altre.length > 0 && (
        <details>
          <summary>Altre chiamate del test ({altre.length})</summary>
          {altre.slice(0, 50).map((c, i) => <div key={i}><Lungo testo={chiamataScritta(c)} classe="chiamata" />{c.atteso && <Atteso c={c} />}</div>)}
        </details>
      )}
      {dati.stampato && <details><summary>Testo stampato dal tuo codice</summary><Lungo testo={dati.stampato} /></details>}
    </div>
  )
}

/** Senza parti controllate (errore, blocco) restano il tuo risultato, se c'è, e quello atteso. */
function Atteso({ c }: { c: Chiamata }) {
  const valore = (v: Valore | null) => (v ? <Lungo testo={v.testo} /> : <p className="tenue">Nessun risultato</p>)
  return (
    <div className="colonne">
      <div><p className="testata">Tuo</p>{valore(c.risultato)}</div>
      <div><p className="testata">Atteso</p>{c.atteso?.albero ? <Albero albero={c.atteso.albero} nome="Atteso" /> : valore(c.atteso)}</div>
    </div>
  )
}

const Segnata = ({ testo, segni }: { testo: string; segni: [number, number][] }) =>
  <>{pezzi(testo, segni).map((p, i) => (p.segnato ? <mark key={i}>{p.testo}</mark> : p.testo))}</>

function Righe({ parte }: { parte: ParteRighe }) {
  const [mio, atteso] = testate(parte.mio_tipo, parte.atteso_tipo)
  const manca = parte.di === 'file' && parte.mio_tipo === null
  return (
    <div className="righe" role="table" aria-label={parte.titolo}>
      <div className="riga testata" role="row"><span /><span role="columnheader">{mio}</span><span /><span role="columnheader">{atteso}</span></div>
      {!manca && parte.righe.length > 0 && parte.righe.every((r) => r.mio === null) && <p className="errore">Il tuo codice non ha dato un risultato.</p>}
      {manca && <p className="errore">Il tuo codice non ha creato {parte.titolo.replace(/^File /, '')}.</p>}
      {numerate(parte.righe).map((r, i) => (
        <div key={i} className={`riga ${r.stato}`} role="row" data-diff={r.inizio || undefined}>
          <span className="num">{r.n_mio}</span>
          <code role="cell">{r.mio !== null && <Segnata testo={r.mio} segni={r.segni_mio} />}
            {r.stato === 'manca' && !manca && <span className="nascosto">riga mancante</span>}</code>
          <span className="num">{r.n_atteso}</span>
          <code role="cell">{r.atteso !== null && <Segnata testo={r.atteso} segni={r.segni_atteso} />}
            {r.stato === 'in_piu' && <span className="nascosto">riga in più</span>}</code>
        </div>
      ))}
      {parte.tagliate > 0 && <p className="tenue">Altre {parte.tagliate} righe non mostrate.</p>}
    </div>
  )
}

const carica = (url: string) => new Promise<Pixel>((si, no) => {
  const img = new Image()
  img.onload = () => {
    const c = document.createElement('canvas')
    c.width = img.naturalWidth
    c.height = img.naturalHeight
    const g = c.getContext('2d')!
    g.drawImage(img, 0, 0)
    si(g.getImageData(0, 0, c.width, c.height))
  }
  img.onerror = () => no(new Error())
  img.src = url
})

function Immagini({ parte }: { parte: ParteImmagine }) {
  const [img, setImg] = useState<{ mio: Pixel | null; atteso: Pixel; diff: Pixel | null } | null>(null)
  const [errore, setErrore] = useState(false)
  const [tema, setTema] = useState(0)
  const [punto, setPunto] = useState<[number, number] | null>(null)
  const [largo, setLargo] = useState(900)
  const nodo = useRef<HTMLDivElement>(null)

  useEffect(() => {
    let vivo = true
    ;(async () => {
      try {
        const [mio, atteso] = await Promise.all([parte.mio ? carica(parte.mio.url) : null, carica(parte.atteso.url)])
        const ko = token('ko').match(/\w\w/g)!.map((x) => parseInt(x, 16)) as [number, number, number]
        if (vivo) setImg({ mio, atteso, diff: mio && differenze(mio, atteso, ko) })
      } catch {
        if (vivo) setErrore(true)
      }
    })()
    return () => { vivo = false }
  }, [parte, tema])
  useEffect(() => alCambio(() => setTema((t) => t + 1)), [])
  useEffect(() => {
    const o = new ResizeObserver(([e]) => setLargo(e.contentRect.width))
    o.observe(nodo.current!)
    return () => o.disconnect()
  }, [])

  // la stessa scala intera per tutte e tre, almeno 1
  const w = Math.max(parte.atteso.larghezza, parte.mio?.larghezza ?? 0)
  const h = Math.max(parte.atteso.altezza, parte.mio?.altezza ?? 0)
  const scala = Math.max(1, Math.floor(Math.min((largo - 24) / 3 / w, 320 / h)))
  const su = (e: MouseEvent<HTMLCanvasElement>) => {
    const r = e.currentTarget.getBoundingClientRect()
    setPunto([Math.floor((e.clientX - r.left) / scala), Math.floor((e.clientY - r.top) / scala)])
  }
  const tasto = (e: KeyboardEvent) => {
    const d = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] }[e.key]
    if (!d) return
    e.preventDefault()
    const passo = e.shiftKey ? 10 : 1
    const [x, y] = punto ?? parte.primo ?? [0, 0]
    setPunto([Math.min(w - 1, Math.max(0, x + d[0] * passo)), Math.min(h - 1, Math.max(0, y + d[1] * passo))])
  }
  const letto = () => {
    if (!punto || !img) return null
    const [x, y] = punto
    const a = colore(img.atteso, x, y)
    const m = img.mio && colore(img.mio, x, y)
    const fuori = 'fuori dall’immagine'
    return `x ${x}, y ${y}: ${m === a ? `${m ?? fuori}, uguale` : `${m ?? fuori} invece di ${a ?? fuori}`}`
  }
  const tre: [string, Pixel | null | undefined][] = [['Tuo', img?.mio], ['Atteso', img?.atteso], ['Differenze', img?.diff]]
  return (
    <div ref={nodo}>
      {errore && <p className="errore">Non riesco a caricare le immagini.</p>}
      <div className="immagini" tabIndex={0} role="group" onKeyDown={tasto}
        aria-label="Immagini. Le frecce spostano il punto letto, con Maiuscole di 10." onPointerLeave={() => setPunto(null)}>
        {tre.map(([nome, p]) => (
          <figure key={nome} data-diff={(nome === 'Differenze' && !parte.uguale && !!img?.diff) || undefined}>
            <figcaption className="testata">{nome}
              {p && <span className="tenue"> {p.width}x{p.height}</span>}</figcaption>
            {p ? (
              <div className="tela">
                <Tela pixel={p} scala={scala} nome={`${parte.titolo}, ${nome}`} muovi={su} />
                {punto && punto[0] < p.width && punto[1] < p.height && (
                  <i className="mirino" style={{ left: punto[0] * scala, top: punto[1] * scala, width: scala, height: scala }} />
                )}
              </div>
            ) : img && nome === 'Tuo' ? <p className="errore">Il tuo codice non ha creato {parte.titolo.replace(/^Immagine /, '')}, o non è un PNG valido.</p> : null}
          </figure>
        ))}
      </div>
      <p className="punto" role="status">{letto() ?? (parte.diversi ? `${parte.diversi} pixel diversi. Passa sopra un’immagine per leggere i colori.` : ' ')}</p>
    </div>
  )
}

function Tela({ pixel, scala, nome, muovi }: { pixel: Pixel; scala: number; nome: string; muovi(e: MouseEvent<HTMLCanvasElement>): void }) {
  const ref = useRef<HTMLCanvasElement>(null)
  useEffect(() => {
    const c = ref.current!
    c.getContext('2d')!.putImageData(new ImageData(new Uint8ClampedArray(pixel.data), pixel.width, pixel.height), 0, 0)
  }, [pixel])
  return <canvas ref={ref} width={pixel.width} height={pixel.height} role="img" aria-label={nome}
    style={{ width: pixel.width * scala, height: pixel.height * scala }} onPointerMove={muovi} />
}
