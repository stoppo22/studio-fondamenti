import { useEffect, useState, type KeyboardEvent } from 'react'
import { api, nomeProva, type Prova, type Sessione } from './api'
import { DA_TENERE, useAvvio } from './Avvio'
import { data, durata, numero, senzaDati, votoEsame } from './logica/formato'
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

export default function Prove() {
  const [dati, setDati] = useState<{ prove: Prova[]; sessioni: Sessione[] } | null>(null)
  const [errore, setErrore] = useState('')
  const [soloAttuali, setSoloAttuali] = useState(localStorage.getItem('filtro') !== 'tutte')
  const [abbandono, setAbbandono] = useState(false)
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
  const perId = new Map(prove.map((p) => [p.id, p]))
  const fatte = (id: string) => sessioni.filter((s) => s.prova_id === id && s.stato === 'consegnata' && !s.esercizio)
  const viste = new Set(sessioni.map((s) => s.prova_id))

  const elenco = prove
    .filter((p) => p.stato === 'verificata' && (!soloAttuali || p.formato_attuale))
    .sort((a, b) => Number(DA_TENERE.includes(a.id)) - Number(DA_TENERE.includes(b.id))
      || b.anno.localeCompare(a.anno) || b.nome.localeCompare(a.nome))
  const escluse = prove.filter((p) => p.stato !== 'verificata')

  function migliore(p: Prova) {
    const voti = fatte(p.id).flatMap((s) => (s.esito ? [votoEsame(s.esito, senzaDati(s.esito, p.soglia))] : []))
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

  async function abbandona() {
    setAbbandono(false)
    try {
      await api(`/sessioni/${inCorso!.id}/abbandona`, { metodo: 'POST' })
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
          <button onClick={() => setAbbandono(true)}>Abbandona</button>
        </section>
      )}
      {esercizi.map((s) => (
        <section key={s.id} className="in-corso" aria-label={`Esercizio in corso: ${s.esercizio}`}>
          <p><b>Esercizio in corso: {s.esercizio}</b> di {nomeProva(s.prova_id)}, {durata(s.trascorso_s)} trascorse</p>
          <button onClick={() => vai(`/esame/${s.id}`)}>Riprendi</button>
        </section>
      ))}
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
                  {s.esito && `, ${numero(s.esercizio ? s.esito.totale : votoEsame(s.esito, senzaDati(s.esito, perId.get(s.prova_id)?.soglia ?? 18)))} punti`}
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
            <tr key={p.id} tabIndex={0} onKeyDown={(e) => {
              frecce(e)
              if (e.key === 'Enter' && e.target === e.currentTarget && !e.repeat) {
                e.preventDefault()
                if (inCorso?.prova_id === p.id) vai(`/esame/${inCorso.id}`)
                else avvio.chiedi(p)
              }
            }}>
              <td><b>{nomeProva(p.id)}</b></td>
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
          ))}
        </tbody>
      </table>
      {escluse.length > 0 && (
        <details>
          <summary>Prove escluse ({escluse.length})</summary>
          <ul>{escluse.map((p) => <li key={p.id}><b>{nomeProva(p.id)}</b> {p.motivo}</li>)}</ul>
        </details>
      )}
      {abbandono && (
        <Finestra titolo="Abbandonare la prova?" chiudi={() => setAbbandono(false)}>
          <p>Non avrà un voto e non potrai riprenderla.</p>
          <div className="azioni">
            <button className="primario" onClick={() => void abbandona()}>Abbandona</button>
            <button data-fuoco onClick={() => setAbbandono(false)}>Annulla</button>
          </div>
        </Finestra>
      )}
    </main>
  )
}
