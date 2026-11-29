
import telebot
import sqlite3
from datetime import datetime
from telebot import types

# =========================
# 1. SOZLAMALAR
# =========================

TOKEN = "9077630351:AAEY1oJ2gU4O8V7kw8b7WfocP-5jwlZrIjA"
ADMIN_ID = 8342113115

bot = telebot.TeleBot(TOKEN)

DB_NAME = "kinotop.db"
holatlar = {}


# =========================
# 2. MA'LUMOTLAR BAZASI
# =========================

def db():
    return sqlite3.connect(DB_NAME)


def bazani_tayyorla():
    con = db()
    cur = con.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY,
            username TEXT,
            first_name TEXT,
            created_at TEXT
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS kinolar (
            id INTEGER PRIMARY KEY,
            nom TEXT,
            yil TEXT,
            janr TEXT,
            tavsif TEXT,
            rasm TEXT,
            havola TEXT
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS sozlamalar (
            kalit TEXT PRIMARY KEY,
            qiymat TEXT
        )
    """)

    # Eski bazaga yangi ustunlarni qo'shish
    cur.execute("PRAGMA table_info(kinolar)")
    ustunlar = [ustun[1] for ustun in cur.fetchall()]

    if "video_chat_id" not in ustunlar:
        cur.execute("ALTER TABLE kinolar ADD COLUMN video_chat_id INTEGER")

    if "video_message_id" not in ustunlar:
        cur.execute("ALTER TABLE kinolar ADD COLUMN video_message_id INTEGER")

    con.commit()
    con.close()


bazani_tayyorla()


# =========================
# 3. YORDAMCHI FUNKSIYALAR
# =========================

def kanal_id_ol():
    con = db()
    cur = con.cursor()
    cur.execute(
        "SELECT qiymat FROM sozlamalar WHERE kalit='storage_channel_id'"
    )
    natija = cur.fetchone()
    con.close()

    if natija:
        return int(natija[0])

    return None


def kanal_id_saqlash(channel_id):
    con = db()
    cur = con.cursor()
    cur.execute("""
        INSERT OR REPLACE INTO sozlamalar (kalit, qiymat)
        VALUES ('storage_channel_id', ?)
    """, (str(channel_id),))
    con.commit()
    con.close()


def bosh_menu():
    markup = types.ReplyKeyboardMarkup(
        resize_keyboard=True
    )
    markup.row("🔍 Kino qidirish", "🎬 Kino katalogi")
    markup.row("👨‍💻 Admin panel")
    return markup


def admin_menu():
    markup = types.ReplyKeyboardMarkup(
        resize_keyboard=True
    )
    markup.row("➕ Kino qo'shish", "🗑 Kino o'chirish")
    markup.row("📊 Statistika", "📚 Kinolar ro'yxati")
    markup.row("⬅️ Bosh menyu")
    return markup


def foydalanuvchini_saqlash(message):
    con = db()
    cur = con.cursor()

    cur.execute("""
        INSERT OR IGNORE INTO users
        (user_id, username, first_name, created_at)
        VALUES (?, ?, ?, ?)
    """, (
        message.from_user.id,
        message.from_user.username or "",
        message.from_user.first_name or "",
        datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    ))

    con.commit()
    con.close()


def kino_yuborish(chat_id, kino_id):
    con = db()
    cur = con.cursor()

    cur.execute("""
        SELECT nom, yil, janr, tavsif,
               havola, video_chat_id, video_message_id
        FROM kinolar WHERE id=?
    """, (kino_id,))

    kino = cur.fetchone()
    con.close()

    if not kino:
        bot.send_message(chat_id, "❌ Bunday ID bilan kino topilmadi.")
        return

    nom, yil, janr, tavsif, havola, video_chat_id, video_message_id = kino

    matn = (
        f"🎬 **{nom}**\n\n"
        f"📅 Yili: {yil}\n"
        f"🎭 Janri: {janr}\n\n"
        f"📝 {tavsif}"
    )

    bot.send_message(chat_id, matn, parse_mode="Markdown")

    if video_chat_id and video_message_id:
        try:
            bot.copy_message(
                chat_id,
                int(video_chat_id),
                int(video_message_id)
            )
        except Exception as e:
            print("Video yuborish xatosi:", e)
            bot.send_message(
                chat_id,
                "Videoni yuborishda xatolik yuz berdi."
            )
    elif havola:
        bot.send_message(chat_id, "🔗 Ko'rish havolasi:\n" + havola)
    else:
        bot.send_message(chat_id, "Bu kinoga hali video qo'shilmagan.")


# =========================
# 4. KANALNI ANIQLASH
# =========================

@bot.channel_post_handler(content_types=["text", "video"])
def kanal_xabari(message):
    kanal_id_saqlash(message.chat.id)

    print("KANAL ID:", message.chat.id)
    print("XABAR ID:", message.message_id)

    try:
        bot.send_message(
            ADMIN_ID,
            "✅ Video ombor kanali aniqlandi!\n"
            f"KANAL ID: {message.chat.id}\n"
            "Endi kino qo'shishingiz mumkin."
        )
    except Exception:
        pass


# =========================
# 5. START
# =========================

@bot.message_handler(commands=["start"])
def start(message):
    foydalanuvchini_saqlash(message)
    holatlar.pop(message.from_user.id, None)

    bot.send_message(
        message.chat.id,
        "🎬 **KinoTop botiga xush kelibsiz!**\n\n"
        "Kino ID raqamini yuborib, kerakli kinoni topishingiz mumkin.",
        parse_mode="Markdown",
        reply_markup=bosh_menu()
    )


# =========================
# 6. ADMIN PANEL
# =========================

@bot.message_handler(func=lambda m: m.text == "👨‍💻 Admin panel")
def admin_panel(message):
    if message.from_user.id != ADMIN_ID:
        return

    bot.send_message(
        message.chat.id,
        "👨‍💻 Admin panel",
        reply_markup=admin_menu()
    )


@bot.message_handler(func=lambda m: m.text == "⬅️ Bosh menyu")
def boshga_qaytish(message):
    holatlar.pop(message.from_user.id, None)
    bot.send_message(
        message.chat.id,
        "Bosh menyu:",
        reply_markup=bosh_menu()
    )


# =========================
# 7. KINO QO'SHISH
# =========================

@bot.message_handler(func=lambda m: m.text == "➕ Kino qo'shish")
def kino_qoshish(message):
    if message.from_user.id != ADMIN_ID:
        return

    if not kanal_id_ol():
        bot.send_message(
            message.chat.id,
            "❌ Video ombor kanali hali aniqlanmadi.\n\n"
            "Botni kanalga administrator qiling va "
            "kanalga TEST xabarini yana bir marta yuboring."
        )
        return

    holatlar[message.from_user.id] = {
        "amal": "add",
        "qadam": "id"
    }

    bot.send_message(
        message.chat.id,
        "Kino uchun takrorlanmaydigan raqamli ID yuboring:"
    )


@bot.message_handler(content_types=["text", "video"])
def asosiy_handler(message):
    user_id = message.from_user.id
    chat_id = message.chat.id
    text = message.text.strip() if message.text else ""

    # Adminning kino qo'shish jarayoni
    if user_id in holatlar:
        holat = holatlar[user_id]

        if holat["amal"] == "add":
            qadam = holat["qadam"]

            if qadam == "id":
                if not text.isdigit():
                    bot.send_message(chat_id, "ID faqat raqamlardan iborat bo'lsin.")
                    return

                con = db()
                cur = con.cursor()
                cur.execute("SELECT id FROM kinolar WHERE id=?", (int(text),))
                mavjud = cur.fetchone()
                con.close()

                if mavjud:
                    bot.send_message(chat_id, "Bu ID band. Boshqa ID yuboring.")
                    return

                holat["id"] = int(text)
                holat["qadam"] = "nom"
                bot.send_message(chat_id, "Kino nomini yuboring:")
                return

            if qadam == "nom":
                holat["nom"] = text
                holat["qadam"] = "yil"
                bot.send_message(chat_id, "Kino yilini yuboring:")
                return

            if qadam == "yil":
                holat["yil"] = text
                holat["qadam"] = "janr"
                bot.send_message(chat_id, "Kino janrini yuboring:")
                return

            if qadam == "janr":
                holat["janr"] = text
                holat["qadam"] = "tavsif"
                bot.send_message(chat_id, "Kino haqida qisqacha ma'lumot yuboring:")
                return

            if qadam == "tavsif":
                holat["tavsif"] = text
                holat["qadam"] = "video"
                bot.send_message(
                    chat_id,
                    "🎥 Endi kinoning to'liq videosini yuboring.\n"
                    "Faqat o'zingizga tegishli yoki tarqatishga ruxsatingiz "
                    "bo'lgan videoni yuklang."
                )
                return

            if qadam == "video":
                if message.content_type != "video":
                    bot.send_message(chat_id, "Iltimos, video fayl yuboring.")
                    return

                storage_id = kanal_id_ol()

                if not storage_id:
                    bot.send_message(chat_id, "Video ombor kanali topilmadi.")
                    return

                try:
                    nusxa = bot.copy_message(
                        storage_id,
                        chat_id,
                        message.message_id
                    )

                    con = db()
                    cur = con.cursor()

                    cur.execute("""
                        INSERT INTO kinolar
                        (id, nom, yil, janr, tavsif, rasm, havola,
                         video_chat_id, video_message_id)
                        VALUES (?, ?, ?, ?, ?, '', '', ?, ?)
                    """, (
                        holat["id"],
                        holat["nom"],
                        holat["yil"],
                        holat["janr"],
                        holat["tavsif"],
                        storage_id,
                        nusxa.message_id
                    ))

                    con.commit()
                    con.close()

                    holatlar.pop(user_id, None)

                    bot.send_message(
                        chat_id,
                        "✅ Kino muvaffaqiyatli qo'shildi!\n\n"
                        f"🎬 Nomi: {holat['nom']}\n"
                        f"🔢 ID: {holat['id']}",
                        reply_markup=admin_menu()
                    )

                except Exception as e:
                    print("Kino qo'shish xatosi:", e)
                    bot.send_message(
                        chat_id,
                        "❌ Videoni kanalga saqlab bo'lmadi. "
                        "Botning kanal administrator huquqlarini tekshiring."
                    )
                return

    # Menyu tugmalari
    if text == "🔍 Kino qidirish":
        holatlar[user_id] = {"amal": "search"}
        bot.send_message(chat_id, "Kino ID raqamini yuboring:")
        return

    if text == "🎬 Kino katalogi":
        con = db()
        cur = con.cursor()
        cur.execute("SELECT id, nom, yil FROM kinolar ORDER BY id")
        kinolar = cur.fetchall()
        con.close()

        if not kinolar:
            bot.send_message(chat_id, "Hozircha katalog bo'sh.")
            return

        javob = "🎬 **KINO KATALOGI**\n\n"
        for kino in kinolar:
            javob += f"🔢 {kino[0]} — {kino[1]} ({kino[2]})\n"

        bot.send_message(chat_id, javob, parse_mode="Markdown")
        return

    if text == "🗑 Kino o'chirish":
        if user_id != ADMIN_ID:
            return
        holatlar[user_id] = {"amal": "delete"}
        bot.send_message(chat_id, "O'chiriladigan kino ID raqamini yuboring:")
        return

    if text == "📚 Kinolar ro'yxati":
        if user_id != ADMIN_ID:
            return

        con = db()
        cur = con.cursor()
        cur.execute("SELECT id, nom FROM kinolar ORDER BY id")
        kinolar = cur.fetchall()
        con.close()

        if not kinolar:
            bot.send_message(chat_id, "Kino mavjud emas.")
        else:
            javob = "📚 Kinolar:\n\n"
            for kino in kinolar:
                javob += f"{kino[0]} — {kino[1]}\n"
            bot.send_message(chat_id, javob)
        return

    if text == "📊 Statistika":
        if user_id != ADMIN_ID:
            return

        con = db()
        cur = con.cursor()

        cur.execute("SELECT COUNT(*) FROM users")
        users_soni = cur.fetchone()[0]

        cur.execute("SELECT COUNT(*) FROM kinolar")
        kino_soni = cur.fetchone()[0]

        con.close()

        bot.send_message(
            chat_id,
            f"📊 **STATISTIKA**\n\n"
            f"👥 Foydalanuvchilar: {users_soni}\n"
            f"🎬 Kinolar: {kino_soni}",
            parse_mode="Markdown"
        )
        return

    # Qidirish holati
    if user_id in holatlar:
        amal = holatlar[user_id]["amal"]

        if amal == "search":
            if not text.isdigit():
                bot.send_message(chat_id, "ID raqamini raqam bilan yuboring.")
                return

            holatlar.pop(user_id, None)
            kino_yuborish(chat_id, int(text))
            return

        if amal == "delete":
            if not text.isdigit():
                bot.send_message(chat_id, "ID raqamini raqam bilan yuboring.")
                return

            con = db()
            cur = con.cursor()
            cur.execute("DELETE FROM kinolar WHERE id=?", (int(text),))
            ochirildi = cur.rowcount
            con.commit()
            con.close()

            holatlar.pop(user_id, None)

            if ochirildi:
                bot.send_message(chat_id, "✅ Kino o'chirildi.", reply_markup=admin_menu())
            else:
                bot.send_message(chat_id, "Bunday ID topilmadi.")
            return

    # Raqam yuborilsa, kino ID deb qabul qilamiz
    if text.isdigit():
        kino_yuborish(chat_id, int(text))
        return

    if message.content_type == "video":
        bot.send_message(chat_id, "Videoni olish uchun avval kino ID raqamini yuboring.")
        return


# =========================
# 8. BOTNI ISHGA TUSHIRISH
# =========================

print("KinoTop bot ishga tushdi!")
print("Bot Telegram xabarlarini kutmoqda...")

bot.infinity_polling(
    skip_pending=True,
    allowed_updates=["message", "channel_post"]
)
