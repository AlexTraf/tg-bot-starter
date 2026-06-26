"""Конфигурация бота.

Загружает настройки из переменных окружения (.env через python-dotenv).
Никаких секретов в коде — только из окружения.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

# Загружаем .env из корня проекта (если файл есть).
load_dotenv()


@dataclass(frozen=True, slots=True)
class Config:
    """Иммутабельные настройки приложения.

    Attributes:
        bot_token: Токен бота, полученный у @BotFather.
        admin_ids: Множество Telegram ID администраторов (видят заявки).
        db_path: Путь к файлу базы данных SQLite.
    """

    bot_token: str
    admin_ids: frozenset[int] = field(default_factory=frozenset)
    db_path: Path = field(default=Path("bot.db"))


def _parse_admin_ids(raw: str | None) -> frozenset[int]:
    """Разбирает строку вида "123,456 789" в множество целых ID.

    Поддерживает разделители: запятая, пробел, точка с запятой.
    Нечисловые токены тихо игнорируются.
    """
    if not raw:
        return frozenset()

    normalized = raw.replace(";", ",").replace(" ", ",")
    ids: set[int] = set()
    for token in normalized.split(","):
        token = token.strip()
        if not token:
            continue
        try:
            ids.add(int(token))
        except ValueError:
            # Пропускаем мусор, чтобы одна опечатка не уронила запуск.
            continue
    return frozenset(ids)


def load_config() -> Config:
    """Читает и валидирует конфигурацию из окружения.

    Raises:
        RuntimeError: Если не задан обязательный BOT_TOKEN.
    """
    token = os.getenv("BOT_TOKEN", "").strip()
    if not token:
        raise RuntimeError(
            "Не задан BOT_TOKEN. Скопируйте .env.example в .env "
            "и пропишите токен от @BotFather."
        )

    return Config(
        bot_token=token,
        admin_ids=_parse_admin_ids(os.getenv("ADMIN_IDS")),
        db_path=Path(os.getenv("DB_PATH", "bot.db")),
    )
