import os
import uvicorn
from config import settings

# Пробрасываем NO_PROXY из .env в системное окружение процесса
os.environ["NO_PROXY"] = settings.noproxy.as_string
os.environ["no_proxy"] = settings.noproxy.as_string

if __name__ == "__main__":
    uvicorn.run(
        "frontend.app:app",
        host=settings.web.web_host,
        port=settings.web.web_port,
        reload=False
    )
