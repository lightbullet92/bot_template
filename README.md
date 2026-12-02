# Unified Telegram & Discord Bot Manager Template

Модульный шаблон на Python для управления системными и пользовательскими ботами (Telegram + Discord) с единой базой данных, матрицей прав доступа (RBAC), мультиязычностью и веб-панелью на FastAPI.

## Основные возможности
* **Единое ядро и два клиента:** `aiogram 3` (Telegram) и `discord.py` (Discord) с декомпозицией на роутеры и Cogs.
* **Гибкая БД:** переключение между `SQLite` и `MariaDB` одной переменной `DB_TYPE` в `.env`.
* **Пользовательские боты (`sources/bots/`):** генерация из `.py.tpl` шаблонов, встроенный редактор кода, горячая перезагрузка (`Reload`) и перехват ошибок.
* **Роли, группы и матрица прав:** разграничение доступа к командам и модулям для каждого пользователя.
* **Веб-панель управления:** авторизация по сессиям, управление запуском/автозапуском, профили пользователей, массовые рассылки (Broadcast), живые логи с ротацией на диск (`data/logs/`) и генератор `systemd` (`.service`).

---

## Быстрое развертывание нового проекта

### 1. Подготовка окружения (Linux / macOS)
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
```

### 2. Настройка конфигурации
```bash
cp .env.example .env
nano .env
```
Задайте `WEB_SECRET_KEY`, `ADMIN_USER`, `ADMIN_PASS`, токены ботов и при необходимости параметры БД или прокси.

### 3. Самодиагностика перед стартом
```bash
python check_health.py
```

### 4. Запуск
```bash
python main.py
```
Панель управления откроется по адресу: `http://<IP-адрес>:8000`

---

## Установка как Linux Systemd-сервис
1. Перейдите в веб-панели в раздел **Настройки** -> **Генерация Linux Systemd (.service)**.
2. Укажите имя сервиса и пользователя ОС, скачайте сгенерированный `.service` файл.
3. Активируйте сервис на сервере:
```bash
sudo mv bot_project.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now bot_project
```

---

## Структура директорий
* `config/` — модульные настройки (`api`, `database`, `proxy`, `noproxy`, `web`).
* `core/` — бизнес-логика, модели SQLAlchemy, сервисы, `i18n` и шаблоны `.py.tpl` / `.service.tpl`.
* `bots/` — системные боты Telegram и Discord (`handlers/`, `cogs/`, `middlewares/`, `filters/`).
* `frontend/` — сервер FastAPI, роутеры веб-панели и автоматически подключаемые стили (`frontend/styles/*.css`).
* `templates/` — HTML-шаблоны Jinja2.
* `locales/` — YAML-словари переводов (`ru`, `en`).
* `sources/bots/` — директория пользовательских ботов (`<Owner>/<platform>/<bot>.py`).
* `data/` — локальная БД SQLite и ротируемые файлы логов (создается автоматически).
