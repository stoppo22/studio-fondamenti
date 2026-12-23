import { useEffect, useLayoutEffect, useRef, useState } from 'react'
import { api, nomeProva, type Oggi as Dati, type Previsione, type Prova, type Sessione, type Voce } from './api'
import { useAvvio } from './Avvio'
import { durata, minuti, numero, punti } from './logica/formato'
import { CLASSI, dataBreve, dataLunga, giorno, intervallo, lento, titoloEsame } from './logica/oggi'
import { Attesa, frecce, Navigazione, Regolo, Tema, vai } from './ui'

type Tutto = { oggi: Dati; prove: Prova[]; sessioni: Sessione[] }

export default function Oggi() {
  const [dati, setDati] = useState<Tutto>()
  const [errore, setErrore] = useState('')
  const [giro, setGiro] = useState(0)
  const avvio = useAvvio()

  const aFuoco = useRef<HTMLElement | null>(null)

  useEffect(() => {
    let vivo = true
    document.title = 'Oggi'
    Promise.all([api<Dati>('/oggi'), api<Prova[]>('/prove'), api<Sessione[]>('/sessioni')])
      .then(([oggi, prove, sessioni]) => {
        if (!vivo) return
        aFuoco.current = document.activeElement as HTMLElement | null
        setDati({ oggi, prove, sessioni })
        setErrore('')
      })
      .catch((e: Error) => vivo && setErrore(e.message))
    return () => { vivo = false }
  }, [giro])

  // se l'aggiornamento sposta la riga, il fuoco la segue
  useLayoutEffect(() => {
    const era = aFuoco.current
    if (era?.isConnected && era !== document.activeElement && !document.querySelector('dialog[open]')) era.focus({ preventScroll: true })
  }, [dati])

  useEffect(() => {
    let data = giorno(new Date())
    const aggiorna = () => { if (!document.hidden) setGiro((g) => g + 1) }
    const orologio = setInterval(() => {
      if (giorno(new Date()) === data) return
      data = giorno(new Date())
      setGiro((g) => g + 1)
    }, 30_000)
    addEventListener('focus', aggiorna)
    document.addEventListener('visibilitychange', aggiorna)
    return () => {
      clearInterval(orologio)
      removeEventListener('focus', aggiorna)
      document.removeEventListener('visibilitychange', aggiorna)
    }
  }, [])

  const oggi = dati?.oggi
  const inCorso = dati?.sessioni.find((s) => s.stato === 'in_corso' && !s.esercizio)
  const primoGiorno = !!dati && !inCorso && !dati.sessioni.some((s) => s.stato === 'consegnata')
  const prossima = oggi?.prossima_simulazione
  const daProporre = dati?.prove.find((p) => p.id === prossima?.prova_id)
  const esame = oggi ? titoloEsame(oggi.giorni) : null
  const simOggi = prossima?.quando === 'oggi' && !inCorso
  const comincia = (v: Voce) => (v.sessione_id ? vai(`/esame/${v.sessione_id}`)
    : void avvio.esercizio(v.prova_id, { esercizio: v.esercizio, ripasso_di: v.ripasso_di ?? undefined }))
  const simulazione = prossima && (
    <p className={simOggi ? 'prossima sopra' : 'prossima'}>
      <span><b>{simOggi ? 'Simulazione di oggi' : `Prossima simulazione ${prossima.quando === 'oggi' ? 'oggi' : `il ${dataLunga(prossima.quando)}`}`}</b>: {nomeProva(prossima.prova_id)}. {prossima.frase}</span>
      {daProporre && !inCorso && <button className={simOggi ? 'primario' : undefined} onClick={() => avvio.chiedi(daProporre)}>Comincia la simulazione</button>}
    </p>
  )

  return (
    <main className="prove oggi">
      <header>
        <Navigazione qui="Oggi" />
        <h1 className="nascosto">Oggi</h1>
        {oggi && oggi.giorni > 0 && <span className="tenue giorni">{oggi.giorni === 1 ? '1 giorno' : `${oggi.giorni} giorni`} all’esame</span>}
        <Tema />
      </header>
      {avvio.nodo}
      <VersioneNuova />
      {errore && (
        <p className="avviso errore" role="alert">{errore} Controlla che il simulatore sia acceso.{' '}
          <button className="link" onClick={() => { setErrore(''); setGiro(giro + 1) }}>Riprova</button></p>
      )}
      {!dati && !errore && <Attesa />}
      {inCorso && (
        <section className="in-corso" aria-label="Prova in corso">
          <p><b>In corso: {nomeProva(inCorso.prova_id)}</b> restano {durata(inCorso.durata_s! - inCorso.trascorso_s)}</p>
          <button className="primario" onClick={() => vai(`/esame/${inCorso.id}`)}>Riprendi</button>
        </section>
      )}
      {esame ? (
        <div className="dopo">
          <h2>{esame}</h2>
          <VotoPrevisto p={oggi!.previsione} />
          <h2>Dove perdi punti</h2>
          <Tipi tipi={oggi!.tipi} />
        </div>
      ) : primoGiorno ? (
        <PrimoGiorno prova={daProporre} voci={oggi!.da_fare} attende={avvio.attende} simula={avvio.chiedi} comincia={comincia} />
      ) : oggi && (
        <div className={inCorso ? 'colonne-oggi secondo' : 'colonne-oggi'}>
          <div>
            {simOggi && simulazione}
            <DaFare oggi={oggi} principale={!inCorso && !simOggi} invece={simOggi} attende={avvio.attende} comincia={comincia} />
            {!simOggi && simulazione}
          </div>
          <div>
            <VotoPrevisto p={oggi.previsione} />
            <h2>Dove perdi punti</h2>
            <Tipi tipi={oggi.tipi} />
            {oggi.errori.length > 0 && (
              <>
                <h2>Perché li perdi</h2>
                <table className="densa">
                  <tbody>
                    {oggi.errori.map((e) => (
                      <tr key={e.classe}><th scope="row">{CLASSI.find(([id]) => id === e.classe)?.[1] ?? e.classe}</th>
                        <td className="d">{e.numero} {e.numero === 1 ? 'volta' : 'volte'}</td><td className="d">{punti(e.punti_persi)}</td></tr>
                    ))}
                  </tbody>
                </table>
              </>
            )}
            {oggi.da_classificare.length > 0 && (
              <p>
                <button className="link" onClick={() => {
                  const x = oggi.da_classificare[0]
                  vai(`/report/${x.sessione_id}?es=${x.esercizio}`)
                }}>Da classificare: {oggi.da_classificare.length} {oggi.da_classificare.length === 1 ? 'errore' : 'errori'}</button>
              </p>
            )}
            <h2>Ripassi nei prossimi giorni</h2>
            <ul className="settimana">
              {oggi.calendario.map((g) => <li key={g.data}><span className="tenue">{dataBreve(g.data)}</span> <b>{g.ripassi}</b></li>)}
            </ul>
          </div>
        </div>
      )}
    </main>
  )
}

const AGGIORNA = 'uv tool install --reinstall https://github.com/stoppo22/studio-fondamenti/archive/main.zip'

function VersioneNuova() {
  const [nuova, setNuova] = useState(false)
  const [copiato, setCopiato] = useState(false)
  useEffect(() => { api<{ nuova: boolean }>('/versione').then((v) => setNuova(v.nuova)).catch(() => {}) }, [])
  if (!nuova) return null
  return (
    <p className="versione" role="status">
      <b>C’è una versione nuova.</b> Chiudi l’app con Ctrl+C nel terminale, incolla questo comando e riaprila. I tuoi progressi restano.
      <span><code>{AGGIORNA}</code>
        <button className="piccolo" onClick={() => void navigator.clipboard.writeText(AGGIORNA).then(() => setCopiato(true))}>{copiato ? 'Copiato' : 'Copia'}</button></span>
    </p>
  )
}

/** Chi apre l'app per la prima volta: cos'è, com'è fatto l'esame, da dove cominciare. */
function PrimoGiorno({ prova, voci, attende, simula, comincia }: { prova?: Prova; voci: Voce[]; attende: boolean; simula(p: Prova): void; comincia(v: Voce): void }) {
  const unaPerTipo = voci.filter((v, i) => voci.findIndex((w) => w.tipo === v.tipo) === i).slice(0, 3).sort((a, b) => a.minuti - b.minuti)
  const data = prova?.id.match(/\d{4}-\d{2}-\d{2}/)?.[0]
  return (
    <div className="primo">
      <h2 className="titolo">Allenati sulle prove vere di Fondamenti di Programmazione</h2>
      <p>Scrivi il codice qui, lo corregge il <code>grade.py</code> della prova e vedi dove hai perso punti. Dal giorno dopo, in questa pagina trovi gli esercizi da ripassare.</p>
      {prova && (
        <>
          <h2>L’esame: {prova.esercizi.length} esercizi, {numero(prova.massimo)} punti, {numero(prova.durata_min / 60)} ore. Si supera con {numero(prova.soglia)}.</h2>
          <div inert aria-hidden="true"><Regolo esercizi={prova.esercizi.map((e) => ({ id: e.id, massimo: e.massimo, presi: null }))} soglia={prova.soglia} aperto={null} scegli={() => {}} /></div>
        </>
      )}
      <h2>Se hai 3 ore, fai una prova intera</h2>
      <p className="prossima">
        <span>{data && `È quella del ${dataLunga(data)} ${data.slice(0, 4)}. `}Alla fine hai il voto e sai su cosa lavorare.</span>
        <button className="primario" onClick={() => (prova ? simula(prova) : vai('/prove'))}>{prova ? 'Comincia la prova' : 'Scegli una prova'}</button>
      </p>
      <h2>Se hai meno tempo, fai un esercizio solo</h2>
      <p>Non c’è limite di tempo, e se ti blocchi hai tre aiuti.</p>
      {unaPerTipo.length > 0 && <Voci voci={unaPerTipo} principale={false} attende={attende} comincia={comincia} prima />}
      <p>Se vuoi scegliere tu, trovi tutto in <button className="link" onClick={() => vai('/prove')}>Prove</button>.</p>
    </div>
  )
}

function DaFare({ oggi, principale, invece, attende, comincia }: { oggi: Dati; principale: boolean; invece: boolean; attende: boolean; comincia(v: Voce): void }) {
  const totale = oggi.da_fare.reduce((s, v) => s + v.minuti, 0)
  if (!oggi.da_fare.length) {
    const domani = oggi.calendario[1]?.ripassi ?? 0
    return (
      <>
        <h2>Per oggi hai finito.</h2>
        <p>{domani === 0 ? 'Domani non torna nessun esercizio.' : domani === 1 ? 'Domani torna 1 esercizio.' : domani <= 4 ? `Domani tornano ${domani} esercizi.` : 'Domani tornano 4 esercizi, gli altri nei giorni dopo.'}</p>
        {oggi.anticipare.length > 0 ? <><h2>Se vuoi portarti avanti</h2><Voci voci={oggi.anticipare} principale={false} attende={attende} comincia={comincia} /></>
          : <p className="tenue">Se vuoi portarti avanti, scegli un esercizio da <button className="link" onClick={() => vai('/prove')}>Prove</button>.</p>}
      </>
    )
  }
  return (
    <>
      <h2>{invece ? 'Se oggi non hai 3 ore' : 'Da fare oggi'}<span className="tenue">: {totale} minuti{oggi.minuti_oggi > 0 && `, già fatti ${oggi.minuti_oggi}`}</span></h2>
      <Voci voci={oggi.da_fare} principale={principale} attende={attende} comincia={comincia} />
    </>
  )
}

function Voci({ voci, principale, attende, comincia, prima = false }: { voci: Voce[]; principale: boolean; attende: boolean; comincia(v: Voce): void; prima?: boolean }) {
  return (
      <table>
        <thead><tr><th>Cosa</th><th>Tipo</th><th className="d">Minuti</th>{!prima && <th>Perché</th>}<th><span className="nascosto">Azione</span></th></tr></thead>
        <tbody>
          {voci.map((v, i) => (
            <tr key={`${v.prova_id}.${v.esercizio}`} tabIndex={0} onKeyDown={(e) => {
              frecce(e)
              if (e.key === 'Enter' && e.target === e.currentTarget && !e.repeat) { e.preventDefault(); comincia(v) }
            }}>
              <td className="cosa"><b>{v.breve}</b>{v.generata && <span className="tenue"> Generata</span>}
                {!prima && <span className="tenue">{v.esercizio}{!v.generata && ` di ${nomeProva(v.prova_id)}`}</span>}</td>
              <td>{v.tipo}</td>
              <td className="d">{v.minuti}</td>
              {!prima && <td>{v.frase}</td>}
              <td className="d">
                <button className={principale && i === 0 ? 'primario' : undefined} disabled={attende}
                  aria-label={`${v.sessione_id ? 'Riprendi' : 'Comincia'}: ${v.breve}`} onClick={() => comincia(v)}>
                  {v.sessione_id ? 'Riprendi' : 'Comincia'}
                </button>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
  )
}

/** Il voto previsto su un regolo di 32 punti: fascia, centro, soglia, e le simulazioni come tacche sottili. */
function VotoPrevisto({ p }: { p: Previsione }) {
  const testo = intervallo(p)
  const a = (voto: number) => `${(100 * voto) / p.massimo}%`
  return (
    <section aria-label="Voto previsto">
      <h2>Voto previsto</h2>
      {testo && <p className="intervallo">{testo}</p>}
      <div className="voto-regolo" role="img" aria-label={`${testo ?? 'Nessuna previsione'}. Soglia ${numero(p.soglia)} su ${numero(p.massimo)}.`}
        style={{ backgroundSize: `${100 / p.massimo}% 100%` }}>
        {p.basso !== null && p.alto !== null && (
          <i className={p.stato === 'ok' ? 'fascia' : 'fascia incerta'} style={{ left: a(p.basso), width: a(p.alto - p.basso) }} />
        )}
        {p.punti.map((x, i) => <i key={i} className="prova" title={`${nomeProva(x.prova_id)}: ${numero(x.voto)}`} style={{ left: a(x.voto) }} />)}
        {p.voto !== null && <i className="centro" style={{ left: a(p.voto) }} />}
        <i className="soglia-voto" style={{ left: a(p.soglia) }}><span>soglia {numero(p.soglia)}</span></i>
      </div>
      <p className="tenue">{p.frase}</p>
    </section>
  )
}

function Tipi({ tipi }: { tipi: Dati['tipi'] }) {
  const maggiore = Math.max(0.01, ...tipi.map((t) => t.peso))
  return (
    <>
    <ul className="tipi">
      <li className="intesta"><span className="tempo">Minuti, attesi</span></li>
      {tipi.map((t) => {
        const quota = t.tentati && t.massimo ? t.punti / t.massimo : null
        return (
          <li key={t.tipo}>
            <span className="nome" title={t.tipo}>{t.tipo}</span>
            <span className="peso">
              <span style={{ width: `${(100 * t.peso) / maggiore}%` }} role="img"
                aria-label={`${Math.round(t.peso * 100)}% dei punti d’esame${quota === null ? ', mai provato' : ''}`}>
                {quota !== null && <><i className="presi" style={{ width: `${100 * quota}%` }} /><i className="persi" /></>}
              </span>
            </span>
            <span className="quanto">{quota === null ? <span className="tenue">mai provato</span> : `${numero(t.punti)} su ${numero(t.massimo)}`}</span>
            <span className={lento(t.minuti, t.minuti_attesi) ? 'tempo lento' : 'tempo'}>
              {t.minuti !== null && minuti(t.minuti * 60)}{t.minuti !== null && t.minuti_attesi !== null && `, ${t.minuti_attesi}`}
            </span>
          </li>
        )
      })}
    </ul>
    <p className="tenue primo-tentativo">Conta il primo tentativo di ogni esercizio.</p>
    </>
  )
}
