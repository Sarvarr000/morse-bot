import asyncio
import logging
from aiogram import Bot, Dispatcher
from aiogram.enums import ParseMode
from aiogram.types import BotCommand
from aiogram.utils.callback_query import CallbackQueryMiddleware
from aiogram.client.default import DefaultBotProperties
from aiohttp import web

# Konfiguratsiyani yangi config faylidan import qilish
from config import BOT_TOKEN, WEBHOOK_URL, WEBHOOK_PATH, WEB_SERVER_HOST, WEB_SERVER_PORT, SUPERADMIN_ID
from utils.json_db import SUPERADMIN_ID  # Bu importni saqlang yoki almashtiring

# Router va Middlewarelar
from handlers.users import user_router
from handlers.admin_fsm import admin_router
from middlewares.check_sub import CheckSubscriptionMiddleware

# --- Logger sozlamalari ---
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(name)s - %(message)s')


async def set_bot_commands(bot: Bot):
    """Bot buyruqlarini o'rnatish"""
    commands = [
        BotCommand(command="start", description="Botni ishga tushirish"),
        BotCommand(command="admin", description="Admin panelga kirish")
    ]
    await bot.set_my_commands(commands)


async def on_startup(bot: Bot):
    """Bot ishga tushganda Webhookni o'rnatish"""
    logging.info(f"Webhook o'rnatilmoqda: {WEBHOOK_URL}")
    # Oldingi Webhookni o'chirish va yangisini o'rnatish
    await bot.set_webhook(url=WEBHOOK_URL, drop_pending_updates=True)


async def on_shutdown(bot: Bot):
    """Bot to'xtaganda Webhookni o'chirish"""
    logging.info("Webhook o'chirilmoqda...")
    await bot.delete_webhook()


# --- ASOSIY MAIN FUNKSIYASI ---

async def main():
    """Web server va Dispatcher ni ishga tushirish"""

    # DefaultBotProperties orqali ParseMode'ni o'rnatish
    bot = Bot(token=BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    dp = Dispatcher()

    # --- Middlewarelarni Ro'yxatdan O'tkazish ---
    dp.message.middleware(CheckSubscriptionMiddleware())
    dp.callback_query.middleware(CheckSubscriptionMiddleware())
    dp.inline_query.middleware(CheckSubscriptionMiddleware())
    dp.callback_query.middleware(CallbackQueryMiddleware(ignore_keys=["check_subscription"]))

    # --- Routerlarni Ulash ---
    dp.include_router(user_router)
    dp.include_router(admin_router)

    # --- Start va Shutdown Hooklar ---
    dp.startup.register(on_startup)
    dp.shutdown.register(on_shutdown)

    # --- AIOHTTP bilan Web Serverni Yaratish ---

    # Webhook handler'i: kelgan so'rovni dispatcherga uzatadi
    webhook_requests_handler = dp.web_app.as_view(path=WEBHOOK_PATH)

    # Aiohttp ilovasini yaratish
    app = web.Application()

    # Webhook yo'lini ilovaga qo'shish
    app.router.add_view(WEBHOOK_PATH, webhook_requests_handler)

    # Botni app'ga instance sifatida qo'shish (kerakli)
    app["bot"] = bot

    # Web serverni ishga tushirish
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, WEB_SERVER_HOST, WEB_SERVER_PORT)

    logging.info(f"Bot Web Serverda ishga tushmoqda: {WEB_SERVER_HOST}:{WEB_SERVER_PORT}")
    await site.start()

    # Web server ishlashi uchun cheksiz loop
    await asyncio.Event().wait()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logging.info("Bot to'xtatildi (Ctrl+C).")