"""Пакет хендлеров.

Каждый модуль экспортирует собственный Router. Здесь собираем их
в один список для удобной регистрации в bot.py.
"""

from __future__ import annotations

from aiogram import Router

from . import commands, dialog


def get_routers() -> list[Router]:
    """Возвращает роутеры в порядке регистрации.

    Порядок важен: специфичные команды/FSM раньше общих обработчиков.
    """
    return [commands.router, dialog.router]
