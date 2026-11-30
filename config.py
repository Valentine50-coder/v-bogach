"""Налаштування агента Валентини. Ключі й токени тільки в Railway → Variables."""
import os

BOT_TOKEN = os.environ.get("BOT_TOKEN", "")
ADMIN_IDS = [int(x) for x in os.environ.get("ADMIN_ID", "").replace(" ", "").split(",") if x.isdigit()]
DB_PATH = os.environ.get("DB_PATH", "bot.db")

# Інтенсив «Здоровий кишківник»
INTENSIVE_NAME = "Здоровий кишківник"
INTENSIVE_AMOUNT = 1444          # сума для автоматичної оплати, грн
INTENSIVE_PRICE_NOTE = "до 23.11"  # підпис біля ціни
INSTALL_PARTS = [482, 481, 481]  # розтермінування: суми платежів (разом 1444), наступні через кожні 30 днів
INSTALL_DAYS = 30
INTENSIVE_START = "24.11"
INTENSIVE_LENGTH = "2 тижні"
INTENSIVE_FORMAT = "Telegram-канал та чат підтримки"

# Нік Валентини для питань (наприклад "@valentina"); порожньо = питання йдуть адмінам через агента
AUTHOR_CONTACT = "@health_shvets"
CHANNEL_URL = "https://t.me/health_vshvets"  # канал Валентини
CHANNEL_USERNAME = "@health_vshvets"  # 11.11: обов'язкова підписка; порожньо = не перевіряємо

# Кнопки стартового меню: (текст, код). Поки що всі відповідають «скоро».
START_BUTTONS = [
    ("Гайд «Як приборкати...»", "guide"),
    ("Курс «Здоров'я дітей»", "kids"),
    ("🦋 Курс «Ввімкни свою щитовидку»", "shchyt"),  # 30.11
    ("Консультації", "consult"),
    ("Супровід з харчування", "support"),
    ("Розбір аналізів", "analyses"),
    ("Знижки на аналізи", "discounts"),  # 24.11
]
