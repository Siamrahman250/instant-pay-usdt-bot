# Instant Pay USDT Bot - 10 channels join, $0.50 reward, BEP20 payout (manual)
# Token is NOT stored in this file. Set BOT_TOKEN as an environment variable.
# Channels: edit CHANNELS below with the 10 channel usernames / IDs.
# Bot must be Admin in all 10 channels to check membership.
import os, sqlite3, logging, threading, asyncio
from flask import Flask
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, MessageHandler, ContextTypes, filters

TOKEN = os.environ.get("BOT_TOKEN")
if not TOKEN:
    raise SystemExit("Set BOT_TOKEN environment variable first")

REWARD = 0.50
MAX_USERS = 180  # $90 reward + ~$9 fees = ~$99, inside $100 budget

# TODO: replace with your 10 channels, e.g. "@SiamOfficialsEarning02"
CHANNELS = [
    "@SiamOfficialsEarning02",
    "@justrefar",
    "@NGofficialbdairdrop",
    "@allearning36",
    "@IncomeTipss24",
    "@Airdropofficial420",
    "@CryyptoMaaster",
    "@Onlineoffical25",
    "@airdropgurujic",
    "@allincomewayBD",
]

DB = "claims.db"
logging.basicConfig(level=logging.INFO)

def init_db():
    c = sqlite3.connect(DB)
    c.execute("CREATE TABLE IF NOT EXISTS claims (user_id INTEGER PRIMARY KEY, username TEXT, wallet TEXT, status TEXT)")
    c.commit(); c.close()

def get_claim(user_id):
    c = sqlite3.connect(DB)
    r = c.execute("SELECT username, wallet, status FROM claims WHERE user_id=?", (user_id,)).fetchone()
    c.close(); return r

def save_claim(user_id, username, wallet, status="pending"):
    c = sqlite3.connect(DB)
    c.execute("INSERT OR REPLACE INTO claims VALUES (?,?,?,?)", (user_id, username, wallet, status))
    c.commit(); c.close()

def count_claims():
    c = sqlite3.connect(DB)
    n = c.execute("SELECT COUNT(*) FROM claims").fetchone()[0]
    c.close(); return n

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    buttons = [[InlineKeyboardButton(f"Join Channel {i+1}", url=f"https://t.me/{ch.lstrip('@')}")] for i, ch in enumerate(CHANNELS)]
    buttons.append([InlineKeyboardButton("✅ Check - Ami sobgula join korechi", callback_data="check")])
    text = (
        "👋 Assalamu Alaikum!\n\n"
        "💰 Instant Pay USDT Bot\n"
        "10 ta channel e join koro, peye jao $0.50 USDT (BEP20).\n\n"
        "1️⃣ Nicher 10 ta channel e Join koro\n"
        "2️⃣ Check button e click koro\n"
        "3️⃣ Tomar BEP20 wallet address dao\n\n"
        f"🎁 Reward: ${REWARD} USDT per user\n"
        f"👥 Limit: prothom {MAX_USERS} jon\n"
        f"✅ Claimed: {count_claims()}/{MAX_USERS}"
    )
    await update.message.reply_text(text, reply_markup=InlineKeyboardMarkup(buttons))

async def check(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    user = q.from_user
    if get_claim(user.id):
        await q.edit_message_text("Tumi already claim korecho. Ekbar e claim kora jabe.")
        return
    if count_claims() >= MAX_USERS:
        await q.edit_message_text("Sorry, limit sesh hoye geche. Porer giveaway er jonno wait koro.")
        return
    missing = []
    for ch in CHANNELS:
        try:
            m = await context.bot.get_chat_member(ch, user.id)
            if m.status in ("left", "kicked"):
                missing.append(ch)
        except Exception:
            missing.append(ch)
    if missing:
        await q.edit_message_text(f"Tumi ekhono {len(missing)} ta channel e join koroni:\n" + "\n".join(missing) + "\n\nSobgula te join kore abar Check dao.")
        return
    context.user_data["awaiting_wallet"] = True
    await q.edit_message_text("✅ Sob 10 ta channel e join kora hoyeche!\n\nEbar tomar BEP20 USDT wallet address ta pathao (Binance / Trust Wallet er address, 0x diye shuru).")

async def wallet_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.user_data.get("awaiting_wallet"):
        return
    addr = update.message.text.strip()
    if not (addr.startswith("0x") and len(addr) == 42):
        await update.message.reply_text("Address ta thik mone hocche na. BEP20 address 0x diye shuru hoy, 42 character hoy. Abar dao.")
        return
    user = update.message.from_user
    save_claim(user.id, user.username or "", addr, "pending")
    context.user_data["awaiting_wallet"] = False
    await update.message.reply_text(
        f"✅ Claim hoyeche!\n\n💰 Reward: ${REWARD} USDT (BEP20)\n📍 Wallet: {addr}\n\nAdmin check kore payment pathabe. Payment er por status janano hobe."
    )

async def stats(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(f"Total claims: {count_claims()}/{MAX_USERS}\nReward per user: ${REWARD}\nBudget used: ${count_claims()*REWARD:.2f}")

web = Flask(__name__)
@web.route("/")
def home():
    return "Bot is running"

def run_web():
    port = int(os.environ.get("PORT", 10000))
    web.run(host="0.0.0.0", port=port)

def main():
    threading.Thread(target=run_web, daemon=True).start()
    init_db()
    try:
        asyncio.get_event_loop()
    except RuntimeError:
        asyncio.set_event_loop(asyncio.new_event_loop())
    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("stats", stats))
    app.add_handler(CallbackQueryHandler(check, pattern="^check$"))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, wallet_handler))
    app.run_polling()

if __name__ == "__main__":
    main()
