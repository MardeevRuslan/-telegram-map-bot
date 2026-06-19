import logging
import re
import os
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, WebAppInfo
from telegram.ext import ContextTypes
from .storage import storage

log = logging.getLogger(__name__)

COORD_PATTERN = re.compile(
    r'(-?\d+\.?\d*)\s*[,;]\s*(-?\d+\.?\d*)(?:\s*-\s*(\w+))?'
)


def _get_tunnel_url() -> str:
    return os.environ["TUNNEL_URL"]


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    log.info("Start command from user %s (%s)", user.id, user.username or "no username")
    await update.message.reply_text(
        "Привет! Отправь мне координаты в формате:\n"
        "55.7558, 37.6173\n\n"
        "Можно несколько точек в одном сообщении.\n"
        "Имя точки через тире: 55.7558, 37.6173 - Москва"
    )


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    text = update.message.text.strip()
    log.info("Message from user %s: %.80s", user.id, text)
    matches = COORD_PATTERN.findall(text)
    if not matches:
        log.warning("No coordinates found in message from user %s", user.id)
        await update.message.reply_text(
            "Не понял координаты. Отправь в формате:\n55.7558, 37.6173"
        )
        return

    points = []
    for lat_str, lng_str, label in matches:
        lat, lng = float(lat_str), float(lng_str)
        if abs(lat) > 90 or abs(lng) > 180:
            log.warning("Coordinates out of range from user %s: %s, %s", user.id, lat, lng)
            await update.message.reply_text(
                f"Координаты {lat}, {lng} вне допустимого диапазона."
            )
            return
        points.append((lat, lng, label if label else None))

    log.info("User %s sent %d valid point(s): %s", user.id, len(points), points)
    map_id = storage.save(points)
    web_app_url = f"{_get_tunnel_url()}/map?id={map_id}"

    keyboard = [[InlineKeyboardButton(
        text="🌍 Открыть карту",
        web_app=WebAppInfo(url=web_app_url)
    )]]

    log.info("Reply to user %s with WebApp URL: %s", user.id, web_app_url)
    await update.message.reply_text(
        text=f"Найдено точек: {len(points)}",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )


async def handle_clean(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    n = storage.clean_all()
    log.info("Clean command: removed %d expired maps", n)
    await update.message.reply_text(f"Очищено устаревших карт: {n}")
