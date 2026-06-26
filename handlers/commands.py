"""Базовые команды: /start, /help, /about и /applications (для админов).

Этот роутер обрабатывает простые команды без состояния. FSM-диалог
вынесен в dialog.py.
"""

from __future__ import annotations

from aiogram import F, Router
from aiogram.filters import Command, CommandStart
from aiogram.types import Message

from config import Config
from db import Database
from keyboards import BTN_HELP, main_menu

router = Router(name="commands")

_HELP_TEXT = (
    "<b>Что я умею</b>\n\n"
    "• /start — запустить бота и открыть меню\n"
    "• /help — показать эту справку\n"
    "• /about — информация о шаблоне\n"
    "• «📝 Оставить заявку» — пошаговый диалог "
    "(имя → email → сообщение)\n\n"
    "Заявки сохраняются в базу и доступны администратору."
)

_ABOUT_TEXT = (
    "<b>tg-bot-starter</b>\n\n"
    "Стартовый каркас Telegram-бота на <b>aiogram 3.x</b> (async).\n"
    "Демонстрирует чистую структуру проекта: конфиг через .env, "
    "роутеры, FSM-диалог, хранение в SQLite и клавиатуры.\n\n"
    "Это демонстрационный/портфолио-проект — используйте как основу "
    "для собственных ботов."
)


@router.message(CommandStart())
async def cmd_start(message: Message) -> None:
    """Приветствие и показ главного меню."""
    user = message.from_user
    name = user.first_name if user else "друг"
    await message.answer(
        f"Привет, <b>{name}</b>! 👋\n\n"
        "Это демо-бот на aiogram 3. Выберите действие в меню "
        "или отправьте /help.",
        reply_markup=main_menu(),
    )


@router.message(Command("help"))
@router.message(F.text == BTN_HELP)
async def cmd_help(message: Message) -> None:
    """Справка по командам (и по нажатию кнопки «Помощь»)."""
    await message.answer(_HELP_TEXT, reply_markup=main_menu())


@router.message(Command("about"))
async def cmd_about(message: Message) -> None:
    """Краткая информация о проекте."""
    await message.answer(_ABOUT_TEXT, reply_markup=main_menu())


@router.message(Command("applications"))
async def cmd_applications(message: Message, config: Config, db: Database) -> None:
    """Показывает последние заявки. Доступно только администраторам.

    Зависимости config и db прокидываются через workflow_data
    диспетчера (см. bot.py).
    """
    user = message.from_user
    if user is None or user.id not in config.admin_ids:
        await message.answer("Команда доступна только администраторам.")
        return

    apps = await db.list_applications(limit=10)
    if not apps:
        await message.answer("Заявок пока нет.")
        return

    total = await db.count_applications()
    lines = [f"<b>Последние заявки</b> (всего: {total})\n"]
    for app in apps:
        lines.append(
            f"#{app.id} · {app.created_at}\n"
            f"  👤 {app.name} · ✉️ {app.email}\n"
            f"  💬 {app.message}"
        )
    await message.answer("\n\n".join(lines))
