"""Una shell vera nella cartella di lavoro (sul Mac, nella sandbox), collegata a un WebSocket."""

import json
import os
import struct
import threading

import anyio
from anyio.to_thread import run_sync

from starlette.websockets import WebSocket, WebSocketDisconnect

if os.name == "nt":
    from .terminale_windows import apri, chiudi, dimensiona, leggi, scrivi
else:
    from .terminale_posix import apri, chiudi, dimensiona, leggi, scrivi


async def collega(ws: WebSocket, cartella):
    processo, fd = apri(cartella)
    fermo = threading.Event()

    async def esce(gruppo):
        try:
            while blocco := await run_sync(leggi, fd, fermo, abandon_on_cancel=True):
                await ws.send_bytes(blocco)
        except (WebSocketDisconnect, RuntimeError, OSError):
            pass
        gruppo.cancel_scope.cancel()

    async def entra(gruppo):
        try:
            while True:
                testo = await ws.receive_text()
                try:
                    m = json.loads(testo)
                    if m["t"] == "i":
                        await run_sync(scrivi, fd, str(m["d"]).encode(errors="replace"), fermo, abandon_on_cancel=True)
                    elif m["t"] == "r":
                        dimensiona(fd, max(1, min(int(m["c"]), 1000)), max(1, min(int(m["r"]), 1000)))
                except (ValueError, KeyError, TypeError, OverflowError, struct.error):
                    continue  # messaggio malformato: si ignora
        except (WebSocketDisconnect, RuntimeError, KeyError, OSError):
            pass
        gruppo.cancel_scope.cancel()

    try:
        async with anyio.create_task_group() as gruppo:
            gruppo.start_soon(esce, gruppo)
            gruppo.start_soon(entra, gruppo)
    finally:  # niente await prima di chiudi: deve girare anche se il server ci annulla
        fermo.set()
        chiudi(processo, fd)
    try:
        await ws.close()
    except (RuntimeError, WebSocketDisconnect):
        pass
