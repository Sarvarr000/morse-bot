from aiogram import BaseMiddleware
from aiogram.types import Message, CallbackQuery
from typing import Callable, Awaitable, Dict, Any
from aiogram import Bot
from utils.json_db import get_required_channels
from utils.keyboards import required_sub_keyboard


class CheckSubscriptionMiddleware(BaseMiddleware):
    """Har bir kelgan yangilanishdan oldin obuna tekshiruvini amalga oshiradi."""

    async def __call__(
            self,
            handler: Callable[[Message, Dict[str, Any]], Awaitable[Any]],
            event: Message | CallbackQuery,
            data: Dict[str, Any]
    ) -> Any:

        # Superadmin uchun tekshiruvni o'tkazib yuboramiz
        if event.from_user.id in get_required_channels():  # Superadmin ID
            return await handler(event, data)

        if event.from_user.id == 0:  # Anonim adminlar uchun (Group)
            return await handler(event, data)

        bot: Bot = data["bot"]
        user_id = event.from_user.id
        required_channels = get_required_channels()

        if not required_channels:
            # Majburiy kanallar yo'q bo'lsa, o'tkazib yuboramiz
            return await handler(event, data)

        # Barcha kanallarga obuna ekanligini tekshirish
        is_subscribed = True
        for channel_id in required_channels.keys():
            try:
                member = await bot.get_chat_member(chat_id=channel_id, user_id=user_id)
                if member.status not in ['creator', 'administrator', 'member']:
                    is_subscribed = False
                    break
            except Exception as e:
                # Kanal topilmasa yoki boshqa xato bo'lsa (Masalan bot kanalga qo'shilmagan)
                is_subscribed = False
                break

        if is_subscribed:
            # Obuna bo'lgan bo'lsa, keyingi handlerga o'tish
            return await handler(event, data)
        else:
            # Obuna bo'lmagan bo'lsa, ogohlantirish yuborish

            # Agar CallbackQuery bo'lsa, Alert chiqaramiz
            if isinstance(event, CallbackQuery):
                await event.answer("⚠️ Botdan foydalanish uchun majburiy kanallarga obuna bo'ling!", show_alert=True)
                return

                # Agar Message bo'lsa, obuna tugmalarini yuboramiz
            text = "⚠️ **Botdan foydalanish uchun quyidagi majburiy kanallarga obuna bo'lishingiz shart!**"
            await event.answer(
                text,
                reply_markup=required_sub_keyboard(),
                parse_mode="MARKDOWN"
            )
            return  # Handler ishlamaydi