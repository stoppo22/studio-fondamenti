export type Scelta = 'sistema' | 'chiaro' | 'scuro'
const buio = matchMedia('(prefers-color-scheme: dark)')
const ascoltatori = new Set<() => void>()

export const scelta = () => (localStorage.getItem('tema') ?? 'sistema') as Scelta

export function applica() {
  const s = scelta()
  document.documentElement.dataset.tema = s === 'sistema' ? (buio.matches ? 'scuro' : 'chiaro') : s
  ascoltatori.forEach((f) => f())
}

export function scegli(s: Scelta) {
  localStorage.setItem('tema', s)
  applica()
}

export function alCambio(f: () => void) {
  ascoltatori.add(f)
  return () => void ascoltatori.delete(f)
}

export const token = (nome: string) =>
  getComputedStyle(document.documentElement).getPropertyValue(`--${nome}`).trim()
    // la build abbrevia #FFFFFF in #fff, che Monaco rifiuta
    .replace(/^#(\w)(\w)(\w)$/, '#$1$1$2$2$3$3')

buio.addEventListener('change', applica)
