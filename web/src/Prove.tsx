import { Fragment, useEffect, useState, type KeyboardEvent } from 'react'
import { api, nomeProva, type Prova, type Sessione } from './api'
import { DA_TENERE, useAvvio } from './Avvio'
import { data, durata, numero, punti, senzaDati, votoEsame } from './logica/formato'
import { inBreve } from './logica/testo'
import { useRichiesta } from './richiesta'
import { Attesa, Finestra, Tema, vai } from './ui'

function frecce(e: KeyboardEvent<HTMLTableRowElement>) {
  if (e.key !== 'ArrowDown' && e.key !== 'ArrowUp') return
  const riga = e.currentTarget
  const altra = (e.key === 'ArrowDown' ? riga.nextElementSibling : riga.previousElementSibling) as HTMLElement | null
  if (altra) {
    e.preventDefault()
    altra.focus()
  }
}

/** Gli esercizi verificati di una prova, da fare da soli. Gli errori del server si leggono qui. */
function Esercizi({ prova }: { prova: Prova }) {
  const avvio = useAvvio()
  // l'elenco delle prove non ha i testi: servono per il titolo
  const { dati, errore, riprova } = useRichiesta<Prova>(`/prove/${prova.id}`)
  if (errore) return <p className="errore" role="alert">{errore.message} <button className="link" onClick={riprova}>Riprova</button></p>
  if (!dati) return <Attesa />
  const suoi = dati.esercizi.filter((e) => e.verificato)
  return (
    <>
      {avvio.nodo}
      {!suoi.length && <p className="tenue">Nessun esercizio verificato.</p>}
      <ul className="suoi-esercizi" aria-label={`Esercizi di ${nomeProva(prova.id)}`}>
        {suoi.map((e) => (
          <li key={e.id}>
            <b>{e.id}</b>
            <span title={inBreve(e.testo, e.id)}>{inBreve(e.testo, e.id)}</span>
            {punti(e.massimo)}{e.ricorsivo && ', ricorsivo'}
            <button disabled={avvio.attende} aria-label={`Fai solo ${e.id} di ${nomeProva(prova.id)}`}
              onClick={() => void avvio.esercizio(prova.id, e.id)}>Fai solo questo</button>
          </li>
        ))}
      </ul>
    </>
  )
}

export default function Prove() {
  const [dati, setDati] = useState<{ prove: Prova[]; sessioni: Sessione[] } | null>(null)
  const [errore, setErrore] = useState('')
  const [soloAttuali, setSoloAttuali] = useState(localStorage.getItem('filtro') !== 'tutte')
  /** la sessione che si sta per abbandonare */
  const [abbandono, setAbbandono] = useState<Sessione | null>(null)
  const [aperta, setAperta] = useState<string | null>(null)
  const [giro, setGiro] = useState(0)
  const avvio = useAvvio()

  useEffect(() => {
    document.title = 'Prove'
    Promise.all([api<Prova[]>('/prove'), api<Sessione[]>('/sessioni')])
      .then(([prove, sessioni]) => { setDati({ prove, sessioni }); setErrore('') })
      .catch((e: Error) => setErrore(e.message))
  }, [giro])

  if (errore)
    return (
      <main className="prove">
        <p className="errore" role="alert">{errore} Controlla che il simulatore sia acceso.</p>
        <button onClick={() => { setErrore(''); setGiro(giro + 1) }}>Riprova</button>
      </main>
    )

  const prove = dati?.prove ?? []
  const sessioni = dati?.sessioni ?? []
  const inCorso = sessioni.find((s) => s.stato === 'in_corso' && !s.esercizio)
  const esercizi = sessioni.filter((s) => s.stato === 'in_corso' && s.esercizio)
  const fatte = (id: string) => sessioni.filter((s) => s.prova_id === id && s.stato === 'consegnata' && !s.esercizio)
  const viste = new Set(sessioni.map((s) => s.prova_id))

  const elenco = prove
    .filter((p) => p.stato === 'verificata' && (!soloAttuali || p.formato_attuale))
    .sort((a, b) => Number(DA_TENERE.includes(a.id)) - Number(DA_TENERE.includes(b.id))
      || b.anno.localeCompare(a.anno) || b.nome.localeCompare(a.nome))
  const escluse = prove.filter((p) => p.stato !== 'verificata')

  function migliore(p: Prova) {
    const voti = fatte(p.id).flatMap((s) => (s.esito ? [votoEsame(s.esito, senzaDati(s.esito))] : []))
    return voti.length ? numero(Math.max(...voti)) : ''
  }

  function stato(p: Prova) {
    const mie = fatte(p.id)
    const parti = []
    if (inCorso?.prova_id === p.id) parti.push('in corso')
    else if (mie.length) parti.push(`fatta il ${data(mie[0].consegnata!)}`)
    else if (sessioni.some((s) => s.prova_id === p.id && !s.esercizio)) parti.push('abbandonata')
    else parti.push(DA_TENERE.includes(p.id) ? 'da tenere per le ultime simulazioni' : 'da fare')
    const gemella = p.simili.find((s) => fatte(s.prova_id).length) ?? p.simili.find((s) => viste.has(s.prova_id))
    if (gemella) parti.push(`ricalca ${nomeProva(gemella.prova_id)}, già ${fatte(gemella.prova_id).length ? 'fatta' : 'vista'}`)
    return parti.join(', ')
  }

  function inSospeso(s: Sessione) {
    return (
      <section key={s.id} className="in-corso riga-esercizio" aria-label={`Esercizio in corso: ${s.esercizio}`}>
        <p><b>{s.esercizio}</b> di {nomeProva(s.prova_id)}, {durata(s.trascorso_s)} trascorse</p>
        <button aria-label={`Riprendi ${s.esercizio}`} onClick={() => vai(`/esame/${s.id}`)}>Riprendi</button>
        <button aria-label={`Abbandona ${s.esercizio}`} onClick={() => setAbbandono(s)}>Abbandona</button>
      </section>
    )
  }

  async function abbandona() {
    const { id } = abbandono!
    setAbbandono(null)
    try {
      await api(`/sessioni/${id}/abbandona`, { metodo: 'POST' })
    } catch (e) {
      return setErrore((e as Error).message)
    }
    setGiro(giro + 1)
  }

  return (
    <main className="prove">
      <header>
        <h1>Prove</h1>
        <fieldset>
          <legend className="nascosto">Filtro</legend>
          {[[true, 'Formato attuale'], [false, 'Tutte']].map(([v, nome]) => (
            <label key={String(nome)}>
              <input type="radio" name="filtro" checked={soloAttuali === v}
                onChange={() => { setSoloAttuali(v as boolean); localStorage.setItem('filtro', v ? 'attuali' : 'tutte') }} />
              {nome}
            </label>
          ))}
        </fieldset>
        <Tema />
      </header>
      {avvio.nodo}
      {inCorso && (
        <section className="in-corso" aria-label="Prova in corso">
          <p><b>In corso: {nomeProva(inCorso.prova_id)}</b> restano {durata(inCorso.durata_s! - inCorso.trascorso_s)}</p>
          <button className="primario" onClick={() => vai(`/esame/${inCorso.id}`)}>Riprendi</button>
          <button onClick={() => setAbbandono(inCorso)}>Abbandona</button>
        </section>
      )}
      {esercizi.slice(0, 3).map(inSospeso)}
      {esercizi.length > 3 && (
        <details className="altri">
          <summary>{esercizi.length === 4 ? 'Un altro esercizio' : `Altri ${esercizi.length - 3} esercizi`} in corso</summary>
          {esercizi.slice(3).map(inSospeso)}
        </details>
      )}
      {dati && !sessioni.length && <p className="tenue">Non hai ancora fatto prove. Comincia da una qualsiasi, tranne le tre da tenere per le ultime simulazioni.</p>}
      {sessioni.some((s) => s.stato === 'consegnata') && (
        <details className="consegne">
          <summary>Consegnate</summary>
          <ul>
            {sessioni.filter((s) => s.stato === 'consegnata').map((s) => (
              <li key={s.id}>
                <button className="link" onClick={() => vai(`/report/${s.id}`)}>
                  {nomeProva(s.prova_id)}, {data(s.consegnata!)}
                  {s.esercizio && `, ${s.esercizio}`}
                  {s.esito && `, ${numero(s.esercizio ? s.esito.totale : votoEsame(s.esito, senzaDati(s.esito)))} punti`}
                </button>
              </li>
            ))}
          </ul>
        </details>
      )}
      <table>
        <thead>
          <tr><th>Prova</th><th>Tipo</th><th className="d">Punti</th><th className="d">Esercizi</th><th className="d">Miglior voto</th><th>Stato</th><th><span className="nascosto">Azione</span></th></tr>
        </thead>
        <tbody>
          {!dati && Array.from({ length: 12 }, (_, i) => <tr key={i}><td colSpan={7}>{i === 0 && <Attesa />}</td></tr>)}
          {elenco.map((p) => (
            <Fragment key={p.id}>
            <tr tabIndex={0} onKeyDown={(e) => {
              frecce(e)
              if (e.key === 'Enter' && e.target === e.currentTarget && !e.repeat) {
                e.preventDefault()
                if (inCorso?.prova_id === p.id) vai(`/esame/${inCorso.id}`)
                else avvio.chiedi(p)
              }
            }}>
              <td><button className="apri-prova" aria-expanded={aperta === p.id} aria-label={`Esercizi di ${nomeProva(p.id)}`}
                onClick={() => setAperta(aperta === p.id ? null : p.id)}>{aperta === p.id ? '▾' : '▸'} {nomeProva(p.id)}</button></td>
              <td>{p.tipo}</td>
              <td className="d">{numero(p.massimo)}</td>
              <td className="d">{p.esercizi.length}</td>
              <td className="d">{migliore(p)}</td>
              <td>{stato(p)}</td>
              <td className="d">
                <button disabled={avvio.attende} aria-label={`Comincia ${nomeProva(p.id)}`}
                  onClick={() => (inCorso?.prova_id === p.id ? vai(`/esame/${inCorso.id}`) : avvio.chiedi(p))}>
                  {inCorso?.prova_id === p.id ? 'Riprendi' : 'Comincia'}
                </button>
              </td>
            </tr>
            {aperta === p.id && <tr><td colSpan={7}><Esercizi prova={p} /></td></tr>}
            </Fragment>
          ))}
        </tbody>
      </table>
      {escluse.length > 0 && (
        <details>
          <summary>Prove escluse ({escluse.length})</summary>
          <ul>{escluse.map((p) => (
            <li key={p.id}><b>{nomeProva(p.id)}</b> {p.motivo}
              {p.stato === 'parziale' && <details><summary>Esercizi utilizzabili di {nomeProva(p.id)}</summary><Esercizi prova={p} /></details>}
            </li>
          ))}</ul>
        </details>
      )}
      {abbandono && (
        <Finestra titolo={abbandono.esercizio ? `Abbandonare ${abbandono.esercizio}?` : 'Abbandonare la prova?'} chiudi={() => setAbbandono(null)}>
          <p>Non avrà un voto e non potrai riprenderla.</p>
          <div className="azioni">
            <button className="primario" onClick={() => void abbandona()}>Abbandona</button>
            <button data-fuoco onClick={() => setAbbandono(null)}>Annulla</button>
          </div>
        </Finestra>
      )}
    </main>
  )
}
