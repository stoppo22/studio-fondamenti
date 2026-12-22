import { useEffect, useState } from 'react'
import { api, ErroreApi } from './api'

/** Una GET che può durare secondi: dati, errore con "Riprova", e da quanto si aspetta. */
export function useRichiesta<T>(percorso: string | null) {
  const [giro, setGiro] = useState(0)
  const [stato, setStato] = useState<{ di: string | null; dati?: T; errore?: ErroreApi }>({ di: null })
  const [secondi, setSecondi] = useState(0)
  useEffect(() => {
    setSecondi(0)
    setStato({ di: percorso })
    if (!percorso) return
    let vivo = true
    const da = Date.now()
    const tic = setInterval(() => setSecondi(Math.floor((Date.now() - da) / 1000)), 500)
    api<T>(percorso).then(
      (dati) => { if (vivo) setStato({ di: percorso, dati }) },
      (errore: ErroreApi) => { if (vivo) setStato({ di: percorso, errore }) },
    ).finally(() => clearInterval(tic))
    return () => { vivo = false; clearInterval(tic) }
  }, [percorso, giro])
  // la risposta di prima non vale per l'indirizzo nuovo
  const suo = stato.di === percorso
  return { dati: suo ? stato.dati : undefined, errore: suo ? stato.errore : undefined, secondi, riprova: () => setGiro((g) => g + 1) }
}
