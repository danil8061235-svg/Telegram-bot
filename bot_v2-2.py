import json
import os

from telegram import (
    Update,
    ReplyKeyboardMarkup,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
)
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    ContextTypes,
    filters,
)

TOKEN = "TOKEN_HERE"
ADMIN_ID = 6110277021

ORDERS_FILE = "orders.json"
PURCHASES_FILE = "data.json"


def load_json(path, default):
    if not os.path.exists(path):
        return default
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except:
        return default


def save_json(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=4)


pending_links = {}  # admin_id -> customer_id


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    kb = [["خرید سرویس"], ["پشتیبانی"], ["خریدهای من"]]
    await update.message.reply_text(
        "به ربات خوش اومدی 👋",
        reply_markup=ReplyKeyboardMarkup(kb, resize_keyboard=True),
    )


async def text_messages(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text
    user_id = str(update.effective_user.id)

    if int(user_id) == ADMIN_ID and ADMIN_ID in pending_links:
        customer_id = str(pending_links[ADMIN_ID])

        purchases = load_json(PURCHASES_FILE, {})
        purchases.setdefault(customer_id, []).append(text)
        save_json(PURCHASES_FILE, purchases)

        await context.bot.send_message(
            chat_id=int(customer_id),
            text=f"✅ سفارش شما تایید شد\n\nلینک محصول:\n{text}"
        )

        del pending_links[ADMIN_ID]
        await update.message.reply_text("لینک برای مشتری ارسال شد.")
        return

    if text == "خرید سرویس":
        kb = [
            ["پلن 1 - 30 هزار"],
            ["پلن 2 - 50 هزار"],
            ["پلن 3 - 100 هزار"],
            ["پلن 4 - 200 هزار"],
            ["بازگشت"]
        ]
        await update.message.reply_text(
            "پلن را انتخاب کنید:",
            reply_markup=ReplyKeyboardMarkup(kb, resize_keyboard=True),
        )

    elif text.startswith("پلن"):
        orders = load_json(ORDERS_FILE, {})
        orders[user_id] = {
            "plan": text,
            "waiting_receipt": True
        }
        save_json(ORDERS_FILE, orders)

        await update.message.reply_text(
            "شماره کارت:\n6219-8619-5738-5247\n\nعکس رسید را ارسال کنید."
        )

    elif text == "پشتیبانی":
        await update.message.reply_text("@Dani8060")

    elif text == "خریدهای من":
        purchases = load_json(PURCHASES_FILE, {})
        items = purchases.get(user_id, [])

        if not items:
            await update.message.reply_text("هنوز خریدی نداری.")
        else:
            msg = "📦 خریدهای شما:\n\n"
            for i, item in enumerate(items, start=1):
                msg += f"{i}. {item}\n\n"
            await update.message.reply_text(msg)

    elif text == "بازگشت":
        await start(update, context)


async def photo_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    user_id = str(user.id)

    orders = load_json(ORDERS_FILE, {})

    if user_id not in orders:
        await update.message.reply_text("اول یک پلن انتخاب کن.")
        return

    caption = (
        f"رسید جدید\n\n"
        f"کاربر: {user.first_name}\n"
        f"ID: {user.id}\n"
        f"پلن: {orders[user_id]['plan']}"
    )

    keyboard = InlineKeyboardMarkup([[
        InlineKeyboardButton("✅ تایید", callback_data=f"approve_{user.id}"),
        InlineKeyboardButton("❌ رد", callback_data=f"reject_{user.id}")
    ]])

    await context.bot.send_photo(
        chat_id=ADMIN_ID,
        photo=update.message.photo[-1].file_id,
        caption=caption,
        reply_markup=keyboard,
    )

    await update.message.reply_text("رسید دریافت شد. منتظر تایید ادمین باشید.")


async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    data = query.data

    if data.startswith("approve_"):
        customer_id = int(data.split("_")[1])
        pending_links[ADMIN_ID] = customer_id

        orders = load_json(ORDERS_FILE, {})
        orders.pop(str(customer_id), None)
        save_json(ORDERS_FILE, orders)

        await query.message.reply_text("لینک محصول را ارسال کن.")

    elif data.startswith("reject_"):
        customer_id = int(data.split("_")[1])

        orders = load_json(ORDERS_FILE, {})
        orders.pop(str(customer_id), None)
        save_json(ORDERS_FILE, orders)

        await context.bot.send_message(
            customer_id,
            "❌ سفارش شما رد شد."
        )

        await query.message.reply_text("سفارش رد شد.")


app = Application.builder().token(TOKEN).build()

app.add_handler(CommandHandler("start", start))
app.add_handler(CallbackQueryHandler(button_handler))
app.add_handler(MessageHandler(filters.PHOTO, photo_handler))
app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, text_messages))

print("Bot is running...")
app.run_polling()
