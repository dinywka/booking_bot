import logging
import os
import csv
from pathlib import Path
from datetime import datetime, timedelta
from dotenv import load_dotenv
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application, CommandHandler, CallbackQueryHandler,
    MessageHandler, filters, ContextTypes, ConversationHandler
)
from telegram.constants import ChatAction
from telegram.error import TelegramError

load_dotenv()
BOT_TOKEN = os.getenv("BOT_TOKEN")
ADMIN_ID = int(os.getenv("ADMIN_ID"))
print("🔍 ADMIN_ID из .env:", repr(ADMIN_ID))

# Логи
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
    handlers=[
        logging.FileHandler("bot.log"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Состояния
SERVICE, NAME, PHONE, DATETIME, CONFIRM = range(5)

SERVICES = ["💇 Стрижка", "💅 Маникюр", "💆 Массаж"]
DATA_DIR = Path("data")
BOOKINGS_FILE = DATA_DIR / "bookings.csv"


# === ВСПОМОГАТЕЛЬНЫЕ ===
async def delete_prev_message(context: ContextTypes.DEFAULT_TYPE):
    """Удаляет предыдущее сообщение, если сохранено в context.user_data."""
    prev_msg_id = context.user_data.get("last_message_id")
    chat_id = context.user_data.get("chat_id")
    if prev_msg_id and chat_id:
        try:
            await context.bot.delete_message(chat_id=chat_id, message_id=prev_msg_id)
        except TelegramError as e:
            logger.debug(f"Не удалось удалить сообщение: {e}")


def validate_phone(phone: str) -> bool:
    """Проверяет формат телефона (минимум 10 цифр)."""
    digits = ''.join(filter(str.isdigit, phone))
    return len(digits) >= 10


def validate_datetime(dt_str: str) -> bool:
    """Проверяет формат даты-времени (YYYY-MM-DD HH:MM)."""
    try:
        dt = datetime.strptime(dt_str.strip(), "%Y-%m-%d %H:%M")
        # Проверяем, что время в будущем
        if dt <= datetime.now():
            return False
        return True
    except ValueError:
        return False


def check_booking_exists(datetime_str: str, service: str) -> bool:
    """Проверяет, занято ли это время."""
    bookings = load_bookings()
    for b in bookings:
        if b["datetime"] == datetime_str and b["service"] == service:
            return True
    return False


def load_bookings():
    """Загружает брони из CSV."""
    if not BOOKINGS_FILE.exists():
        return []
    try:
        with open(BOOKINGS_FILE, newline="", encoding="utf-8") as f:
            return list(csv.DictReader(f))
    except Exception as e:
        logger.error(f"Ошибка при загрузке броней: {e}")
        return []


def save_booking(booking: dict):
    """Сохраняет бронь в CSV."""
    try:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        write_header = not BOOKINGS_FILE.exists()
        with open(BOOKINGS_FILE, "a", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            if write_header:
                writer.writerow(["user_id", "service", "name", "phone", "datetime"])
            writer.writerow([
                booking["user_id"],
                booking["service"],
                booking["name"],
                booking["phone"],
                booking["datetime"]
            ])
        logger.info(f"Бронь сохранена: {booking['name']} на {booking['datetime']}")
    except Exception as e:
        logger.error(f"Ошибка при сохранении брони: {e}")
        raise


def delete_booking(user_id, index):
    """Удаляет бронь пользователя."""
    try:
        bookings = load_bookings()
        user_bookings = [b for b in bookings if b["user_id"] == user_id]
        if index < len(user_bookings):
            to_delete = user_bookings[index]
            bookings = [b for b in bookings if not (
                    b["user_id"] == user_id and
                    b["service"] == to_delete["service"] and
                    b["datetime"] == to_delete["datetime"]
            )]
            with open(BOOKINGS_FILE, "w", newline="", encoding="utf-8") as f:
                writer = csv.DictWriter(f, fieldnames=["user_id", "service", "name", "phone", "datetime"])
                writer.writeheader()
                writer.writerows(bookings)
            logger.info(f"Бронь удалена: {to_delete['name']} ({to_delete['service']})")
            return True
        return False
    except Exception as e:
        logger.error(f"Ошибка при удалении брони: {e}")
        return False


# === ГЛАВНОЕ МЕНЮ ===
async def main_menu(update: Update, context: ContextTypes.DEFAULT_TYPE, text="👋 Привет! Выберите действие:"):
    user_id = str(update.effective_user.id)

    keyboard = [
        [InlineKeyboardButton(s, callback_data=f"service|{i}") for i, s in enumerate(SERVICES)],
        [InlineKeyboardButton("📋 Мои брони", callback_data="my_bookings")]
    ]
    if user_id == str(ADMIN_ID):
        keyboard.append([InlineKeyboardButton("📁 Все брони (админ)", callback_data="admin_bookings")])

    reply_markup = InlineKeyboardMarkup(keyboard)

    try:
        if update.callback_query:
            query = update.callback_query
            await query.answer()
            await query.edit_message_text(text, reply_markup=reply_markup)
        elif update.message:
            await update.message.reply_text(text, reply_markup=reply_markup)
        else:
            chat_id = update.effective_chat.id
            await context.bot.send_message(chat_id, text, reply_markup=reply_markup)
    except TelegramError as e:
        logger.error(f"Ошибка при отправке меню: {e}")

    return SERVICE


# === CALLBACK'И ===
async def service_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    _, idx = query.data.split("|")
    service = SERVICES[int(idx)]
    context.user_data["service"] = service
    await query.edit_message_text(
        f"Вы выбрали: {service}\n\nВведите ваше имя:",
        reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("⬅️ Назад", callback_data="back_main")]])
    )
    return NAME


async def name_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await delete_prev_message(context)
    name = update.message.text.strip()

    # Валидация имени
    if len(name) < 2 or len(name) > 50:
        msg = await update.message.reply_text(
            "❌ Имя должно быть от 2 до 50 символов.\n\nПовторите попытку:"
        )
        context.user_data["last_message_id"] = msg.message_id
        context.user_data["chat_id"] = update.message.chat_id
        return NAME

    context.user_data["name"] = name
    await update.message.reply_chat_action(ChatAction.TYPING)

    msg = await update.message.reply_text(
        "📞 Введите ваш номер телефона:",
        reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("🔙 Назад", callback_data="back_service")]
        ])
    )
    context.user_data["last_message_id"] = msg.message_id
    context.user_data["chat_id"] = update.message.chat_id
    return PHONE


async def phone_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await delete_prev_message(context)
    phone = update.message.text.strip()

    if not validate_phone(phone):
        msg = await update.message.reply_text(
            "❌ Некорректный номер телефона. Введите минимум 10 цифр.\n\nПовторите попытку:"
        )
        context.user_data["last_message_id"] = msg.message_id
        context.user_data["chat_id"] = update.message.chat_id
        return PHONE

    context.user_data["phone"] = phone

    # Быстрые кнопки времени
    today = datetime.now()
    tomorrow = today + timedelta(days=1)

    keyboard = [
        [
            InlineKeyboardButton(f"Сегодня 14:00", callback_data=f"qtime|{today.strftime('%Y-%m-%d')}|14:00"),
            InlineKeyboardButton(f"Сегодня 16:00", callback_data=f"qtime|{today.strftime('%Y-%m-%d')}|16:00"),
        ],
        [
            InlineKeyboardButton(f"Завтра 14:00", callback_data=f"qtime|{tomorrow.strftime('%Y-%m-%d')}|14:00"),
            InlineKeyboardButton(f"Завтра 16:00", callback_data=f"qtime|{tomorrow.strftime('%Y-%m-%d')}|16:00"),
        ],
        [InlineKeyboardButton("✏️ Ввести вручную", callback_data="manual_time")],
        [InlineKeyboardButton("⬅️ Назад", callback_data="back_name")]
    ]

    sent = await update.message.reply_text(
        "🗓️ Выберите время или введите вручную (YYYY-MM-DD HH:MM):",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

    context.user_data["last_message_id"] = sent.message_id
    context.user_data["chat_id"] = sent.chat_id

    return DATETIME


async def quick_time_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик быстрого выбора времени."""
    query = update.callback_query
    await query.answer()

    _, date, time = query.data.split("|")
    datetime_str = f"{date} {time}"

    if check_booking_exists(datetime_str, context.user_data["service"]):
        await query.edit_message_text(
            "❌ На это время уже есть запись. Выберите другое:",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("⬅️ Назад", callback_data="back_phone")]
            ])
        )
        return DATETIME

    context.user_data["datetime"] = datetime_str
    await show_confirm(query, context.user_data)
    return CONFIRM


async def manual_time_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Переход на ручной ввод времени."""
    query = update.callback_query
    await query.answer()
    await query.edit_message_text(
        "🗓️ Укажите дату и время (формат: YYYY-MM-DD HH:MM):\n"
        "Пример: 2025-10-15 15:30",
        reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("⬅️ Назад", callback_data="back_phone")]
        ])
    )
    return DATETIME


async def datetime_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await delete_prev_message(context)
    dt_str = update.message.text.strip()

    if not validate_datetime(dt_str):
        msg = await update.message.reply_text(
            "❌ Неверный формат или время в прошлом.\n"
            "Используйте формат: YYYY-MM-DD HH:MM\n"
            "Пример: 2025-10-15 15:30\n\n"
            "Повторите попытку:"
        )
        context.user_data["last_message_id"] = msg.message_id
        context.user_data["chat_id"] = update.message.chat_id
        return DATETIME

    if check_booking_exists(dt_str, context.user_data["service"]):
        msg = await update.message.reply_text(
            f"❌ На время {dt_str} для услуги '{context.user_data['service']}' уже есть запись.\n\n"
            "Выберите другое время:"
        )
        context.user_data["last_message_id"] = msg.message_id
        context.user_data["chat_id"] = update.message.chat_id
        return DATETIME

    context.user_data["datetime"] = dt_str
    await show_confirm(update.message, context.user_data)
    return CONFIRM


async def show_confirm(obj, data):
    """Показывает экран подтверждения."""
    text = (
        "📋 Проверьте заявку:\n\n"
        f"• Услуга: {data['service']}\n"
        f"• Имя: {data['name']}\n"
        f"• Телефон: {data['phone']}\n"
        f"• Время: {data['datetime']}"
    )

    keyboard = [
        [InlineKeyboardButton("✅ Подтвердить", callback_data="confirm_booking")],
        [InlineKeyboardButton("⬅️ Назад", callback_data="back_phone")],
        [InlineKeyboardButton("⬅️ В меню", callback_data="back_main")]
    ]

    if hasattr(obj, 'edit_message_text'):  # callback_query
        await obj.edit_message_text(text, reply_markup=InlineKeyboardMarkup(keyboard))
    else:  # message
        await obj.reply_text(text, reply_markup=InlineKeyboardMarkup(keyboard))


async def confirm_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    booking = {
        "user_id": str(query.from_user.id),
        "service": context.user_data["service"],
        "name": context.user_data["name"],
        "phone": context.user_data["phone"],
        "datetime": context.user_data["datetime"]
    }

    try:
        save_booking(booking)
        await query.edit_message_text(
            "✅ Ваша заявка принята!",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("⬅️ В меню", callback_data="back_main")]
            ])
        )

        # Уведомление админу
        admin_text = (
            f"📩 Новая заявка:\n"
            f"👤 {booking['name']}\n"
            f"📞 {booking['phone']}\n"
            f"💼 {booking['service']}\n"
            f"🕒 {booking['datetime']}"
        )
        await context.bot.send_message(chat_id=ADMIN_ID, text=admin_text)
        logger.info(f"Админу отправлено уведомление о новой заявке")
    except Exception as e:
        logger.error(f"Ошибка при подтверждении брони: {e}")
        await query.edit_message_text(
            "❌ Ошибка при сохранении заявки. Попробуйте позже.",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("⬅️ В меню", callback_data="back_main")]
            ])
        )

    context.user_data.clear()
    return SERVICE


# === МОИ БРОНИ / АДМИН ===
async def bookings_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user_id = str(query.from_user.id)
    all_bookings = load_bookings()

    if query.data == "my_bookings":
        user_bookings = [b for b in all_bookings if b["user_id"] == user_id]
        if not user_bookings:
            await query.edit_message_text("У вас пока нет броней.",
                                          reply_markup=InlineKeyboardMarkup(
                                              [[InlineKeyboardButton("⬅️ Назад", callback_data="back_main")]]))
            return

        text = "📋 Ваши брони:\n\n"
        keyboard = []
        for i, b in enumerate(user_bookings):
            text += f"• {b['service']} — {b['datetime']} ({b['name']})\n"
            keyboard.append([InlineKeyboardButton(f"❌ Удалить {b['service']}", callback_data=f"delete|{i}")])
        keyboard.append([InlineKeyboardButton("⬅️ Назад", callback_data="back_main")])

        await query.edit_message_text(text, reply_markup=InlineKeyboardMarkup(keyboard))

    elif query.data == "admin_bookings":
        if user_id != str(ADMIN_ID):
            await query.edit_message_text("⛔ Доступ запрещён.",
                                          reply_markup=InlineKeyboardMarkup(
                                              [[InlineKeyboardButton("⬅️ Назад", callback_data="back_main")]]))
            return

        if not all_bookings:
            await query.edit_message_text("Пока нет записей.",
                                          reply_markup=InlineKeyboardMarkup(
                                              [[InlineKeyboardButton("⬅️ Назад", callback_data="back_main")]]))
            return

        text = "📁 Все брони:\n\n"
        for b in all_bookings:
            text += f"👤 {b['name']} | 📞 {b['phone']} | {b['service']} | 🕒 {b['datetime']}\n"
        await query.edit_message_text(text, reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("⬅️ Назад", callback_data="back_main")]
        ]))

    return SERVICE


# === УДАЛЕНИЕ ===
async def delete_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user_id = str(query.from_user.id)
    _, idx = query.data.split("|")
    idx = int(idx)
    if delete_booking(user_id, idx):
        await query.edit_message_text("✅ Бронь удалена.",
                                      reply_markup=InlineKeyboardMarkup(
                                          [[InlineKeyboardButton("⬅️ Назад", callback_data="my_bookings")]]))
    else:
        await query.edit_message_text("⚠️ Ошибка при удалении.",
                                      reply_markup=InlineKeyboardMarkup(
                                          [[InlineKeyboardButton("⬅️ Назад", callback_data="my_bookings")]]))
    return SERVICE


# === BACK HANDLERS ===
async def back_to_main(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.clear()
    await main_menu(update, context)
    return SERVICE


async def back_to_service(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    await query.edit_message_text(
        "👋 Привет! Выберите действие:",
        reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton(s, callback_data=f"service|{i}") for i, s in enumerate(SERVICES)],
            [InlineKeyboardButton("📋 Мои брони", callback_data="my_bookings")]
        ])
    )
    return SERVICE


async def back_to_name(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    await query.edit_message_text(
        f"Вы выбрали: {context.user_data.get('service', 'Услуга')}\n\nВведите ваше имя:",
        reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("⬅️ Назад", callback_data="back_main")]])
    )
    return NAME


async def back_to_phone(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    await query.edit_message_text(
        "📞 Введите ваш номер телефона:",
        reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("⬅️ Назад", callback_data="back_service")]])
    )
    return PHONE


async def cancel_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await main_menu(update, context, "❌ Операция отменена.")
    return SERVICE


# === MAIN ===
def main():
    if not BOT_TOKEN:
        logger.error("BOT_TOKEN не найден в .env")
        return

    app = Application.builder().token(BOT_TOKEN).build()

    conv_handler = ConversationHandler(
        entry_points=[
            CommandHandler("start", lambda u, c: main_menu(u, c, "👋 Привет! Я помогу вам записаться.")),
            CommandHandler("book", lambda u, c: main_menu(u, c, "📅 Выберите услугу:")),
        ],
        states={
            SERVICE: [
                CallbackQueryHandler(service_callback, pattern=r"^service\|"),
                CallbackQueryHandler(bookings_callback, pattern=r"^(my_bookings|admin_bookings)$"),
                CallbackQueryHandler(delete_callback, pattern=r"^delete\|"),
                CallbackQueryHandler(back_to_main, pattern=r"^back_main$"),
                CallbackQueryHandler(cancel_command, pattern=r"^cancel$"),
            ],
            NAME: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, name_handler),
                CallbackQueryHandler(back_to_main, pattern=r"^back_main$"),
            ],
            PHONE: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, phone_handler),
                CallbackQueryHandler(back_to_service, pattern=r"^back_service$"),
            ],
            DATETIME: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, datetime_handler),
                CallbackQueryHandler(quick_time_callback, pattern=r"^qtime\|"),
                CallbackQueryHandler(manual_time_callback, pattern=r"^manual_time$"),
                CallbackQueryHandler(back_to_phone, pattern=r"^back_phone$"),
            ],
            CONFIRM: [
                CallbackQueryHandler(confirm_callback, pattern="^confirm_booking$"),
                CallbackQueryHandler(back_to_phone, pattern=r"^back_phone$"),
                CallbackQueryHandler(back_to_main, pattern=r"^back_main$"),
            ],
        },
        fallbacks=[CommandHandler("cancel", cancel_command)],
        allow_reentry=True
    )

    logger.info("Bot запущен 🚀")
    app.add_handler(conv_handler)
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()