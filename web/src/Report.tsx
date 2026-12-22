import { useEffect, useState, type KeyboardEvent } from 'react'
import { api, nomeProva, type Prova, type SessioneConCodice } from './api'
import { useAvvio } from './Avvio'
import { datiCompilati, nonSvolti } from './logica/esercizio'
import { durata, minuti, numero, ora, punti, votoEsame } from './logica/formato'
import { codiceLocale, dimenticaCodice } from './memoria'
import { ErroreGenerale, Falliti, Grezzo } from './Test'
import { Attesa, Quadrati, Regolo, vai } from './ui'

export default function Report({ sid }: { sid: string }) {
  const [dati, setDati] = useState<{ sessione: SessioneConCodice; prova: Prova } | null>(null)
  const [errore, setErrore] = useState('')
  const [scelto, setScelto] = useState<string | null>(null)
  const [giro, setGiro] = useState(0)
  const avvio = useAvvio()

  useEffect(() => {
    let vivo = true
    ;(async () => {
      try {
        // se il voto non c'è ancora, questa richiesta lo calcola
        const sessione = await api<SessioneConCodice>(`/sessioni/${sid}`)
        if (sessione.stato === 'in_corso') return vai(`/esame/${sid}`)
        const prova = await api<Prova>(`/prove/${sessione.prova_id}`)
        if (!vivo) return
        document.title = `Report, ${nomeProva(prova.id)}`
        if (codiceLocale(sid)?.codice === sessione.codice) dimenticaCodice(sid)
        setDati({ sessione, prova })
        setErrore('')
      } catch (e) {
        if (vivo) setErrore((e as Error).message)
      }
    })()
    return () => { vivo = false }
  }, [sid, giro])

  if (errore || !dati?.sessione.esito)
    return (
      <main className="prove">
        {errore ? <p className="errore" role="alert">{errore}</p>
          : dati ? <p>{dati.sessione.stato === 'abbandonata' ? 'Questa prova è stata abbandonata: non ha un voto.' : 'Il voto non è disponibile.'}</p>
            : <Attesa testo="Sto preparando il report: calcolare il voto può richiedere un minuto." />}
        {errore && <><button onClick={() => { setErrore(''); setGiro(giro + 1) }}>Riprova</button>{' '}</>}
        <button onClick={() => vai('/')}>Torna alle prove</button>
      </main>
    )

  const { sessione: s, prova } = dati
  const esito = dati.sessione.esito
  const ids = prova.esercizi.map((e) => e.id)
  const saltati = nonSvolti(s.codice, esito.test, ids)
  const mancanoDati = !datiCompilati(s.codice)
  const righe = prova.esercizi.map((e) => {
    const presi = esito.esercizi.find((x) => x.id === e.id)?.punti ?? 0
    const test = esito.test.filter((t) => t.esercizio === e.id)
    return { ...e, presi, test, persi: e.massimo - presi, eseguito: test.some((t) => t.stato !== 'non_eseguito') && !saltati.has(e.id) }
  })
  const perdite = righe.filter((r) => r.persi > 1e-6).sort((a, b) => b.persi - a.persi)
  const attivo = righe.find((r) => r.id === scelto) ?? perdite[0] ?? righe[0]
  const voto = mancanoDati ? 0 : esito.totale
  const vero = votoEsame(esito, mancanoDati)
  const scarto = vero - prova.soglia
  const lungo = Math.max(1, ...righe.map((r) => s.tempi[r.id] ?? 0))
  const locale = codiceLocale(sid)
  const nonIncluso = locale?.sporco && locale.codice !== s.codice ? locale : null

  const tasto = (e: KeyboardEvent, i: number) => {
    const j = e.key === 'ArrowDown' ? i + 1 : e.key === 'ArrowUp' ? i - 1 : e.key === 'Enter' ? i : -1
    if (!righe[j]) return
    e.preventDefault()
    setScelto(righe[j].id)
    ;(e.currentTarget.parentElement!.children[j] as HTMLElement).focus()
  }

  const falliti = attivo.test.filter((t) => t.stato !== 'ok').length
  const titolo = saltati.has(attivo.id) ? `${attivo.id} non è stato svolto`
    : !attivo.eseguito ? `${attivo.id}: test non eseguiti`
      : falliti ? `${attivo.id}: ${falliti} test ${falliti === 1 ? 'fallito' : 'falliti'} su ${attivo.test.length}`
        : `${attivo.id}: tutti i test passati`

  return (
    <div className="schermata">
      <header className="testa">
        <Regolo esercizi={righe.map((r) => ({ id: r.id, massimo: r.massimo, presi: r.eseguito ? r.presi : null }))}
          soglia={prova.soglia} aperto={attivo.id} scegli={setScelto} />
        <div className="ora"><b>{durata(s.trascorso_s)}</b><span>usate su {numero(s.durata_s / 3600)} ore</span></div>
      </header>
      {avvio.nodo}
      {nonIncluso && (
        <div className="avviso errore" role="alert">
          <p>In questo browser c’è un testo modificato alle {ora(nonIncluso.quando)} che non è mai arrivato al server: non è nel voto.</p>
          <button onClick={() => void navigator.clipboard.writeText(nonIncluso.codice)}>Copia il testo</button>
          <details><summary>Leggilo</summary><pre className="lungo">{nonIncluso.codice}</pre></details>
        </div>
      )}
      <main className="rapporto">
        <div className="sinistra">
          <div className="voto">
            <b>{numero(voto)}</b>
            <p>
              {mancanoDati ? 'Senza nome, cognome e matricola il voto è zero'
                : scarto >= -1e-6 ? (scarto > 1e-6 ? `Superato con ${punti(scarto)} sopra la soglia` : 'Superato, esattamente alla soglia')
                  : `Non superato: ${scarto === -1 ? 'manca 1 punto' : `mancano ${numero(-scarto)} punti`} alla soglia${vero !== voto ? ' all’esame' : ''}`}
              <span>
                {mancanoDati ? `I test valevano ${punti(esito.totale)}.`
                  : perdite.length ? `Hai perso ${perdite.slice(0, 3).map((r, i) => `${i ? '' : `${r.persi === 1 ? '1 punto' : `${numero(r.persi)} punti`} su `}${i ? `${numero(r.persi)} su ` : ''}${r.id}`).join(', ')}${perdite.length > 3 ? ' e altri' : ''}`
                    : 'Nessun punto perso'}
              </span>
            </p>
          </div>
          {s.scaduta && <p className="nota">Tempo scaduto alle {ora(s.consegnata!)}: consegnata l’ultima versione salvata.</p>}
          {esito.ricostruito && <p className="nota">Voto ricostruito: un test non terminava, gli altri sono stati eseguiti uno alla volta.</p>}
          {s.interruzioni.map((x) => (
            <p className="nota" key={x.da}>Interruzione dalle {ora(x.da)} alle {ora(x.a)}: il tempo è rimasto fermo.</p>
          ))}
          <ErroreGenerale esito={esito} />
          <table role="grid" aria-label="Esercizi">
            <thead><tr><th>Esercizio</th><th className="d">Punti</th><th>Test</th><th>Tempo</th></tr></thead>
            <tbody>
              {righe.map((r, i) => (
                <tr key={r.id} tabIndex={r.id === attivo.id ? 0 : -1} aria-selected={r.id === attivo.id}
                  onClick={() => setScelto(r.id)} onKeyDown={(e) => tasto(e, i)}>
                  <td><b>{r.id}</b>{r.ricorsivo && ' ricorsivo'}{saltati.has(r.id) && <span className="tenue"> non svolto</span>}</td>
                  <td className="d">{numero(r.presi)} / {numero(r.massimo)}</td>
                  <td><Quadrati test={r.test} nonSvolto={saltati.has(r.id)} /></td>
                  <td><i className="barra" style={{ width: (120 * (s.tempi[r.id] ?? 0)) / lungo }} />{minuti(s.tempi[r.id] ?? 0)}</td>
                </tr>
              ))}
            </tbody>
          </table>
          <div className="azioni">
            <button className="primario" disabled={avvio.attende} onClick={() => void avvio.avvia(prova.id)}>Rifai la prova</button>
            <button onClick={() => vai('/')}>Torna alle prove</button>
          </div>
        </div>
        <section className="dettaglio" aria-label={`Dettaglio di ${attivo.id}`}>
          <h2>{titolo}</h2>
          {saltati.has(attivo.id) ? <p className="tenue">La funzione contiene ancora solo pass.</p> : <Falliti key={attivo.id} test={attivo.test} />}
          <Grezzo esito={esito} />
        </section>
      </main>
    </div>
  )
}
