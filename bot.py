import telebot
from telebot.types import *
import sqlite3
import os
from gtts import gTTS
import time

TOKEN = "8296811364:AAFHv3rytEbHVGKJKkmIkTpvuJ16H5Ew0xA"
ADMIN_ID = 123456789

bot = telebot.TeleBot(TOKEN)
bot.delete_webhook()

print("🤖 PRO BOT ISHLADI")

# ================= DB =================
conn = sqlite3.connect("bot.db", check_same_thread=False)
cur = conn.cursor()

cur.execute("""
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY,
    ref INTEGER DEFAULT 0,
    premium INTEGER DEFAULT 0
)
""")
conn.commit()

def add_user(uid):
    cur.execute("INSERT OR IGNORE INTO users (id) VALUES (?)", (uid,))
    conn.commit()

# ================= MENU =================
def menu():
    kb = ReplyKeyboardMarkup(resize_keyboard=True)
    kb.row("🎤 Voice", "🔵 Round")
    kb.row("🤖 AI", "💎 Premium")
    kb.row("🔗 Referral", "📊 Stats")
    return kb

# ================= START =================
@bot.message_handler(commands=['start'])
def start(m):
    add_user(m.chat.id)
    bot.send_message(m.chat.id, "👇 Menu:", reply_markup=menu())

# ================= MAIN HANDLER =================
@bot.message_handler(func=lambda m: True, content_types=['text', 'video'])
def handler(m):

    # 🎤 VOICE
    if m.text == "🎤 Voice":
        msg = bot.send_message(m.chat.id, "✍️ Matn yoz:", reply_markup=ReplyKeyboardRemove())
        bot.register_next_step_handler(msg, voice_worker)

    # 🔵 ROUND
    elif m.text == "🔵 Round":
        msg = bot.send_message(m.chat.id, "📹 Video yubor:", reply_markup=ReplyKeyboardRemove())
        bot.register_next_step_handler(msg, round_worker)

    # 🤖 AI
    elif m.text == "🤖 AI":
        msg = bot.send_message(m.chat.id, "🤖 Savol yoz:", reply_markup=ReplyKeyboardRemove())
        bot.register_next_step_handler(msg, ai_worker)

    # 💎 PREMIUM
    elif m.text == "💎 Premium":
        bot.send_message(m.chat.id, "💎 Premium admin orqali olinadi", reply_markup=menu())

    # 🔗 REF
    elif m.text == "🔗 Referral":
        link = f"https://t.me/{bot.get_me().username}?start={m.chat.id}"
        bot.send_message(m.chat.id, f"🔗 Referral link:\n{link}", reply_markup=menu())

    # 📊 STATS
    elif m.text == "📊 Stats":
        cur.execute("SELECT COUNT(*) FROM users")
        count = cur.fetchone()[0]
        bot.send_message(m.chat.id, f"👥 Users: {count}", reply_markup=menu())

    # AGAR USER VIDEO YUBORSA
    elif m.video:
        round_worker(m)

# ================= VOICE =================
def voice_worker(m):
    try:
        text = m.text
        file = f"{m.chat.id}.mp3"

        tts = gTTS(text=text, lang="ru")
        tts.save(file)

        bot.send_voice(m.chat.id, open(file, "rb"), reply_markup=menu())
        os.remove(file)

    except Exception as e:
        bot.send_message(m.chat.id, f"❌ Voice error: {e}", reply_markup=menu())

# ================= ROUND =================
def round_worker(m):
    try:
        if not m.video:
            bot.send_message(m.chat.id, "❌ Video yubor", reply_markup=menu())
            return

        file_info = bot.get_file(m.video.file_id)
        data = bot.download_file(file_info.file_path)

        with open("in.mp4", "wb") as f:
            f.write(data)

        os.system("ffmpeg -y -i in.mp4 -vf crop='min(iw,ih):min(iw,ih)' -c:v libx264 out.mp4")

        bot.send_video_note(m.chat.id, open("out.mp4", "rb"), reply_markup=menu())

        os.remove("in.mp4")
        os.remove("out.mp4")

    except Exception as e:
        bot.send_message(m.chat.id, f"❌ Video error: {e}", reply_markup=menu())

# ================= AI =================
def ai_worker(m):
    text = m.text.lower()

    if "salom" in text:
        bot.send_message(m.chat.id, "Salom 👋", reply_markup=menu())
    elif "qalesan" in text:
        bot.send_message(m.chat.id, "Yaxshiman 😎", reply_markup=menu())
    else:
        bot.send_message(m.chat.id, "🤖 Men oddiy AI man", reply_markup=menu())

# ================= ADMIN =================
@bot.message_handler(commands=['broadcast'])
def broadcast(m):
    if m.chat.id != ADMIN_ID:
        return

    msg = m.text.replace("/broadcast", "")

    cur.execute("SELECT id FROM users")
    for u in cur.fetchall():
        try:
            bot.send_message(u[0], msg)
        except:
            pass

    bot.send_message(m.chat.id, "📢 Yuborildi")

# ================= RUN =================
bot.infinity_polling(skip_pending=True)