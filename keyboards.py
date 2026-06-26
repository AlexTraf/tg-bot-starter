"""Фабрики клавиатур (inline и reply).

Вынесены отдельно, чтобы хендлеры не загромождались разметкой
и кнопки можно было переиспользовать.
"""

from __future__ import annotations

from aiogram.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    ReplyKeyboardMarkup,
)

# Текстовые константы для кнопок — единый источник правды,
# чтобы хендлеры могли сверять нажатия по тем же строкам.
BTN_NEW_APPLICATION = "📝 Оставить заявку"
BTN_HELP = "ℹ️ Помощь"
BTN_CANCEL = "✖️ Отмена"


def main_menu() -> ReplyKeyboardMarkup:
    """Главное reply-меню, всегда доступное пользователю."""
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=BTN_NEW_APPLICATION)],
            [KeyboardButton(text=BTN_HELP)],
        ],
        resize_keyboard=True,
        input_field_placeholder="Выберите действие…",
    )


def cancel_menu() -> ReplyKeyboardMarkup:
    """Клавиатура с одной кнопкой отмены — показывается внутри FSM."""
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text=BTN_CANCEL)]],
        resize_keyboard=True,
        input_field_placeholder="Введите ответ или нажмите Отмена…",
    )


def confirm_application() -> InlineKeyboardMarkup:
    """Inline-кнопки подтверждения заявки на последнем шаге диалога."""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="✅ Отправить", callback_data="app:confirm"),
                InlineKeyboardButton(text="✖️ Отмена", callback_data="app:cancel"),
            ]
        ]
    )
