import sqlite3
from telegram import Update, ReplyKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ConversationHandler,
    ContextTypes,
    filters,
)

TOKEN = "8796113164:AAELC63Fw8BMdeEoTwAANGPQJI0k201NOZg"

conn = sqlite3.connect("expenses.db", check_same_thread=False)
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS expenses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    amount REAL,
    category TEXT
)
""")

conn.commit()


AMOUNT, CATEGORY = range(2)
DELETE_ID = 2
FIND_CATEGORY = 3


UPDATE_ID = 4
UPDATE_AMOUNT = 5
UPDATE_CATEGORY = 6


menu = ReplyKeyboardMarkup(
    [
        ["➕ Add", "📊 List"],
        ["🗑 Delete", "🔍 Find"],
        ["✏️ Update"]
    ],
    resize_keyboard=True
)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "💰 Expense Tracker Bot",
        reply_markup=menu
    )

async def add_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Enter amount:")
    return AMOUNT


async def get_amount(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["amount"] = update.message.text
    await update.message.reply_text("Enter category:")
    return CATEGORY


async def get_category(update: Update, context: ContextTypes.DEFAULT_TYPE):
    amount = float(context.user_data["amount"])
    category = update.message.text

    cursor.execute(
        "INSERT INTO expenses (amount, category) VALUES (?, ?)",
        (amount, category)
    )

    conn.commit()

    await update.message.reply_text(
        "✅ Expense added!",
        reply_markup=menu
    )

    return ConversationHandler.END


async def list_expenses(update: Update, context: ContextTypes.DEFAULT_TYPE):
    cursor.execute("SELECT * FROM expenses")
    rows = cursor.fetchall()

    if not rows:
        await update.message.reply_text("No expenses found.")
        return

    text = "📊 Expenses:\n\n"

    total = 0

    for row in rows:
        text += f"ID {row[0]} | {row[1]} KZT | {row[2]}\n"
        total += row[1]

    text += f"\n💰 Total: {total} KZT"

    await update.message.reply_text(text)


async def delete_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Enter ID to delete:")
    return DELETE_ID


async def delete_expense(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        exp_id = int(update.message.text)

        cursor.execute(
            "DELETE FROM expenses WHERE id=?",
            (exp_id,)
        )

        conn.commit()

        cursor.execute("SELECT amount, category FROM expenses")
        rows = cursor.fetchall()

        cursor.execute("DROP TABLE expenses")

        cursor.execute("""
        CREATE TABLE expenses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            amount REAL,
            category TEXT
        )
        """)

        for row in rows:
            cursor.execute(
                "INSERT INTO expenses (amount, category) VALUES (?, ?)",
                (row[0], row[1])
            )

        conn.commit()

        await update.message.reply_text(
            "🗑 Expense deleted!",
            reply_markup=menu
        )

    except:
        await update.message.reply_text(
            "❌ Invalid ID",
            reply_markup=menu
        )

    return ConversationHandler.END


async def find_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Enter category:")
    return FIND_CATEGORY


async def find_expense(update: Update, context: ContextTypes.DEFAULT_TYPE):
    category = update.message.text

    cursor.execute(
        "SELECT * FROM expenses WHERE category LIKE ?",
        ('%' + category + '%',)
    )

    rows = cursor.fetchall()

    if not rows:
        await update.message.reply_text(
            "Nothing found.",
            reply_markup=menu
        )

        return ConversationHandler.END

    text = "🔍 Results:\n\n"

    for row in rows:
        text += f"ID {row[0]} | {row[1]} KZT | {row[2]}\n"

    await update.message.reply_text(
        text,
        reply_markup=menu
    )

    return ConversationHandler.END


async def update_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Enter ID to update:")
    return UPDATE_ID


async def update_id(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["update_id"] = int(update.message.text)

    await update.message.reply_text("Enter new amount:")
    return UPDATE_AMOUNT


async def update_amount(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["new_amount"] = float(update.message.text)

    await update.message.reply_text("Enter new category:")
    return UPDATE_CATEGORY


async def update_category(update: Update, context: ContextTypes.DEFAULT_TYPE):
    exp_id = context.user_data["update_id"]
    amount = context.user_data["new_amount"]
    category = update.message.text

    cursor.execute(
        """
        UPDATE expenses
        SET amount=?, category=?
        WHERE id=?
        """,
        (amount, category, exp_id)
    )

    conn.commit()

    await update.message.reply_text(
        "✏️ Expense updated!",
        reply_markup=menu
    )

    return ConversationHandler.END

async def router(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text

    if text == "➕ Add":
        return await add_start(update, context)

    elif text == "📊 List":
        await list_expenses(update, context)

    elif text == "🗑 Delete":
        return await delete_start(update, context)

    elif text == "🔍 Find":
        return await find_start(update, context)

    elif text == "✏️ Update":
        return await update_start(update, context)


def main():
    app = Application.builder().token(TOKEN).build()

    conv_handler = ConversationHandler(
        entry_points=[
            MessageHandler(filters.TEXT & ~filters.COMMAND, router)
        ],

        states={

            AMOUNT: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, get_amount)
            ],

            CATEGORY: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, get_category)
            ],

            DELETE_ID: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, delete_expense)
            ],

            FIND_CATEGORY: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, find_expense)
            ],

            UPDATE_ID: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, update_id)
            ],

            UPDATE_AMOUNT: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, update_amount)
            ],

            UPDATE_CATEGORY: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, update_category)
            ],
        },

        fallbacks=[]
    )

    app.add_handler(CommandHandler("start", start))
    app.add_handler(conv_handler)

    print("Bot is running...")
    app.run_polling()

if __name__ == "__main__":
    main()