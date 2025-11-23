from environs import Env
import os

env = Env()
# Agar .env fayli mavjud bo'lsa, uni yuklash
if os.path.exists(".env"):
    env.read_env()

# --- BOT ---
BOT_TOKEN = env.str("BOT_TOKEN")
# Superadmin ID ni environment variables dan yuklash
SUPERADMIN_ID = env.int("SUPERADMIN_ID")

# --- HOSTING ---
# Botni joylashtirmoqchi bo'lgan domen
BASE_WEBHOOK_URL = env.str("BASE_WEBHOOK_URL")

# Webhook kelib tushadigan ichki manzil (masalan, /webhook)
WEBHOOK_PATH = env.str("WEBHOOK_PATH", "/webhook")

# Aiogram serveri eshitadigan manzil va port
WEB_SERVER_HOST = env.str("WEB_SERVER_HOST", "0.0.0.0")
WEB_SERVER_PORT = env.int("WEB_SERVER_PORT", 8000)

# To'liq Webhook manzili (URL)
WEBHOOK_URL = BASE_WEBHOOK_URL + WEBHOOK_PATH