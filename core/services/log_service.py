import logging
import re
import sys
from collections import deque
from datetime import datetime
from logging.handlers import RotatingFileHandler
from pathlib import Path

LOG_DIR = Path("data/logs")
LOG_FILE = LOG_DIR / "bot.log"
LOG_LINE_RE = re.compile(r"^\[(?P<time>.*?)\] \[(?P<level>.*?)\] \((?P<logger>.*?)\): (?P<message>.*)$")


class MemoryLogHandler(logging.Handler):
    """Перехватывает сообщения logging в кольцевой буфер для веб-панели."""

    def __init__(self, buffer: deque):
        super().__init__()
        self.buffer = buffer

    def emit(self, record: logging.LogRecord):
        try:
            msg = self.format(record)
            self.buffer.append({
                "time": datetime.fromtimestamp(record.created).strftime("%Y-%m-%d %H:%M:%S"),
                "level": record.levelname,
                "logger": record.name,
                "message": msg,
            })
        except Exception:
            self.handleError(record)


class StreamToLog:
    """Перенаправляет print / stderr в консоль, в буфер веб-панели и в файл на диске."""

    def __init__(self, original_stream, buffer: deque, file_logger: logging.Logger, level: str = "INFO"):
        self.original_stream = original_stream
        self.buffer = buffer
        self.file_logger = file_logger
        self.level = level

    def write(self, text: str):
        if self.original_stream:
            self.original_stream.write(text)
        clean = text.strip()
        if clean:
            self.buffer.append({
                "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "level": self.level,
                "logger": "stdout" if self.level == "INFO" else "stderr",
                "message": clean,
            })
            if self.level == "ERROR":
                self.file_logger.error(clean)
            else:
                self.file_logger.info(clean)

    def flush(self):
        if self.original_stream:
            self.original_stream.flush()


class LogService:
    def __init__(self, maxlen: int = 500):
        self.records: deque[dict] = deque(maxlen=maxlen)
        self._installed = False
        self._file_handler: RotatingFileHandler | None = None

    def _load_history_from_disk(self):
        """Подгружает последние записи из data/logs/bot.log при старте сервера."""
        if not LOG_FILE.exists():
            return
        try:
            lines = LOG_FILE.read_text(encoding="utf-8", errors="replace").splitlines()
            for line in lines[-self.records.maxlen:]:
                match = LOG_LINE_RE.match(line)
                if match:
                    self.records.append(match.groupdict())
        except Exception:
            pass

    def install(self):
        """Подключает RotatingFileHandler и перехватчики к корневому логгеру."""
        if self._installed:
            return
        self._installed = True

        LOG_DIR.mkdir(parents=True, exist_ok=True)
        self._load_history_from_disk()

        # 1. Обработчик для памяти (веб-интерфейс)
        mem_handler = MemoryLogHandler(self.records)
        mem_handler.setFormatter(logging.Formatter("%(message)s"))

        # 2. Обработчик для диска (ротация по 5 МБ, 5 резервных файлов)
        self._file_handler = RotatingFileHandler(
            LOG_FILE,
            maxBytes=5 * 1024 * 1024,
            backupCount=5,
            encoding="utf-8",
        )
        self._file_handler.setFormatter(
            logging.Formatter("[%(asctime)s] [%(levelname)s] (%(name)s): %(message)s", datefmt="%Y-%m-%d %H:%M:%S")
        )

        # Вешаем обработчики только на root_logger, чтобы избежать дублирования строк
        root_logger = logging.getLogger()
        root_logger.setLevel(logging.INFO)
        root_logger.addHandler(mem_handler)
        root_logger.addHandler(self._file_handler)

        for name in ("uvicorn", "uvicorn.error", "aiogram", "discord"):
            lg = logging.getLogger(name)
            lg.propagate = True

        # Отдельный логгер только для записи print/stderr на диск
        stdout_disk_logger = logging.getLogger("stdout")
        stdout_disk_logger.propagate = False
        stdout_disk_logger.setLevel(logging.INFO)
        stdout_disk_logger.addHandler(self._file_handler)

        sys.stdout = StreamToLog(sys.stdout, self.records, stdout_disk_logger, "INFO")
        sys.stderr = StreamToLog(sys.stderr, self.records, stdout_disk_logger, "ERROR")

    def get_logs(self, level: str = "") -> list[dict]:
        items = list(self.records)
        if level:
            items = [r for r in items if r["level"] == level.upper()]
        return items

    def export_as_text(self, level: str = "") -> str:
        """Если фильтр не задан — отдает полный файл с диска, иначе фильтрует буфер."""
        if not level and LOG_FILE.exists():
            return LOG_FILE.read_text(encoding="utf-8", errors="replace")

        items = self.get_logs(level=level)
        if not items:
            return "No log records available.\n"
        lines = [
            f"[{r['time']}] [{r['level']}] ({r['logger']}): {r['message']}"
            for r in items
        ]
        return "\n".join(lines) + "\n"

    def clear(self):
        """Очищает буфер в памяти и текущий файл логов на диске."""
        self.records.clear()
        if LOG_FILE.exists():
            LOG_FILE.write_text("", encoding="utf-8")


log_service = LogService()
