import { useEffect, useState, type KeyboardEvent } from 'react'
import { api, nomeProva, type Errore, type Oggi, type Prova, type Sessione, type SessioneConCodice } from './api'
import { useAvvio } from './Avvio'
import PerchePerso from './PerchePerso'
import { useRichiesta } from './richiesta'
import Codice from './Codice'
import { messiDaParte, sfoltisci } from './logica/copie'
import { datiCompilati, nonSvolti, prossimoNonRisolto, righeEsercizio } from './logica/esercizio'
import { durata, minuti, numero, ora, punti, puntiEsame, scontato, vincoliMancati, votoEsame } from './logica/formato'
import Messi from './Messi'
import { altroReport, prossimoDaConfermare, torna } from './logica/oggi'
import { ErroreGenerale, Falliti, fraseSevera, Grezzo } from './Test'
import Testo from './Testo'
import { Attesa, Quadrati, Regolo, vai } from './ui'

export default function Report({ sid }: { sid: string }) {
  const [dati, setDati] = useState<{ sessione: SessioneConCodice; prova: Prova } | null>(null)
  const [errore, setErrore] = useState('')
  // da Oggi si arriva con l'esercizio già scelto
  const [scelto, setScelto] = useState<string | null>(() => new URLSearchParams(location.search).get('es'))
  const [giro, setGiro] = useState(0)
  const [messi, setMessi] = useState(false)
  const [riga, setRiga] = useState<{ n: number }>()
  const avvio = useAvvio()
  // si chiede solo quando il report c'è: se il voto manca il server risponde 409
  const errori = useRichiesta<Record<string, Errore>>(dati?.sessione.esito ? `/sessioni/${sid}/errori` : null)
  const ripassi = useRichiesta<Record<string, { torna: string | null }>>(dati?.sessione.esito ? `/sessioni/${sid}/ripasso` : null)
  const [tutte, setTutte] = useState<Sessione[]>([])
  const [confermati, setConfermati] = useState<Record<string, Errore>>({})
  // l'esercizio la cui causa proposta deve prendere il fuoco, per andare avanti solo con la tastiera
  const [daFuoco, setDaFuoco] = useState(scelto)
  const [fine, setFine] = useState<{ es: string; prossimo: string | null }>()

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
        sfoltisci(localStorage, sid, sessione.codice)
        setDati({ sessione, prova })
        setErrore('')
        // serve solo per proporre il prossimo esercizio: se manca, il report resta intero
        if (sessione.esercizio) void api<Sessione[]>('/sessioni').then((t) => vivo && setTutte(t), () => {})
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
        <button onClick={() => vai('/prove')}>Torna alle prove</button>
      </main>
    )

  const { sessione: s, prova } = dati
  const grezzo = dati.sessione.esito
  // senza dati anagrafici il totale è zero, ma il lavoro si legge come se ci fossero
  const esito = grezzo.totale_con_dati === undefined ? grezzo : { ...grezzo, totale: grezzo.totale_con_dati }
  const ids = prova.esercizi.map((e) => e.id)
  const suoi = prova.esercizi.filter((e) => !s.esercizio || e.id === s.esercizio)
  const saltati = nonSvolti(s.codice, esito.test, ids)
  const mancanoDati = !s.esercizio && (esito.dati_mancanti ?? (esito.tipo === 'dati_mancanti' || !datiCompilati(s.codice)))
  const mancati = s.esercizio ? [] : vincoliMancati(esito.vincoli)
  const severi = puntiEsame(esito)
  const righe = suoi.map((e) => {
    const presi = severi.get(e.id) ?? 0
    const test = esito.test.filter((t) => t.esercizio === e.id)
    return { ...e, presi, test, persi: e.massimo - presi, eseguito: test.some((t) => t.stato !== 'non_eseguito') && !saltati.has(e.id) }
  })
  const perdite = righe.filter((r) => r.persi > 1e-6).sort((a, b) => b.persi - a.persi)
  const attivo = righe.find((r) => r.id === scelto) ?? perdite[0] ?? righe[0]
  const vero = votoEsame(esito, mancanoDati)
  const scarto = vero - prova.soglia
  const lungo = Math.max(1, ...righe.map((r) => s.tempi[r.id] ?? 0))
  const daParte = messiDaParte(localStorage, sid, s.codice)
  const nonInclusi = daParte.filter((m) => m.origine === 'copia')
  const analizza = (test: string) => vai(`/analisi/${sid}/${test}`)
  const primo = attivo.test.find((t) => t.stato === 'fallito' || t.stato === 'timeout') ?? attivo.test[0]
  const usabile = prova.esercizi.find((e) => e.id === attivo.id)!.verificato && (prova.stato === 'verificata' || prova.stato === 'parziale')
  const nonRicorsivo = scontato(esito) && esito.non_ricorsivi.includes(attivo.id)
  const intervallo = righeEsercizio(s.codice, ids, attivo.id)
  // una riga fuori dall'esercizio (una funzione di aiuto scritta altrove) chiede il file intero
  const fuori = !!riga && !!intervallo && (riga.n < intervallo.da || riga.n > intervallo.a)
  const mostrato = intervallo && !fuori ? intervallo : { da: 1, a: s.codice.split(/\r?\n/).length }
  const scegliEsercizio = (id: string) => { setScelto(id); setRiga(undefined) }

  const confermato = async (es: string, errore: Errore) => {
    const tutti = { ...errori.dati, ...confermati, [es]: errore }
    setConfermati((c) => ({ ...c, [es]: errore }))
    const prossimo = prossimoDaConfermare(righe.filter((r) => r.persi > 1e-6).map((r) => r.id), tutti, es)
    if (prossimo) {
      scegliEsercizio(prossimo)
      setDaFuoco(prossimo)
      return
    }
    try {
      setFine({ es, prossimo: altroReport((await api<Oggi>('/oggi')).da_classificare, sid) })
    } catch {
      // la conferma è salvata: manca solo l'invito al report seguente
    }
  }

  const tasto = (e: KeyboardEvent, i: number) => {
    const j = e.key === 'ArrowDown' ? i + 1 : e.key === 'ArrowUp' ? i - 1 : e.key === 'Enter' ? i : -1
    if (!righe[j]) return
    e.preventDefault()
    scegliEsercizio(righe[j].id)
    ;(e.currentTarget.parentElement!.children[j] as HTMLElement).focus()
  }

  const usabili = prova.stato === 'verificata' || prova.stato === 'parziale'
  const prossimo = s.esercizio && usabili && tutte.length
    ? prossimoNonRisolto(prova.esercizi, s.esercizio,
      tutte.filter((x) => x.prova_id === prova.id && x.stato === 'consegnata' && x.esito).map((x) => puntiEsame(x.esito!)))
    : null
  const aiuti = s.esercizio ? s.aiuti[s.esercizio] : undefined

  const falliti = attivo.test.filter((t) => t.stato !== 'ok').length
  const titolo = saltati.has(attivo.id) ? `${attivo.id} non è stato svolto`
    : nonRicorsivo ? `${attivo.id} non è ricorsivo: ${numero(attivo.presi)} su ${numero(attivo.massimo)} punti`
    : !attivo.eseguito ? `${attivo.id}: test non eseguiti`
      : falliti ? `${attivo.id}: ${falliti} test ${falliti === 1 ? 'fallito' : 'falliti'} su ${attivo.test.length}`
        : `${attivo.id}: tutti i test passati`

  return (
    <div className="schermata">
      <header className="testa">
        <Regolo esercizi={righe.map((r) => ({ id: r.id, massimo: r.massimo, presi: r.eseguito ? r.presi : null }))}
          soglia={s.esercizio ? Infinity : prova.soglia} aperto={attivo.id} scegli={scegliEsercizio} />
        <div className="ora"><b>{durata(s.trascorso_s)}</b><span>{s.durata_s === null ? 'tempo impiegato' : `usate su ${numero(s.durata_s / 3600)} ore`}</span></div>
      </header>
      {avvio.nodo}
      {nonInclusi.length > 0 && (
        <div className="avviso errore" role="alert">
          <p>In questo browser c’è un testo modificato alle {ora(nonInclusi[0].quando)} che non è mai arrivato al server: non è nel voto.{' '}
            <button className="link" onClick={() => setMessi(true)}>Guardalo</button></p>
        </div>
      )}
      {messi && <Messi testi={daParte} chiudi={() => setMessi(false)} />}
      <main className="rapporto">
        <div className="sinistra">
          <h1 className="titolo-prova">{nomeProva(prova.id)}{prova.tipo === 'generata' && <span className="tenue"> Generata</span>}</h1>
          {s.esercizio ? (
            <>
              <p className="esito-esercizio">{attivo.id}: {numero(attivo.presi)} su {punti(attivo.massimo)}</p>
              {!!aiuti?.livello && <p className="nota">Aiuti aperti: {aiuti.livello} su 3.</p>}
              {aiuti?.soluzione_vista && <p className="nota">Hai visto la soluzione.</p>}
              {s.da && <p className="nota"><button className="link" onClick={() => vai(`/report/${s.da}`)}>Report di partenza</button></p>}
              {prossimo && <p className="nota"><button disabled={avvio.attende} onClick={() => void avvio.esercizio(prova.id, { esercizio: prossimo, origine: s.da ?? undefined })}>
                Prossimo non risolto: {prossimo}</button></p>}
            </>
          ) : mancanoDati ? (
            <div className="senza-dati">
              <p><b>0: mancano nome, cognome o matricola</b></p>
              {esito.tipo === 'dati_mancanti' ? <p>I test non sono stati eseguiti.</p>
                : esito.totale_con_dati !== undefined && <p>Con i dati avresti preso {punti(votoEsame(esito, false))}.</p>}
            </div>
          ) : <div className="voto">
            <b>{numero(vero)}</b>
            <p>
              {mancati.length && scarto >= -1e-6 ? `${punti(vero)}, ma non superato: ${mancati.join(', ')}.`
                : scarto >= -1e-6 ? (scarto > 1e-6 ? `Superato con ${punti(scarto)} sopra la soglia` : 'Superato, esattamente alla soglia')
                  : `Non superato: ${scarto === -1 ? 'manca 1 punto' : `mancano ${numero(-scarto)} punti`} alla soglia`}
              <span>
                {perdite.length ? `Hai perso ${perdite.slice(0, 3).map((r, i) => `${i ? '' : `${r.persi === 1 ? '1 punto' : `${numero(r.persi)} punti`} su `}${i ? `${numero(r.persi)} su ` : ''}${r.id}`).join(', ')}${perdite.length > 3 ? ' e altri' : ''}`
                    : 'Nessun punto perso'}
              </span>
            </p>
          </div>}
          {mancati.length > 0 && esito.tipo !== 'dati_mancanti' && (mancanoDati || scarto < -1e-6) && <p className="vincoli">{mancanoDati ? 'Il' : 'E il'} vincolo non è rispettato: {mancati.join(', ')}.</p>}
          {scontato(esito) && <p className="errore nota">{fraseSevera(esito)}</p>}
          {s.scaduta && <p className="nota">Tempo scaduto alle {ora(s.consegnata!)}: consegnata l’ultima versione salvata.</p>}
          {esito.ricostruito && <p className="nota">Voto ricostruito: un test non terminava, gli altri sono stati eseguiti uno alla volta.</p>}
          {!s.esercizio && s.interruzioni.map((x) => (
            <p className="nota" key={x.da}>Interruzione dalle {ora(x.da)} alle {ora(x.a)}: il tempo è rimasto fermo.</p>
          ))}
          <ErroreGenerale esito={{ ...esito, non_ricorsivi: [] }} vaiAllaRiga={(n) => setRiga({ n })} />
          <table role="grid" aria-label="Esercizi">
            <thead><tr><th>Esercizio</th><th className="d">Punti</th><th>Test</th><th>Tempo</th></tr></thead>
            <tbody>
              {righe.map((r, i) => (
                <tr key={r.id} tabIndex={r.id === attivo.id ? 0 : -1} aria-selected={r.id === attivo.id}
                  onClick={() => scegliEsercizio(r.id)} onKeyDown={(e) => tasto(e, i)}>
                  <td><b>{r.id}</b>{r.ricorsivo && !(scontato(esito) && esito.non_ricorsivi.includes(r.id)) && ' ricorsivo'}{saltati.has(r.id) && <span className="tenue"> non svolto</span>}
                    {scontato(esito) && esito.non_ricorsivi.includes(r.id) && <span className="errore"> non ricorsivo</span>}</td>
                  <td className="d">{numero(r.presi)} / {numero(r.massimo)}</td>
                  <td><Quadrati test={r.test} nonSvolto={saltati.has(r.id)} /></td>
                  <td><i className="barra" style={{ width: (120 * (s.tempi[r.id] ?? 0)) / lungo }} />{minuti(s.tempi[r.id] ?? (s.esercizio ? s.trascorso_s : 0))}</td>
                </tr>
              ))}
            </tbody>
          </table>
          <div className="azioni">
            {!s.esercizio && <button className="primario" disabled={avvio.attende} onClick={() => avvio.chiedi(prova)}>Rifai la prova</button>}
            {s.esercizio && <button onClick={() => vai('/')}>Torna a Oggi</button>}
            <button onClick={() => vai('/prove')}>Torna alle prove</button>
            {daParte.length > 0 && <button onClick={() => setMessi(true)}>Testi messi da parte ({daParte.length})</button>}
          </div>
        </div>
        <section className="dettaglio" aria-label={`Dettaglio di ${attivo.id}`}>
          <h2>{titolo}</h2>
          <div className="rifai">
            {usabile && (
              <span role="group" aria-label={`Rifai ${attivo.id}`}>
                Rifai {attivo.id}{' '}
                <button disabled={avvio.attende} onClick={() => void avvio.esercizio(prova.id, { esercizio: attivo.id, origine: s.esercizio ? s.da ?? undefined : sid, ripasso_di: s.ripasso_di ?? undefined })}>Da capo</button>
                <button disabled={avvio.attende} onClick={() => void avvio.esercizio(prova.id, { esercizio: attivo.id, da: sid, ripasso_di: s.ripasso_di ?? undefined })}>Dal mio codice</button>
              </span>
            )}
            {primo && <button onClick={() => analizza(primo.nome)}>Apri l’analisi</button>}
          </div>
          {attivo.persi > 1e-6 && <PerchePerso key={`perche-${attivo.id}`} sid={sid} esercizio={attivo.id} errori={errori} salvato={confermati[attivo.id]}
            confermato={(e) => void confermato(attivo.id, e)} fuoco={daFuoco === attivo.id} preso={() => setDaFuoco(null)}
            fine={fine?.es === attivo.id ? fine : undefined} />}
          {attivo.persi <= 1e-6 && ripassi.dati?.[attivo.id] && <p className="tenue">{torna(ripassi.dati[attivo.id].torna, new Date())}</p>}
          {saltati.has(attivo.id) ? <p className="tenue">La funzione non è stata svolta.</p>
            : <Falliti key={attivo.id} test={attivo.test} vaiAllaRiga={(n) => setRiga({ n })} analisi={analizza} />}
          <details key={`c${attivo.id}${riga ? 'r' : ''}`} className="suo" open={attivo.persi > 1e-6 || !!riga}>
            <summary>Il tuo codice</summary>
            <Codice codice={s.codice} da={mostrato.da} a={mostrato.a} riga={riga} />
          </details>
          <details key={`t${attivo.id}`} className="suo testo-report">
            <summary>Testo dell’esercizio</summary>
            <Testo esercizio={prova.esercizi.find((e) => e.id === attivo.id)!} />
          </details>
          <Grezzo esito={esito} />
        </section>
      </main>
    </div>
  )
}
