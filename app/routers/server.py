import os
import signal
import threading
import time

from fastapi import APIRouter

router = APIRouter(prefix='/api/server', tags=['server'])


def _prozess_beenden():
    time.sleep(0.5)
    os.kill(os.getpid(), signal.SIGINT)


@router.post('/beenden')
def beenden():
    threading.Thread(target=_prozess_beenden, daemon=True).start()
    return {'detail': 'Ladebuch wird beendet. Du kannst dieses Fenster jetzt schließen.'}
