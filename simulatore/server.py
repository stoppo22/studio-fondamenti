"""API HTTP e WebSocket, solo su 127.0.0.1."""

import json
import mimetypes
import os
import secrets
import threading
import webbrowser
from http.cookies import CookieError, SimpleCookie

from starlette.applications import Starlette
from starlette.concurrency import run_in_threadpool
from starlette.requests import Request
from starlette.responses import FileResponse, HTMLResponse, JSONResponse
from starlette.routing import Route, WebSocketRoute

from . import allenamento, catalogo, percorsi, runner, terminale, versione
from .sessioni import CODICE_MASSIMO, Errore, Sessioni

COOKIE = "sim_token"
WEB = percorsi.RADICE / "simulatore" / "pagina"
# su Windows il registro può dire text/plain, e il browser rifiuta gli script
mimetypes.add_type("text/javascript", ".js")
mimetypes.add_type("text/css", ".css")
PAGINA_PROVVISORIA = """<!doctype html><html lang="it"><meta charset="utf-8"><title>Simulatore</title>
<p>Il motore è acceso. L'interfaccia non c'è ancora: usa <code>simulatore apri &lt;id&gt;</code>.</p>"""


def _token() -> str:
    """Resta uguale tra un riavvio e l'altro, così una pagina aperta riprende la sessione."""
    file = percorsi.DATI / "token"
    if not file.is_file():
        percorsi.DATI.mkdir(parents=True, exist_ok=True)
        with os.fdopen(os.open(file, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w") as f:
            f.write(secrets.token_urlsafe(32))
    return file.read_text().strip()


class Guardia:
    """Host, Origin e cookie, per HTTP e WebSocket."""

    def __init__(self, app, porta: int, token: str):
        self.app, self.token = app, token
        self.host = {f"127.0.0.1:{porta}", f"localhost:{porta}"}
        self.origini = {f"http://{h}" for h in self.host}

    def _rifiuto(self, scope):
        h = {k.decode("latin-1"): v.decode("latin-1") for k, v in scope["headers"]}
        if h.get("host") not in self.host:
            return "host_estraneo"
        if "origin" in h and h["origin"] not in self.origini:
            return "origine_estranea"
        if scope["type"] == "websocket" or scope["path"].startswith("/api"):
            try:
                c = SimpleCookie(h.get("cookie", "")).get(COOKIE)
            except CookieError:
                c = None
            if not c or not secrets.compare_digest(c.value.encode(), self.token.encode()):
                return "cookie_mancante"
        return None

    async def __call__(self, scope, receive, send):
        if scope["type"] in ("http", "websocket") and (motivo := self._rifiuto(scope)):
            if scope["type"] == "websocket":
                await send({"type": "websocket.close", "code": 1008})
            else:
                await JSONResponse({"errore": "Richiesta rifiutata: ricarica la pagina.", "codice": motivo},
                                   403)(scope, receive, send)
            return
        await self.app(scope, receive, send)


def _errore_json(_, e: Errore):
    return JSONResponse({"errore": e.messaggio, "codice": e.codice, **e.extra}, e.stato_http)


def _errore_interno(_, e: Exception):
    if isinstance(e, runner.SandboxAssente):
        return JSONResponse({"errore": str(e), "codice": "sandbox_assente"}, 503)
    return JSONResponse({"errore": "Errore interno del simulatore.", "codice": "errore_interno"}, 500)


async def _corpo(request: Request, **campi) -> dict:
    dati = bytearray()
    async for blocco in request.stream():
        dati += blocco
        if len(dati) > 3 * CODICE_MASSIMO:
            raise Errore(413, "richiesta_troppo_grande", "Richiesta troppo grande.")
    try:
        corpo = json.loads(dati or b"{}")
        assert isinstance(corpo, dict)
        for nome, tipo in campi.items():
            assert isinstance(corpo.get(nome), tipo) and not isinstance(corpo.get(nome), bool)
    except (ValueError, AssertionError, RecursionError):
        raise Errore(400, "richiesta_non_valida", "Richiesta non valida.")
    return corpo


def _etichettata(prova, etichette, giorno):
    """La prova con `sigillata` e, per esercizio, `breve` e `tipo` (null se manca l'etichetta)."""
    di = etichette.get(prova["id"], {})
    return {**prova, "sigillata": allenamento.sigillata(prova["id"], giorno),
            "esercizi": [{**e, **{k: di.get(e["id"], {}).get(k) for k in ("breve", "tipo")}} for e in prova["esercizi"]]}


def _senza_testo(prova):
    return {**prova, "esercizi": [{k: v for k, v in e.items() if k != "testo"} for e in prova["esercizi"]]}


def crea_app(porta: int, sessioni: Sessioni | None = None) -> Starlette:
    s = sessioni or Sessioni()
    token = _token()

    def api(funzione):
        """Gestore sincrono eseguito in un thread: non blocca battiti e terminale."""
        async def gestore(request: Request):
            return JSONResponse(await run_in_threadpool(funzione, request.path_params))
        return gestore

    def di_versione(funzione):
        async def gestore(request: Request):
            p, versione = request.path_params, request.query_params.get("versione")
            return JSONResponse(await run_in_threadpool(funzione, p["id"], p["test"], versione))
        return gestore

    def prove(_):
        etichette = catalogo.etichette()
        giorno = s.orologio().astimezone().date()
        return [_senza_testo(_etichettata(p, etichette, giorno)) for p in catalogo.carica().values()]

    def prova(p):
        trovata = catalogo.carica().get(p["id"])
        if not trovata:
            raise Errore(404, "prova_sconosciuta", "Questa prova non esiste.")
        return _etichettata(trovata, catalogo.etichette(), s.orologio().astimezone().date())

    async def classifica(r):
        corpo = await _corpo(r, classe=str)
        p = r.path_params
        return JSONResponse(await run_in_threadpool(s.classifica_errore, p["id"], p["esercizio"], corpo["classe"]))

    async def crea_sessione(r):
        corpo = await _corpo(r, prova_id=str)
        extra = {k: corpo.get(k) for k in ("esercizio", "da", "origine")}
        if any(v is not None and not isinstance(v, str) for v in extra.values()):
            raise Errore(400, "richiesta_non_valida", "Richiesta non valida.")
        ripasso, apri = corpo.get("ripasso_di"), corpo.get("apri_sigillata", False)
        if ripasso is not None and not (isinstance(ripasso, dict) and all(
                isinstance(ripasso.get(k), str) for k in ("prova_id", "esercizio"))) or not isinstance(apri, bool):
            raise Errore(400, "richiesta_non_valida", "Richiesta non valida.")
        extra.update(ripasso_di=ripasso, apri_sigillata=apri)
        return JSONResponse(await run_in_threadpool(lambda: s.crea(corpo["prova_id"], **extra)), 201)

    async def salva(r):
        corpo = await _corpo(r, codice=str, versione=int)
        return JSONResponse(await run_in_threadpool(s.salva, r.path_params["id"], corpo["codice"], corpo["versione"]))

    async def apri_aiuto(r):
        corpo = await _corpo(r, livello=int)
        p = r.path_params
        return JSONResponse(await run_in_threadpool(s.apri_aiuto, p["id"], p["esercizio"], corpo["livello"]))

    def immagine(r: Request):
        p = r.path_params
        return FileResponse(s.immagine(p["id"], p["test"], p["nome"], r.query_params.get("versione")),
                            media_type="image/png",
                            headers={"X-Content-Type-Options": "nosniff", "Cache-Control": "no-store"})

    async def battito(r):
        corpo = await _corpo(r)
        esercizio = corpo.get("esercizio")
        return JSONResponse(await run_in_threadpool(
            s.battito, r.path_params["id"], esercizio if isinstance(esercizio, str) else None))

    def file_di_lavoro(p):
        radice = s.lavoro(p["id"])
        res = []
        for cartella, _, nomi in os.walk(radice):  # non segue i link a cartelle
            for n in nomi:
                f = os.path.join(cartella, n)
                if not os.path.islink(f) and os.path.isfile(f):
                    res.append({"percorso": os.path.relpath(f, radice).replace(os.sep, "/"), "byte": os.path.getsize(f)})
        return sorted(res, key=lambda x: x["percorso"])

    def un_file(r: Request):
        radice = s.lavoro(r.path_params["id"])
        vera = radice.parent.resolve() / "lavoro"
        try:
            f = (vera / r.path_params["percorso"]).resolve()
            ok = f.is_relative_to(vera) and f.is_file()
        except (OSError, ValueError, RuntimeError):
            ok = False
        if not ok:
            raise Errore(404, "file_non_trovato", "File non trovato nella cartella di lavoro.")
        tipo = mimetypes.guess_type(f.name)[0]
        if not tipo or not tipo.startswith("image/"):
            tipo = "text/plain; charset=utf-8" if f.suffix in (".py", ".txt", ".json", ".csv", "") else "application/octet-stream"
        return FileResponse(f, media_type=tipo, headers={"X-Content-Type-Options": "nosniff",
                                                         "Content-Security-Policy": "sandbox"})

    async def ws_terminale(ws):
        try:
            sessione = await run_in_threadpool(s.ottieni, ws.path_params["id"])
            if sessione["stato"] != "in_corso":
                raise Errore(409, "sessione_chiusa", "La sessione è chiusa.")
            cartella = s.lavoro(sessione["id"])
        except Errore:
            await ws.close(1008)
            return
        await ws.accept()
        await terminale.collega(ws, cartella)

    def pagina(r: Request):
        if r.path_params.get("percorso", "").startswith("api"):
            raise Errore(404, "percorso_sconosciuto", "Percorso sconosciuto.")
        risposta = HTMLResponse(PAGINA_PROVVISORIA)
        if WEB.is_dir():
            f = (WEB / r.path_params.get("percorso", "")).resolve()
            if not (f.is_relative_to(WEB.resolve()) and f.is_file()):
                f = WEB / "index.html"
            if f.is_file():
                risposta = FileResponse(f)
                if f.name == "index.html":  # gli altri file hanno l'hash nel nome
                    risposta.headers["Cache-Control"] = "no-cache"
        risposta.set_cookie(COOKIE, token, httponly=True, samesite="strict")
        return risposta

    base = "/api/sessioni/{id}"
    app = Starlette(routes=[
        Route("/api/prove", api(prove)),
        Route("/api/oggi", api(lambda _: s.oggi())),
        Route("/api/versione", api(lambda _: {"nuova": versione.ce_n_e_una_nuova()})),
        Route("/api/prove/{id}", api(prova)),
        Route("/api/sessioni", api(lambda _: s.elenco())),
        Route("/api/sessioni", crea_sessione, methods=["POST"]),
        Route(base, api(lambda p: s.ottieni(p["id"]))),
        Route(base + "/codice", salva, methods=["PUT"]),
        Route(base + "/battito", battito, methods=["POST"]),
        Route(base + "/esegui", api(lambda p: s.esegui(p["id"])), methods=["POST"]),
        Route(base + "/interrompi", api(lambda p: s.interrompi(p["id"])), methods=["POST"]),
        Route(base + "/consegna", api(lambda p: s.consegna(p["id"])), methods=["POST"]),
        Route(base + "/abbandona", api(lambda p: s.abbandona(p["id"])), methods=["POST"]),
        Route(base + "/confronti/{test}", di_versione(s.confronto)),
        Route(base + "/confronti/{test}/{nome}", immagine),
        Route(base + "/passi/{test}", di_versione(s.passi)),
        Route(base + "/ripasso", api(lambda p: s.ripasso(p["id"]))),
        Route(base + "/errori", api(lambda p: s.errori(p["id"]))),
        Route(base + "/errori/{esercizio}", classifica, methods=["PUT"]),
        Route(base + "/soluzione/{esercizio}", api(lambda p: s.soluzione(p["id"], p["esercizio"]))),
        Route(base + "/aiuti/{esercizio}", api(lambda p: s.aiuti(p["id"], p["esercizio"]))),
        Route(base + "/aiuti/{esercizio}", apri_aiuto, methods=["POST"]),
        Route(base + "/file", api(file_di_lavoro)),
        Route(base + "/file/{percorso:path}", un_file),
        WebSocketRoute(base + "/terminale", ws_terminale),
        Route("/", pagina),
        Route("/{percorso:path}", pagina),
    ], exception_handlers={Errore: _errore_json, Exception: _errore_interno})
    app.add_middleware(Guardia, porta=porta, token=token)
    return app


def avvia(porta: int = 8765, senza_browser: bool = False):
    import uvicorn

    catalogo.carica()  # errore chiaro subito se manca
    app = crea_app(porta)
    url = f"http://127.0.0.1:{porta}/"
    print(f"Simulatore su {url}  (Ctrl+C per chiudere)")
    if not senza_browser:
        threading.Timer(1, webbrowser.open, [url]).start()
    uvicorn.run(app, host="127.0.0.1", port=porta, log_level="warning")
