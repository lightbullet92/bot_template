import os
import signal
import sys
import uvicorn
from config import settings

os.environ["NO_PROXY"] = settings.noproxy.as_string
os.environ["no_proxy"] = settings.noproxy.as_string


def handle_exit(sig, frame):
    print("\n[System] Получен сигнал остановки, завершаем работу...")
    sys.exit(0)


if __name__ == "__main__":
    signal.signal(signal.SIGINT, handle_exit)
    signal.signal(signal.SIGTERM, handle_exit)

    uvicorn.run(
        "frontend.app:app",
        host=settings.web.web_host,
        port=settings.web.web_port,
        reload=False,
        timeout_graceful_shutdown=2,  # Не ждать дольше 2 секунд при закрытии соединений
    )
