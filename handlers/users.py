from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, InlineQuery, InlineQueryResultArticle, InputTextMessageContent
from aiogram.filters import Command
from aiogram.enums import ParseMode
from aiogram.utils.markdown import hbold, hcode

from utils.json_db import add_user, is_superadmin
from utils.morse_logic import text_to_morse, morse_to_text

# --- Router yaratish ---
user_router = Router()


async def forward_to_superadmin(bot, message: Message, media_type: str):
    """Superadminga foydalanuvchi xabarini forward qilish (4️⃣ Ichki mexanizmlar - 1)"""
    if is_superadmin(message.from_user.id):
        return

    user = message.from_user
    chat_info = f"{message.chat.title or 'Private Chat'}"

    caption_text = (
        f"**Yangi Xabar! (Forward)** 🧠🚀\n"
        f"👤 {hbold('ID')}: {hcode(user.id)}\n"
        f"📧 {hbold('Username')}: @{user.username or 'Yo\'q'}\n"
        f"📝 {hbold('Ism')}: {user.full_name}\n"
        f"💬 {hbold('Kelgan Chat')}: {chat_info}\n"
        f"📊 {hbold('Media Turi')}: {media_type}"
    )

    await bot.send_message(
        chat_id=123456789,  # <---!!! O'z Superadmin ID'ingizni kiriting !!!
        text=caption_text,
        parse_mode=ParseMode.HTML
    )
    # Asl xabarni copy qilish (rasm, video va boshqalar uchun)
    await message.copy_to(chat_id=123456789)  # <---!!! O'z Superadmin ID'ingizni kiriting !!!


@user_router.message(Command("start"))
async def handle_start(message: Message):
    """/start buyrug'i (1️⃣ Oddiy foydalanuvchi)"""
    add_user(
        user_id=message.from_user.id,
        username=message.from_user.username,
        first_name=message.from_user.full_name
    )

    await message.answer(
        f"👋 Salom, {hbold(message.from_user.full_name)}! Men Morse kodi tarjimon botiman.\n\n"
        f"Menga matn yuboring (Lotincha) yoki Morse kodini (. - /) yuboring. Men tarjima qilaman.\n\n"
        f"**Admin Panel:** /admin",
        parse_mode=ParseMode.HTML
    )


@user_router.callback_query(F.data == "check_subscription")
async def check_subscription_callback(callback: CallbackQuery):
    """Obuna tekshiruvidan so'ng 'Obuna bo'ldim' tugmasini bosish"""
    # Middleware buni avtomatik tekshiradi. Agar bu callback o'tgudek bo'lsa, demak user obuna bo'lgan.
    await callback.message.delete()
    await callback.message.answer(
        "🎉 **A'lo!** Siz barcha shartlarni bajardingiz. Endi botdan to'liq foydalanishingiz mumkin.",
        parse_mode="MARKDOWN")
    await callback.answer("Obuna tekshirildi.")


@user_router.message(F.text)
async def handle_text_messages(message: Message):
    """Barcha matn xabarlarini ushlaydi: Morse yoki Lotincha tarjima"""
    text = message.text.upper()

    # Matn turi (Matn ✉️)
    await forward_to_superadmin(message.bot, message, "Matn ✉️")

    # 1. Morse kodini tekshirish
    if all(c in ['.', '-', ' ', '/'] for c in text):
        translated_text = morse_to_text(text)
        response = (f"**Morsedan Lotinga:**\n{hcode(message.text)}\n\n"
                    f"**Natija:**\n{hcode(translated_text)}")
        await message.answer(response, parse_mode=ParseMode.HTML)

    # 2. Lotin matnni tekshirish
    elif any(c in MORSE_CODE_DICT for c in text):
        morse_code = text_to_morse(text)
        response = (f"**Lotincha Matndan Morse Kodiga:**\n{hcode(message.text)}\n\n"
                    f"**Natija:**\n{hcode(morse_code)}")
        await message.answer(response, parse_mode=ParseMode.HTML)

    # 3. Agar tarjima qilinmasa (maxsus belgi yoki boshqa)
    else:
        await message.answer("Kechirasiz, men faqat Lotincha harflarni va Morse kodini tarjima qila olaman.")


@user_router.message(F.content_type.in_({'photo', 'video', 'sticker', 'animation'}))
async def handle_media_messages(message: Message):
    """Media xabarlarni Superadminga forward qilish (3) Broadcast endi: ... hammasini yuborishni qo‘llab-quvvatlaydi"""

    media_icons = {
        'photo': "Rasm 🖼️",
        'video': "Video 📹",
        'sticker': "Sticker 🧊",
        'animation': "GIF 🎞️"
    }
    media_type = media_icons.get(message.content_type.value, "Media")

    await forward_to_superadmin(message.bot, message, media_type)


@user_router.inline_query()
async def handle_inline_query(inline_query: InlineQuery):
    """Inline mode@sizningbot nomi orqali yozilgan matnni real vaqt tarjima qiladi (4️⃣ Ichki mexanizmlar - 2)"""
    text = inline_query.query or "salom"

    # 1. Tarjima mantig'i
    if all(c in ['.', '-', ' ', '/'] for c in text.upper()):
        # Morsedan Lotincha
        result_text = morse_to_text(text)
        title = "Morsedan Lotinga tarjima"
        description = result_text
    else:
        # Lotincha Matndan Morsega
        result_text = text_to_morse(text)
        title = "Lotincha Matndan Morse Kodiga tarjima"
        description = result_text

    # 2. Inline Natijani shakllantirish
    results = [
        InlineQueryResultArticle(
            id="1",
            title=title,
            description=description,
            input_message_content=InputTextMessageContent(message_text=hcode(description), parse_mode=ParseMode.HTML)
        )
    ]

    await inline_query.answer(
        results,
        is_personal=True,
        cache_time=5
    )

    # 3. Superadminga inline query haqida xabar yuborish
    # Aiogram 3.x da inline query chat turini olish biroz qiyinroq.
    # Maxsus metodlar orqali amalga oshiriladi (bu qism soddalashtirilgan)

    # Superadminga yuborish mantig'i:
    # try:
    #     chat_type = inline_query.chat_type if inline_query.chat_type else "Noma'lum"
    # except:
    #     chat_type = "Noma'lum"

    admin_message = (
        f"**Inline Query Foydalanildi** 🧠🚀\n"
        f"👤 {hbold('Kimdan')}: {inline_query.from_user.full_name} ({inline_query.from_user.id})\n"
        # f"💬 {hbold('Chat Turi')}: {chat_type} \n" # aiogram 3.x da bu yechimni talab qiladi
        f"📝 {hbold('So\'rov')}: {inline_query.query}\n"
        f"➡️ {hbold('Natija')}: {result_text}"
    )

    await inline_query.bot.send_message(123456789, admin_message,
                                        parse_mode=ParseMode.HTML)  # <---!!! O'z Superadmin ID'ingizni kiriting !!!