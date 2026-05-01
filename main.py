import telebot
import sqlite3
import os
from telebot import types
from fpdf import FPDF
from gtts import gTTS
from moviepy.editor import VideoFileClip

# --- SOZLAMALAR ---
# Tokeningizni quyidagi qo'shtirnoq ichiga yozing
TOKEN = "8296811364:AAFHv3rytEbHVGKJKkmIkTpvuJ16H5Ew0xA"
bot = telebot.TeleBot(TOKEN)

# --- MA'LUMOTLAR BAZASI ---
def init_db():
    conn = sqlite3.connect('foydalanuvchilar.db')
    cursor = conn.cursor()
    cursor.execute('''CREATE TABLE IF NOT EXISTS users 
                      (user_id INTEGER PRIMARY KEY, username TEXT)''')
    conn.commit()
    conn.close()

def save_user(user_id, username):
    conn = sqlite3.connect('foydalanuvchilar.db')
    cursor = conn.cursor()
    cursor.execute("INSERT OR IGNORE INTO users VALUES (?, ?)", (user_id, username))
    conn.commit()
    conn.close()

# --- ASOSIY MENYU ---
def main_menu():
    markup = types.ReplyKeyboardMarkup(row_width=2, resize_keyboard=True)
    markup.add(
        types.KeyboardButton("📄 CV yozish"),
        types.KeyboardButton("🧮 Tana hisoblash"),
        types.KeyboardButton("📈 Kurs"),
        types.KeyboardButton("🧾 Hisob"),
        types.KeyboardButton("🎤 Ovoz qilish"),
        types.KeyboardButton("🎥 Video aylantirish"),
        types.KeyboardButton("🛒 Ro‘yxat yozish")
    )
    return markup

@bot.message_handler(commands=['start'])
def start(message):
    save_user(message.from_user.id, message.from_user.username)
    bot.send_message(message.chat.id, "Bot tayyor! Kerakli bo'limni tanlang:", reply_markup=main_menu())

# --- DUMALOQ VIDEO (ROUND VIDEO) QISMI ---
@bot.message_handler(content_types=['video'])
def handle_video(message):
    status_msg = bot.send_message(message.chat.id, "Video dumaloq formatga o'tkazilmoqda... 🔄")
    input_path = f"in_{message.chat.id}.mp4"
    output_path = f"out_{message.chat.id}.mp4"

    try:
        # Videoni yuklab olish
        file_info = bot.get_file(message.video.file_id)
        downloaded_file = bot.download_file(file_info.file_path)
        with open(input_path, 'wb') as f:
            f.write(downloaded_file)

        # MoviePy orqali tahrirlash (Markazdan 1:1 formatda qirqish)
        clip = VideoFileClip(input_path)
        w, h = clip.size
        min_side = min(w, h)
        x1, y1 = (w - min_side) // 2, (h - min_side) // 2
        x2, y2 = x1 + min_side, y1 + min_side
        
        # Kvadrat qilib kesish va o'lchamni 480x480 ga keltirish
        new_clip = clip.crop(x1=x1, y1=y1, x2=x2, y2=y2).resize(height=480)
        # Telegram uchun video note formatida saqlash
        new_clip.write_videofile(output_path, codec="libx264", audio_codec="aac", fps=25, logger=None)
        
        # Video xabar ko'rinishida yuborish
        with open(output_path, 'rb') as v:
            bot.send_video_note(message.chat.id, v)
            
        clip.close()
        new_clip.close()
        bot.delete_message(message.chat.id, status_msg.message_id)

    except Exception as e:
        bot.send_message(message.chat.id, "Xato: Videoni qayta ishlab bo'lmadi.")
        print(f"Video xatosi: {e}")
    finally:
        if os.path.exists(input_path): os.remove(input_path)
        if os.path.exists(output_path): os.remove(output_path)

# --- MATNLI BUYRUQLAR ---
@bot.message_handler(func=lambda message: True)
def handle_text(message):
    msg = message.text

    if msg == "📄 CV yozish":
        bot.send_message(message.chat.id, "Ism, tajriba va ko'nikmalarni yozing:")
        bot.register_next_step_handler(message, lambda m: bot.send_message(m.chat.id, f"✅ CV qabul qilindi:\n\n{m.text}"))

    elif msg == "🧮 Tana hisoblash":
        bot.send_message(message.chat.id, "Vazningizni kiriting (kg):")
        bot.register_next_step_handler(message, get_weight)

    elif msg == "📈 Kurs":
        bot.send_message(message.chat.id, "📈 Valyuta kursi:\n$ 1 Dollar = 12,850 so'm")

    elif msg == "🧾 Hisob":
        bot.send_message(message.chat.id, "Hisob varaqasi uchun mahsulot va narxini yozing:")
        bot.register_next_step_handler(message, make_invoice)

    elif msg == "🎤 Ovoz qilish":
        bot.send_message(message.chat.id, "Ovozga aylantirish uchun matn yozing:")
        bot.register_next_step_handler(message, make_voice)

    elif msg == "🎥 Video aylantirish":
        bot.send_message(message.chat.id, "Menga video yuboring, uni dumaloq qilib beraman.")

    elif msg == "🛒 Ro‘yxat yozish":
        bot.send_message(message.chat.id, "Bozorlik ro'yxatini yozing (vergul bilan ajrating):")
        bot.register_next_step_handler(message, make_list)

# --- YORDAMCHI FUNKSIYALAR ---

# BMI hisoblash
def get_weight(message):
    try:
        w = float(message.text)
        bot.send_message(message.chat.id, "Bo'yingizni kiriting (masalan 1.75):")
        bot.register_next_step_handler(message, calc_bmi, w)
    except: bot.send_message(message.chat.id, "Faqat son yozing!")

def calc_bmi(message, w):
    try:
        h = float(message.text)
        res = w / (h*h)
        bot.send_message(message.chat.id, f"Sizning BMI ko'rsatkichi: {round(res, 2)}")
    except: bot.send_message(message.chat.id, "Xato!")

# PDF Hisob yaratish
def make_invoice(message):
    try:
        pdf = FPDF()
        pdf.add_page()
        pdf.set_font("Arial", size=14)
        pdf.cell(200, 10, txt="HISOB-FAKTURA", ln=1, align='C')
        pdf.ln(10)
        pdf.set_font("Arial", size=12)
        pdf.multi_cell(0, 10, txt=f"Xaridlaringiz: \n\n{message.text}")
        
        path = f"h_{message.chat.id}.pdf"
        pdf.output(path)
        with open(path, 'rb') as f:
            bot.send_document(message.chat.id, f, caption="Hisob-faktura tayyor!")
        os.remove(path)
    except Exception as e:
        bot.send_message(message.chat.id, "PDF yaratishda xato bo'ldi.")

# Ovozli xabar yaratish
def make_voice(message):
    try:
        tts = gTTS(text=message.text, lang='ru')
        path = f"v_{message.chat.id}.ogg"
        tts.save(path)
        with open(path, 'rb') as f:
            bot.send_voice(message.chat.id, f)
        os.remove(path)
    except: bot.send_message(message.chat.id, "Ovoz qilishda xato.")

# Bozorlik ro'yxati
def make_list(message):
    items = message.text.split(',')
    txt = "🛒 BOZORLIK RO'YXATI:\n"
    for i, item in enumerate(items, 1):
        txt += f"{i}. {item.strip().capitalize()}\n"
    bot.send_message(message.chat.id, txt)

if __name__ == '__main__':
    init_db()
    print("Bot yoqildi...")
    bot.infinity_polling()