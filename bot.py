"""Точка входа Telegram-бота (aiogram 3.x, long polling).

Сценарий запуска:
1. Загружаем конфиг из .env.
2. Инициализируем БД (SQLite).
3. Создаём Bot и Dispatcher, прокидываем зависимости в workflow_data.
4. Регистрируем роутеры и запускаем polling.

Запуск:  python bot.py
"""

from __future__ import annotations

import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage

from config import Config, load_config
from db import Database
from handlers import get_routers

logger = logging.getLogger("tg_bot_starter")


def setup_logging() -> None:
    """Настраивает формат логов с временной меткой [HH:MM:SS]."""
    logging.basicConfig(
        level=logging.INFO,
        format="[%(asctime)s] %(levelname)-8s %(name)s: %(message)s",
        datefmt="%H:%M:%S",
    )
    # aiohttp/aiogram бывают слишком болтливыми на DEBUG — оставляем INFO.
    logging.getLogger("aiogram.event").setLevel(logging.WARNING)


async def on_startup(bot: Bot, db: Database) -> None:
    """Хук старта: открываем БД и логируем, кто запущен."""
    await db.connect()
    me = await bot.get_me()
    logger.info("Бот @%s запущен. БД готова.", me.username)


async def on_shutdown(db: Database) -> None:
    """Хук остановки: аккуратно закрываем соединение с БД."""
    await db.close()
    logger.info("Бот остановлен, соединение с БД закрыто.")


async def main() -> None:
    """Собирает и запускает приложение."""
    setup_logging()

    config: Config = load_config()
    db = Database(config.db_path)

    bot = Bot(
        token=config.bot_token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    dp = Dispatcher(storage=MemoryStorage())

    # Зависимости, доступные во всех хендлерах как именованные аргументы.
    dp["config"] = config
    dp["db"] = db

    dp.startup.register(on_startup)
    dp.shutdown.register(on_shutdown)

    for router in get_routers():
        dp.include_router(router)

    logger.info("Запускаю polling…")
    try:
        # Сбрасываем накопленные офлайн-апдейты, чтобы не отвечать на старое.
        await bot.delete_webhook(drop_pending_updates=True)
        await dp.start_polling(bot, config=config, db=db)
    finally:
        await bot.session.close()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        # Чистый выход по Ctrl+C — без трейсбека в консоли.
        print("Остановлено пользователем.")
