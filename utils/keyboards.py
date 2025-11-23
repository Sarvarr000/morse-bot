from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from .json_db import get_required_channels, is_superadmin, is_admin


# --- Obuna Tekshiruvi Tugmalari ---

def required_sub_keyboard() -> InlineKeyboardMarkup:
    """Majburiy kanallarga obuna bo'lish uchun tugmalar yaratadi."""
    channels = get_required_channels()
    if not channels:
        return None

    keyboard = []
    for channel_id, data in channels.items():
        keyboard.append([InlineKeyboardButton(text=f"➕ {data['title']}", url=data['invite_link'])])

    keyboard.append([InlineKeyboardButton(text="✅ Obuna bo'ldim", callback_data="check_subscription")])
    return InlineKeyboardMarkup(inline_keyboard=keyboard)


# --- Admin Paneli Tugmalari ---

def get_admin_keyboard(user_id: int) -> InlineKeyboardMarkup:
    """Admin/Superadmin uchun panel tugmalarini yaratadi."""
    is_sa = is_superadmin(user_id)

    keyboard = [
        [InlineKeyboardButton(text="✉️ Broadcast", callback_data="admin_broadcast")],
        [InlineKeyboardButton(text="⭐ Majburiy Kanal Boshqaruvi", callback_data="admin_req_channels")],
    ]

    if is_sa:
        # Superadmin funksiyalari
        keyboard.extend([
            [InlineKeyboardButton(text="👤 Admin Qo'shish/O'chirish", callback_data="super_admin_manage")],
            [InlineKeyboardButton(text="⭐ Individual Xabar Yuborish", callback_data="super_admin_message")]
        ])

    return InlineKeyboardMarkup(inline_keyboard=keyboard)