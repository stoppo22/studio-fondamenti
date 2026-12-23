import { useEffect, useState } from 'react'
import { createRoot } from 'react-dom/client'
import '@fontsource-variable/archivo/standard.css'
import '@fontsource-variable/jetbrains-mono/index.css'
import './stile.css'
import { applica } from './tema'
import Oggi from './Oggi'
import Prove from './Prove'
import Esame from './Esame'
import Report from './Report'
import Analisi from './Analisi'

applica()

function App() {
  const [percorso, setPercorso] = useState(location.pathname)
  useEffect(() => {
    const cambia = () => setPercorso(location.pathname)
    addEventListener('popstate', cambia)
    return () => removeEventListener('popstate', cambia)
  }, [])
  const [, schermata, id, test, linguetta] = percorso.split('/')
  if (schermata === 'esame' && id) return <Esame key={id} sid={id} />
  if (schermata === 'report' && id) return <Report key={id} sid={id} />
  if (schermata === 'analisi' && id && test) return <Analisi key={id} sid={id} test={test} linguetta={linguetta} />
  return schermata === 'prove' ? <Prove /> : <Oggi />
}

createRoot(document.getElementById('app')!).render(<App />)
