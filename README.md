# tg-bot-starter — стартовый шаблон Telegram-бота на Python

Готовый переиспользуемый каркас Telegram-бота на **aiogram 3.x** (полностью
асинхронный). Шаблон демонстрирует чистую структуру проекта, работу с
конфигом через `.env`, роутеры, **FSM-диалог** и хранение данных в **SQLite**.

Подходит как основа для собственных ботов: модерация, заявки/лиды,
уведомления, мини-CRM, автоматизация рутины.

> Это демонстрационный (портфолио) проект. Код рабочий и компилируется, но
> для запуска нужен собственный токен бота от [@BotFather](https://t.me/BotFather).

---

## Возможности

- **Команды** `/start`, `/help`, `/about` — приветствие и справка.
- **FSM-диалог** сбора заявки: бот по шагам спрашивает **имя → email → сообщение**,
  валидирует ввод, показывает превью и сохраняет заявку в базу.
- **Хранение в SQLite** (стандартный `sqlite3`, без тяжёлых ORM); запись в БД
  вынесена в пул потоков, чтобы не блокировать event loop.
- **Команда `/applications`** для администраторов — просмотр последних заявок.
- **Inline- и reply-клавиатуры**, кнопка «Отмена» на любом шаге диалога.
- **Никаких секретов в коде** — токен и настройки только из `.env`.
- Аккуратные логи с временной меткой `[HH:MM:SS]`, докстринги и type hints.

---

## Технологии

- Python 3.11+
- [aiogram 3.x](https://docs.aiogram.dev/) — асинхронный фреймворк для Telegram Bot API
- python-dotenv — загрузка конфигурации из `.env`
- sqlite3 (стандартная библиотека) — хранение заявок

---

## Структура проекта

```
tg-bot-starter/
├── bot.py              # точка входа: конфиг, БД, диспетчер, polling
├── config.py           # чтение и валидация .env (BOT_TOKEN, ADMIN_IDS, DB_PATH)
├── db.py               # слой SQLite: модель Application, save/list/count
├── keyboards.py        # фабрики inline/reply клавиатур
├── handlers/
│   ├── __init__.py     # сборка роутеров
│   ├── commands.py     # /start, /help, /about, /applications
│   └── dialog.py       # FSM-диалог: имя → email → сообщение → подтверждение
├── requirements.txt
├── .env.example        # шаблон конфигурации
├── .gitignore          # .env, *.db, __pycache__ и пр.
└── README.md
```

---

## Установка

```bash
# 1. Клонировать репозиторий и перейти в папку
cd tg-bot-starter

# 2. Создать и активировать виртуальное окружение
python -m venv .venv
# Windows:
.venv\Scripts\activate
# Linux/macOS:
source .venv/bin/activate

# 3. Установить зависимости
pip install -r requirements.txt
```

---

## Настройка `.env`

Скопируйте `.env.example` в `.env` и заполните значения:

```bash
# Windows
copy .env.example .env
# Linux/macOS
cp .env.example .env
```

| Переменная   | Описание                                                        | Обязательна |
|--------------|-----------------------------------------------------------------|:-----------:|
| `BOT_TOKEN`  | Токен бота от [@BotFather](https://t.me/BotFather)              |      да      |
| `ADMIN_IDS`  | ID администраторов через запятую (видят `/applications`)        |     нет      |
| `DB_PATH`    | Путь к файлу базы SQLite (по умолчанию `bot.db`)                |     нет      |

Свой Telegram ID можно узнать у [@userinfobot](https://t.me/userinfobot).

---

## Запуск

```bash
python bot.py
```

После старта в консоли появится строка вида
`[12:00:00] INFO  tg_bot_starter: Бот @your_bot запущен. БД готова.`
Откройте бота в Telegram и отправьте `/start`.

---

## Деплой (кратко)

**systemd (Linux-сервер).** Создайте юнит `/etc/systemd/system/tg-bot.service`:

```ini
[Unit]
Description=tg-bot-starter
After=network.target

[Service]
WorkingDirectory=/opt/tg-bot-starter
ExecStart=/opt/tg-bot-starter/.venv/bin/python bot.py
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now tg-bot
journalctl -u tg-bot -f      # смотреть логи
```

**Docker.** Минимальный `Dockerfile`:

```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
CMD ["python", "bot.py"]
```

```bash
docker build -t tg-bot-starter .
docker run --env-file .env -v "$(pwd)/data:/app/data" tg-bot-starter
```

> Файл `.env` и базу данных (`*.db`) в репозиторий не коммитим — они уже в `.gitignore`.

---

## Лицензия

Свободно используйте как основу для своих проектов.
