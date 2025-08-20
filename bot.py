from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, KeyboardButton, ReplyKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, MessageHandler, filters, ContextTypes
import os

# --- настройки ---
TOKEN = "8426768732:AAFd2C82FcJOnfQ6pH9tR896KIqOIt2_pkY"
CHANNEL_USERNAME = "@poznaya_review_collector"

# список кафе
cafes = {
    "1. ул. Волжская, 33": "https://2gis.ru/irkutsk/branches/70000001028535260/firm/70000001099953919/104.218111%2C52.348523/tab/reviews/addreview?m=104.280722%2C52.288162%2F10.79",
    "2. ул. Октябрьской революции, 12/1": "https://2gis.ru/irkutsk/branches/70000001028535260/firm/70000001043745016/104.300765%2C52.290241/tab/reviews/addreview?m=104.280722%2C52.288162%2F10.79",
    "3. ул. Бородина, ст. 9": "https://2gis.ru/irkutsk/branches/70000001028535260/firm/70000001047839732/104.307004%2C52.228072/tab/reviews/addreview?m=104.280722%2C52.288162%2F10.79",
    "4. пр. Юрия Тена, 23": "https://2gis.ru/irkutsk/branches/70000001028535260/firm/70000001039705734/104.258818%2C52.253519/tab/reviews/addreview?m=104.280722%2C52.288162%2F10.79",
    "5. ул. Лермонтова, 17": "https://2gis.ru/irkutsk/branches/70000001028535260/firm/70000001081141464/104.253635%2C52.275682/tab/reviews/addreview?m=104.280722%2C52.288162%2F10.79",
    "6. ул. Баумана, 214/1": "https://2gis.ru/irkutsk/branches/70000001028535260/firm/70000001065617178/104.153789%2C52.352188/tab/reviews/addreview?m=104.280722%2C52.288162%2F10.79",
    "7. ул. Мира, 100а": "https://2gis.ru/irkutsk/branches/70000001028535260/firm/70000001099953919/104.218111%2C52.348523/tab/reviews/addreview?m=104.280722%2C52.288162%2F10.79"
}

# временное хранилище
user_data = {}

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = [[InlineKeyboardButton(cafe, callback_data=f"cafe|{cafe}")] for cafe in cafes]
    reply_markup = InlineKeyboardMarkup(keyboard)
    await update.message.reply_text("Привет, я бот сети кафе 'Унга'! Пожалуйста, выберите кафе, для которого хотите оставить отзыв:", reply_markup=reply_markup)

async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    data = query.data.split("|")

    if data[0] == "cafe":
        cafe_name = data[1]
        user_data[query.from_user.id] = {"cafe": cafe_name}
        keyboard = [[InlineKeyboardButton(str(i), callback_data=f"rate|{i}")] for i in range(1, 6)]
        reply_markup = InlineKeyboardMarkup(keyboard)
        await query.message.reply_text(f"Вы выбрали: {cafe_name}\n\nПожалуйста, оцените работу кафе от 1 до 5:", reply_markup=reply_markup)

    elif data[0] == "rate":
        rating = int(data[1])
        user_data[query.from_user.id]["rating"] = rating

        if rating <= 3:
            await query.message.reply_text("Очень жаль, что вам не понравилось 😔\nПожалуйста, оставьте обратную связь (можно прикрепить фото).")
        else:
            cafe_name = user_data[query.from_user.id]["cafe"]
            link = cafes[cafe_name]
            await query.message.reply_text(
                f"Спасибо за высокую оценку! 🙏\nМы будем признательны, если вы оставите отзыв на [2ГИС]({link})",
                parse_mode="Markdown",
                disable_web_page_preview=True
            )
            await send_to_channel(update, context, extra_text="Положительный отзыв без комментариев")
            user_data.pop(query.from_user.id, None)

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.message.from_user.id
    if uid in user_data and "rating" in user_data[uid] and user_data[uid]["rating"] <= 3:
        user_data[uid]["text"] = update.message.text

        keyboard = [
            [InlineKeyboardButton("Оставить контакт", callback_data="contact")],
            [InlineKeyboardButton("Мне не нужна обратная связь", callback_data="no_contact")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)

        await update.message.reply_text(
            "Спасибо за отзыв! Мы обязательно передадим его персоналу.\nХотите оставить контакт для связи?",
            reply_markup=reply_markup
        )

async def handle_photo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.message.from_user.id
    if uid in user_data:
        photo_file = update.message.photo[-1].file_id
        user_data[uid]["photo"] = photo_file

async def button_contact(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    uid = query.from_user.id

    if query.data == "contact":
        contact_button = KeyboardButton("Отправить контакт", request_contact=True)
        reply_markup = ReplyKeyboardMarkup([[contact_button]], one_time_keyboard=True, resize_keyboard=True)
        await query.message.reply_text("Пожалуйста, отправьте ваш контакт:", reply_markup=reply_markup)

    elif query.data == "no_contact":
        await query.message.reply_text("Благодарим за уделенное время и хорошего дня! 🌿")
        await send_to_channel(update, context)
        user_data.pop(uid, None)

async def handle_contact(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.message.from_user.id
    if uid in user_data:
        user_data[uid]["contact"] = update.message.contact.phone_number
        await update.message.reply_text("Спасибо! Мы свяжемся с вами при необходимости.")
        await send_to_channel(update, context)
        user_data.pop(uid, None)

async def send_to_channel(update: Update, context: ContextTypes.DEFAULT_TYPE, extra_text=""):
    uid = update.effective_user.id
    data = user_data.get(uid, {})

    text = f"📋 Новый отзыв\n👤 Пользователь: {update.effective_user.full_name}\n🏬 Кафе: {data.get('cafe')}\n⭐ Оценка: {data.get('rating')}\n💬 Отзыв: {data.get('text', extra_text)}\n📞 Контакт: {data.get('contact', 'не указан')}"

    if "photo" in data:
        await context.bot.send_photo(chat_id=CHANNEL_USERNAME, photo=data["photo"], caption=text)
    else:
        await context.bot.send_message(chat_id=CHANNEL_USERNAME, text=text)

def main():
    app = Application.builder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(button_handler, pattern="^(cafe|rate)"))
    app.add_handler(CallbackQueryHandler(button_contact, pattern="^(contact|no_contact)"))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    app.add_handler(MessageHandler(filters.PHOTO, handle_photo))
    app.add_handler(MessageHandler(filters.CONTACT, handle_contact))

    print("Бот запущен...")
    app.run_polling()

if __name__ == "__main__":
    main()
