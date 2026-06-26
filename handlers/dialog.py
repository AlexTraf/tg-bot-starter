"""FSM-диалог сбора заявки: имя → email → сообщение → подтверждение.

Демонстрирует работу с состояниями aiogram (StatesGroup, FSMContext),
валидацию ввода и сохранение результата в БД.
"""

from __future__ import annotations

import re

from aiogram import F, Router
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message

from db import Database
from keyboards import (
    BTN_CANCEL,
    BTN_NEW_APPLICATION,
    cancel_menu,
    confirm_application,
    main_menu,
)

router = Router(name="dialog")

# Простая проверка email — не RFC-полная, но отсекает явный мусор.
_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

_MAX_NAME_LEN = 80
_MAX_MESSAGE_LEN = 1000


class ApplicationForm(StatesGroup):
    """Шаги диалога заполнения заявки."""

    name = State()
    email = State()
    message = State()
    confirm = State()


# ──────────────────────────── вход и отмена ────────────────────────────


@router.message(Command("cancel"))
@router.message(F.text == BTN_CANCEL)
@router.callback_query(F.data == "app:cancel")
async def cancel_dialog(
    event: Message | CallbackQuery,
    state: FSMContext,
) -> None:
    """Прерывает диалог на любом шаге и очищает состояние."""
    await state.clear()
    text = "Заявка отменена. Возвращаю в меню."

    if isinstance(event, CallbackQuery):
        if event.message is not None:
            await event.message.answer(text, reply_markup=main_menu())
        await event.answer()
    else:
        await event.answer(text, reply_markup=main_menu())


@router.message(Command("apply"))
@router.message(F.text == BTN_NEW_APPLICATION)
async def start_dialog(message: Message, state: FSMContext) -> None:
    """Запускает FSM-диалог: спрашивает имя."""
    await state.set_state(ApplicationForm.name)
    await message.answer(
        "Давайте оформим заявку. Как вас зовут?\n"
        "<i>(в любой момент можно нажать «Отмена»)</i>",
        reply_markup=cancel_menu(),
    )


# ──────────────────────────── шаги формы ────────────────────────────


@router.message(ApplicationForm.name, F.text)
async def process_name(message: Message, state: FSMContext) -> None:
    """Принимает имя, валидирует длину, переходит к email."""
    name = (message.text or "").strip()
    if not name or len(name) > _MAX_NAME_LEN:
        await message.answer(
            f"Имя должно быть от 1 до {_MAX_NAME_LEN} символов. "
            "Попробуйте ещё раз."
        )
        return

    await state.update_data(name=name)
    await state.set_state(ApplicationForm.email)
    await message.answer("Отлично! Теперь укажите ваш email.")


@router.message(ApplicationForm.email, F.text)
async def process_email(message: Message, state: FSMContext) -> None:
    """Валидирует email и переходит к тексту сообщения."""
    email = (message.text or "").strip()
    if not _EMAIL_RE.match(email):
        await message.answer(
            "Похоже, это не email. Введите адрес в формате name@example.com."
        )
        return

    await state.update_data(email=email)
    await state.set_state(ApplicationForm.message)
    await message.answer("Принято. Опишите ваш вопрос или сообщение.")


@router.message(ApplicationForm.message, F.text)
async def process_message(message: Message, state: FSMContext) -> None:
    """Принимает текст заявки и показывает экран подтверждения."""
    text = (message.text or "").strip()
    if not text or len(text) > _MAX_MESSAGE_LEN:
        await message.answer(
            f"Сообщение должно быть от 1 до {_MAX_MESSAGE_LEN} символов. "
            "Попробуйте ещё раз."
        )
        return

    await state.update_data(message=text)
    await state.set_state(ApplicationForm.confirm)

    data = await state.get_data()
    preview = (
        "<b>Проверьте заявку:</b>\n\n"
        f"👤 <b>Имя:</b> {data['name']}\n"
        f"✉️ <b>Email:</b> {data['email']}\n"
        f"💬 <b>Сообщение:</b> {data['message']}\n\n"
        "Отправляем?"
    )
    await message.answer(preview, reply_markup=confirm_application())


@router.callback_query(ApplicationForm.confirm, F.data == "app:confirm")
async def confirm_dialog(
    callback: CallbackQuery,
    state: FSMContext,
    db: Database,
) -> None:
    """Сохраняет заявку в БД и завершает диалог."""
    data = await state.get_data()
    user_id = callback.from_user.id

    app_id = await db.save_application(
        user_id=user_id,
        name=data["name"],
        email=data["email"],
        message=data["message"],
    )
    await state.clear()

    if callback.message is not None:
        # Убираем inline-кнопки у сообщения с превью.
        await callback.message.edit_reply_markup(reply_markup=None)
        await callback.message.answer(
            f"Спасибо! Заявка <b>#{app_id}</b> принята. "
            "Мы свяжемся с вами по указанному email.",
            reply_markup=main_menu(),
        )
    await callback.answer("Заявка отправлена ✅")


# ──────────────────────── обработка некорректного ввода ────────────────────────


@router.message(
    StateFilter(
        ApplicationForm.name,
        ApplicationForm.email,
        ApplicationForm.message,
    )
)
async def reject_non_text(message: Message) -> None:
    """Ловит нетекстовые сообщения (фото, стикеры) внутри текстовых шагов."""
    await message.answer(
        "Пожалуйста, отправьте ответ текстом — или нажмите «Отмена»."
    )
