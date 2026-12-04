#!/usr/bin/env python3
# Menampilkan CHAT_ID dari pesan terakhir yang dikirim ke bot kamu.
import requests

from config import BOT_TOKEN

if ":" not in BOT_TOKEN:
    raise SystemExit("Isi dulu BOT_TOKEN di config.py (nano config.py).")

r = requests.get(f"https://api.telegram.org/bot{BOT_TOKEN}/getUpdates", timeout=10)
data = r.json()
if not data.get("ok"):
    print("Token salah atau bot tidak ditemukan:", data)
elif not data["result"]:
    print("Belum ada pesan. Kirim /start ke bot kamu di Telegram, lalu jalankan lagi.")
else:
    for u in data["result"]:
        chat = u.get("message", {}).get("chat", {})
        if chat:
            print(f"Nama: {chat.get('first_name')} -> CHAT_ID = {chat['id']}")
