import os
import telebot
import sqlite3
from datetime import datetime
from telebot import types

# =========================
# 1. SOZLAMALAR
# =========================

TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
if not TOKEN:
    raise RuntimeError("TELEGRAM_BOT_TOKEN FadeHost Environment’da sozlanmagan!")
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
