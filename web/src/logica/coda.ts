/** Coda dei salvataggi: una PUT alla volta, sempre con l'ultimo testo, mai sovrascrivere in silenzio. */

export type Locale = { codice: string; versione: number; quando: string; sporco: boolean }
export type DalServer = { codice: string; versione: number; salvato_il: string | null; stato: string }
export type Stato = 'salvato' | 'attesa' | 'salvataggio' | 'errore' | 'conflitto' | 'chiusa'

export type Memoria = {
  leggi(): Locale | null
  scrivi(l: Locale): void
  /** tiene da parte un testo scartato */
  accantona(codice: string): void
}

type Opzioni = {
  invia(codice: string, versione: number): Promise<{ versione: number; salvato_il: string }>
  rileggi(): Promise<DalServer>
  memoria: Memoria
  cambiato(): void
  ritardo?: number
  ritenta?: number
}

export class Coda {
  stato: Stato = 'salvato'
  testo = ''
  salvatoIl: string | null = null
  errore = ''
  memoriaPiena = false
  conflitto: { server: DalServer; quandoLocale: string } | null = null
  private salvato = ''
  private versione = 0
  private quando = ''
  private inviati = new Set<string>()
  private inVolo: Promise<boolean> | null = null
  private timer: ReturnType<typeof setTimeout> | undefined
  private fermata = false
  constructor(private o: Opzioni) {}

  get sporco() {
    return this.testo !== this.salvato
  }

  /** Restituisce il testo da mettere nell'editor. */
  avvia(server: DalServer): string {
    this.versione = server.versione
    this.salvato = this.testo = server.codice
    this.salvatoIl = server.salvato_il
    const locale = this.o.memoria.leggi()
    if (locale?.sporco && locale.codice !== server.codice) {
      this.testo = locale.codice
      this.quando = locale.quando
      if (locale.versione === server.versione) {
        this.stato = 'attesa'
        this.programma(0)
      } else {
        this.versione = locale.versione
        this.stato = 'conflitto'
        this.conflitto = { server, quandoLocale: locale.quando }
      }
    }
    return this.testo
  }

  modifica(testo: string, urgente = false) {
    if (testo === this.testo) return
    this.testo = testo
    this.quando = new Date().toISOString()
    this.ricorda()
    if (this.stato === 'conflitto' || this.stato === 'chiusa') return
    if (this.stato === 'salvato') this.stato = 'attesa'
    this.programma(urgente ? 0 : (this.o.ritardo ?? 800))
    this.o.cambiato()
  }

  /** Salva subito. Vero quando il server ha l'ultimo testo. */
  salva(): Promise<boolean> {
    clearTimeout(this.timer)
    if (this.stato === 'conflitto' || this.stato === 'chiusa') return Promise.resolve(!this.sporco)
    this.inVolo ??= this.pompa().finally(() => (this.inVolo = null))
    return this.inVolo
  }

  risolvi(scelta: 'locale' | 'server'): string {
    if (!this.conflitto) return this.testo
    const { server } = this.conflitto
    this.o.memoria.accantona(scelta === 'locale' ? server.codice : this.testo)
    this.versione = server.versione
    this.salvato = server.codice
    this.salvatoIl = server.salvato_il
    if (scelta === 'server') this.testo = server.codice
    this.conflitto = null
    this.stato = 'attesa'
    this.ricorda()
    void this.salva()
    this.o.cambiato()
    return this.testo
  }

  /** Il battito dice che il server è più avanti (terminale, altra scheda). Restituisce il testo da mettere
   *  nell'editor se qui non c'era nulla in sospeso; altrimenti è un conflitto. */
  async altrove(versione: number): Promise<string | null> {
    // con una PUT in volo la versione alta può essere la nostra: decide il battito dopo
    const fermo = () => this.inVolo !== null || this.stato === 'conflitto' || this.stato === 'chiusa'
    if (fermo() || versione <= this.versione) return null
    let server: DalServer
    try {
      server = await this.o.rileggi()
    } catch {
      return null
    }
    if (fermo() || server.versione <= this.versione) return null
    if (this.sporco) {
      this.confronta(server)
      return null
    }
    clearTimeout(this.timer)
    const cambiato = server.codice !== this.testo
    if (cambiato) this.o.memoria.accantona(this.testo)
    this.versione = server.versione
    this.salvato = this.testo = server.codice
    this.salvatoIl = server.salvato_il
    this.ricorda()
    this.imposta('salvato')
    return cambiato ? server.codice : null
  }

  /** Lasciando la pagina: niente altri tentativi, il testo resta in memoria. */
  ferma() {
    this.fermata = true
    clearTimeout(this.timer)
  }

  private programma(ms: number) {
    clearTimeout(this.timer)
    if (!this.fermata) this.timer = setTimeout(() => void this.salva(), ms)
  }

  private ricorda() {
    try {
      this.o.memoria.scrivi({ codice: this.testo, versione: this.versione, quando: this.quando, sporco: this.sporco })
      this.memoriaPiena = false
    } catch {
      this.memoriaPiena = true
    }
  }

  private imposta(stato: Stato, errore = '') {
    this.stato = stato
    this.errore = errore
    this.o.cambiato()
  }

  private async pompa(): Promise<boolean> {
    while (this.sporco) {
      const testo = this.testo
      this.imposta('salvataggio')
      this.inviati.add(testo)
      try {
        const r = await this.o.invia(testo, this.versione)
        this.versione = r.versione
        this.salvatoIl = r.salvato_il
        this.salvato = testo
        this.inviati.clear()
        this.ricorda()
      } catch (e) {
        const { codice, message } = e as { codice?: string; message: string }
        if (codice === 'sessione_chiusa') {
          this.imposta('chiusa', message)
          return false
        }
        if (codice === 'versione_vecchia' && (await this.riallinea())) {
          if (this.stato === 'conflitto' || (this.stato as Stato) === 'chiusa') return false
          continue
        }
        this.imposta('errore', message)
        this.programma(this.o.ritenta ?? 3000)
        return false
      }
    }
    this.imposta('salvato')
    return true
  }

  /** Dopo un 409: se il server ha un testo mio (risposta persa) si va avanti, altrimenti si chiede. */
  private async riallinea(): Promise<boolean> {
    let server: DalServer
    try {
      server = await this.o.rileggi()
    } catch {
      return false
    }
    this.confronta(server)
    return true
  }

  private confronta(server: DalServer) {
    if (server.codice === this.testo || this.inviati.has(server.codice)) {
      this.versione = server.versione
      this.salvato = server.codice
      this.salvatoIl = server.salvato_il
      this.ricorda()
    } else if (server.stato !== 'in_corso') this.imposta('chiusa')
    else {
      this.conflitto = { server, quandoLocale: this.quando || new Date().toISOString() }
      this.imposta('conflitto')
    }
  }
}
