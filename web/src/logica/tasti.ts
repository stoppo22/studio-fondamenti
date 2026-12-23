export const mac = typeof navigator !== 'undefined' && /Mac/.test(navigator.platform)

/** Il tasto dei comandi: ⌘ sul Mac, Ctrl altrove. */
export const comando = (e: { metaKey: boolean; ctrlKey: boolean }) => (mac ? e.metaKey : e.ctrlKey)

const ALTROVE: Record<string, string> = {
  '⌘F, ⌥⌘F': 'Ctrl+F, Ctrl+H', '⌃⇧M': 'Ctrl+M', '⌃`': 'Ctrl + tasto a sinistra dell’1',
}

/** Una scorciatoia scritta alla maniera del Mac, come si legge sulla tastiera di chi usa l'app. */
export function tasti(t: string, suMac = mac) {
  if (suMac) return t
  return ALTROVE[t] ?? t.replace(/[⌘⌃]/g, 'Ctrl+').replace(/⇧/g, 'Maiusc+').replace('↵', 'Invio')
}
