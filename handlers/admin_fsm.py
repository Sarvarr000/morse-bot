import asyncio
from aiogram import Router, F, Bot
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import Message, CallbackQuery
from aiogram.enums import ParseMode
from aiogram.utils.markdown import hbold, hcode

from utils.json_db import load_db, save_db, is_admin, is_superadmin, get_user_ids
from utils.keyboards import get_admin_keyboard


# --- FSM State Guruhlari ---

class AdminStates(StatesGroup):
    """Admin buyruqlari uchun FSM holatlari"""

    # Broadcast (3-bosqich)
    waiting_for_broadcast_content = State()

    # Majburiy Kanal Qo'shish (2-bosqich)
    waiting_for_channel_id = State()

    # Admin Boshqaruvi (Superadmin)
    waiting_for_new_admin_id = State()
    waiting_for_rm_admin_id = State()

    # Individual Xabar Yuborish (Superadmin - 2-bosqich)
    waiting_for_target_user_id = State()
    waiting_for_individual_message = State()


# --- Router va Filtr Sozlamalari ---

admin_router = Router()
# Faqat bot adminlari uchun ruxsat berish
admin_router.message.filter(lambda msg: is_admin(msg.from_user.id))
admin_router.callback_query.filter(lambda cb: is_admin(cb.from_user.id))


# --- 1. Admin Panelga Kirish ---

@admin_router.message(Command("admin"))
async def show_admin_panel(message: Message, state: FSMContext):
    """/admin buyrug'ini qabul qilish va Admin panelini ko'rsatish."""

    # Oldingi FSM holatini tozalash
    await state.clear()

    user_id = message.from_user.id
    db = load_db()
    total_users = len(db['users'])

    role = "👑 Superadmin" if is_superadmin(user_id) else "💼 Admin"

    text = (
        f"{role} Paneliga xush kelibsiz! 👋\n\n"
        f"📊 Statistika:\n"
        f"   - Jami foydalanuvchilar: **{total_users} ta**\n\n"
        f"Iltimos, kerakli funksiyani tanlang:"
    )

    await message.answer(
        text,
        reply_markup=get_admin_keyboard(user_id),
        parse_mode=ParseMode.MARKDOWN
    )


# --- 2. Broadcast Funksiyasi (3️⃣ Broadcast endi: Matn, Rasm, Sticker, GIF, Video — hammasini yuborishni qo‘llab-quvvatlaydi) ---

@admin_router.callback_query(F.data == "admin_broadcast")
async def start_broadcast_callback(callback: CallbackQuery, state: FSMContext):
    """Broadcast jarayonini boshlash uchun callback."""
    await callback.answer()

    await callback.message.edit_text(
        "✉️ **Broadcastni boshlash.**\n\n"
        "Iltimos, barcha foydalanuvchilarga yubormoqchi bo'lgan **matn, rasm, video, sticker yoki GIF ni** yuboring. \n\n"
        "*(Jarayonni bekor qilish uchun /admin buyrug'ini yuboring)*",
        parse_mode=ParseMode.MARKDOWN
    )

    # FSM holatini o'rnatish
    await state.set_state(AdminStates.waiting_for_broadcast_content)


@admin_router.message(AdminStates.waiting_for_broadcast_content)
async def process_broadcast_content(message: Message, state: FSMContext, bot: Bot):
    """Yuborilgan xabarni olib, barcha foydalanuvchilarga tarqatish."""
    await state.clear()  # FSM holatini darhol tozalaymiz

    user_ids = get_user_ids()
    sent_count = 0
    fail_count = 0

    status_msg = await message.answer("🔄 **Broadcast boshlandi!** Iltimos, yakunlanishini kuting...")

    for user_id in user_ids:
        try:
            # copy_to metodi barcha media turlarini (matn, rasm, video, sticker, gif) qo'llab-quvvatlaydi
            await message.copy_to(chat_id=user_id)
            sent_count += 1
        except Exception as e:
            # Agar foydalanuvchi botni bloklagan bo'lsa, xato yuz beradi
            fail_count += 1

        # 📨 Xabarlarni Yuborishda Xavfsizlik: Telegram API cheklovlaridan qochish uchun pauza
        await asyncio.sleep(0.05)  # 20 ta xabar / soniya tezlikda ishlash

    # Natijani Admin Panelga yuborish
    result_text = (
        f"✅ **Broadcast Yakunlandi!**\n\n"
        f"🟢 Muvaffaqiyatli yuborildi: **{sent_count} ta**\n"
        f"🔴 Xato (Bloklangan): **{fail_count} ta**"
    )

    await status_msg.edit_text(result_text, parse_mode=ParseMode.MARKDOWN)


# --- 3. Majburiy Kanal Boshqaruvi (Superadmin Funksiyasi) ---

@admin_router.callback_query(F.data == "admin_req_channels")
async def req_channel_menu(callback: CallbackQuery):
    """Majburiy kanallar menyusini ko'rsatish."""
    await callback.answer()
    db = load_db()
    channels = db.get('required_channels', {})

    channel_list = "\n".join([
        f"{hcode(cid)}: {data['title']} ({data['invite_link']})"
        for cid, data in channels.items()
    ]) or "Majburiy kanallar topilmadi."

    text = (
        f"⭐ **Majburiy Kanal Boshqaruvi**\n\n"
        f"**Mavjud Kanallar:**\n"
        f"{channel_list}\n\n"
        f"Quyidagi buyruqlar orqali boshqaruvni amalga oshiring:\n"
        f"/req_add - Yangi majburiy kanal qo'shish\n"
        f"/req_rm - Majburiy kanalni olib tashlash"
    )
    await callback.message.edit_text(text, parse_mode=ParseMode.HTML)


@admin_router.message(Command("req_add"))
async def req_add_start(message: Message, state: FSMContext):
    """Majburiy kanal qo'shish jarayonini boshlash."""
    await message.answer(
        "➕ **Yangi majburiy kanal qo'shish:**\n\n"
        "Iltimos, kanalning **ID raqamini** yuboring. (Namuna: `-1001234567890`).\n"
        "**ESLATMA:** Bot kanalga admin sifatida qo'shilgan bo'lishi kerak!"
    )
    await state.set_state(AdminStates.waiting_for_channel_id)


@admin_router.message(AdminStates.waiting_for_channel_id)
async def process_channel_id(message: Message, state: FSMContext, bot: Bot):
    """Kanal ID'sini qabul qilib, uni bazaga qo'shish."""

    try:
        channel_id = int(message.text.strip())

        # Kanal haqida ma'lumot olish (Bot u kanalda admin bo'lishi kerak)
        chat = await bot.get_chat(channel_id)

        # Kanal ma'lumotlarini tekshirish
        title = chat.title
        invite_link = chat.invite_link or f"https://t.me/{chat.username}" if chat.username else "Link topilmadi"

        # Bazaga qo'shish
        db = load_db()
        db['required_channels'][str(channel_id)] = {
            "title": title,
            "invite_link": invite_link
        }
        save_db(db)

        await message.answer(
            f"✅ **Kanal muvaffaqiyatli qo'shildi!**\n"
            f"Kanal: {hbold(title)}\n"
            f"ID: {hcode(channel_id)}\n",
            parse_mode=ParseMode.HTML
        )
        await state.clear()
    except ValueError:
        await message.answer("Xato! ID raqamni to'g'ri formatda yuboring (Masalan: `-1001234567890`).")
    except Exception as e:
        await message.answer(f"Xato yuz berdi: Bot bu kanalga admin emas yoki kanal topilmadi. ({e})")


@admin_router.message(Command("req_rm"))
async def req_rm_start(message: Message):
    """Majburiy kanalni olib tashlash."""
    db = load_db()
    channels = db.get('required_channels', {})

    if not channels:
        return await message.answer("❌ Hech qanday majburiy kanal topilmadi.")

    for channel_id in list(channels.keys()):
        db['required_channels'].pop(channel_id)

    save_db(db)
    await message.answer("🗑️ **Barcha majburiy kanallar olib tashlandi.**")


# --- 4. Superadmin Funksiyalari (Admin/Individual Xabar boshqaruvi) ---

@admin_router.callback_query(F.data == "super_admin_manage",
                             lambda cb: is_superadmin(cb.from_user.id))
async def super_admin_manage_menu(callback: CallbackQuery):
    """Admin qo'shish/o'chirish menyusi (Faqat Superadmin)"""
    await callback.answer()
    db = load_db()
    admins = db.get('admins', [])

    admin_list = "\n".join([f"ID: {hcode(aid)}" for aid in admins])

    text = (
        f"👤 **Admin Boshqaruvi** (Faqat Superadmin)\n\n"
        f"**Mavjud Admin ID'lar:**\n"
        f"{admin_list}\n\n"
        f"Buyruqlar:\n"
        f"/add_admin - Yangi admin qo'shish\n"
        f"/rm_admin - Adminni o'chirish"
    )
    await callback.message.edit_text(text, parse_mode=ParseMode.HTML)


@admin_router.message(Command("add_admin"), lambda msg: is_superadmin(msg.from_user.id))
async def add_admin_start(message: Message, state: FSMContext):
    """Yangi admin qo'shishni boshlash."""
    await message.answer(
        "➕ **Admin qo'shish:**\nIltimos, qo'shmoqchi bo'lgan foydalanuvchining **ID raqamini** yuboring.")
    await state.set_state(AdminStates.waiting_for_new_admin_id)


@admin_router.message(AdminStates.waiting_for_new_admin_id, lambda msg: is_superadmin(msg.from_user.id))
async def process_add_admin(message: Message, state: FSMContext):
    """Admin ID'sini qabul qilib, uni bazaga qo'shish."""
    try:
        new_admin_id = int(message.text.strip())
        db = load_db()

        if new_admin_id not in db['admins']:
            db['admins'].append(new_admin_id)
            save_db(db)
            await message.answer(f"✅ **ID: {new_admin_id}** muvaffaqiyatli adminlar ro'yxatiga qo'shildi.")
        else:
            await message.answer(f"⚠️ **ID: {new_admin_id}** allaqachon admin.")

        await state.clear()
    except ValueError:
        await message.answer("Xato! Iltimos, faqat ID raqamini yuboring.")


@admin_router.message(Command("rm_admin"), lambda msg: is_superadmin(msg.from_user.id))
async def rm_admin_start(message: Message, state: FSMContext):
    """Adminni olib tashlashni boshlash."""
    await message.answer("🗑️ **Adminni o'chirish:**\nIltimos, o'chirmoqchi bo'lgan adminning **ID raqamini** yuboring.")
    await state.set_state(AdminStates.waiting_for_rm_admin_id)


@admin_router.message(AdminStates.waiting_for_rm_admin_id, lambda msg: is_superadmin(msg.from_user.id))
async def process_rm_admin(message: Message, state: FSMContext):
    """Admin ID'sini qabul qilib, uni bazadan o'chirish."""
    try:
        admin_to_remove = int(message.text.strip())
        db = load_db()

        if admin_to_remove == db['admins'][0]:  # SUPERADMIN_ID doimo ro'yxatda birinchi bo'lishi kerak
            return await message.answer("❌ **Superadminni o'chirish mumkin emas!**")

        if admin_to_remove in db['admins']:
            db['admins'].remove(admin_to_remove)
            save_db(db)
            await message.answer(f"✅ **ID: {admin_to_remove}** muvaffaqiyatli adminlar ro'yxatidan olib tashlandi.")
        else:
            await message.answer(f"⚠️ **ID: {admin_to_remove}** adminlar ro'yxatida topilmadi.")

        await state.clear()
    except ValueError:
        await message.answer("Xato! Iltimos, faqat ID raqamini yuboring.")


# --- 5. Individual Xabar Yuborish (Superadmin) ---

@admin_router.callback_query(F.data == "super_admin_message",
                             lambda cb: is_superadmin(cb.from_user.id))
async def start_individual_message(callback: CallbackQuery, state: FSMContext):
    """Individual xabar yuborish jarayonini boshlash."""
    await callback.answer()
    await callback.message.edit_text(
        "⭐ **Individual Xabar Yuborish:**\n\n"
        "Iltimos, xabar yubormoqchi bo'lgan foydalanuvchining **ID raqamini** yuboring."
    )
    await state.set_state(AdminStates.waiting_for_target_user_id)


@admin_router.message(AdminStates.waiting_for_target_user_id, lambda msg: is_superadmin(msg.from_user.id))
async def process_target_user_id(message: Message, state: FSMContext):
    """Qabul qiluvchi ID'sini saqlash va xabar kontentini kutish."""
    try:
        target_id = int(message.text.strip())
        await state.update_data(target_user_id=target_id)

        await message.answer(
            f"✅ **ID: {target_id}** belgilandi.\n"
            f"Endi iltimos, ushbu foydalanuvchiga yubormoqchi bo'lgan **matnni yoki mediani** yuboring."
        )
        await state.set_state(AdminStates.waiting_for_individual_message)
    except ValueError:
        await message.answer("Xato! Iltimos, faqat ID raqamini yuboring.")


@admin_router.message(AdminStates.waiting_for_individual_message, lambda msg: is_superadmin(msg.from_user.id))
async def send_individual_message(message: Message, state: FSMContext):
    """Belgilangan foydalanuvchiga xabarni yuborish."""
    data = await state.get_data()
    target_id = data.get("target_user_id")

    if not target_id:
        await message.answer("Xato! Qabul qiluvchi ID belgilanmagan. Iltimos, jarayonni qaytadan boshlang.")
        await state.clear()
        return

    await state.clear()

    try:
        # Xabarni yuborish (copy_to orqali barcha media turlari qo'llab-quvvatlanadi)
        await message.copy_to(chat_id=target_id)

        await message.answer(f"✅ **Xabar ID: {target_id}** ga muvaffaqiyatli yuborildi.")
    except Exception as e:
        await message.answer(
            f"❌ Xabar yuborishda xato yuz berdi (ID: {target_id}): `{e}`. Ehtimol, foydalanuvchi botni bloklagan.",
            parse_mode=ParseMode.MARKDOWN)

# --- Yakunlash: `main.py` fayliga admin_router ni ulash kerak. ---