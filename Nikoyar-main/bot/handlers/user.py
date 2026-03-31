from aiogram import Router, F
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import Message, CallbackQuery

from db.crud import get_or_create_user, get_user, set_subscription
from db.database import async_session
from bot.keyboards.inline import main_menu_kb, back_to_main_kb, subscribe_kb

router = Router()

ABOUT_TEXT = (
    "<b>ООО «Никояр»</b> — официальный дилерский центр мототехники в Твери.\n\n"
    "🏍 <b>Royal Enfield</b> — классические мотоциклы из Индии с вековой историей.\n"
    "🚙 <b>AODES</b> — квадроциклы, снегоходы, гидроциклы и багги.\n\n"
    "🔧 <b>Услуги:</b>\n"
    "• Продажа новой техники\n"
    "• Сервисное обслуживание\n"
    "• Подбор экипировки и аксессуаров\n"
    "• Оформление кредита\n\n"
    "🕐 <b>Режим работы:</b>\n"
    "Пн–Пт: 09:00–19:00\n"
    "Сб: 10:00–17:00\n"
    "Вс: выходной"
)

CONTACTS_TEXT = (
    "<b>📍 Адрес:</b>\n"
    "г. Тверь, ул. Оснабрюкская, 42\n\n"
    "<b>📞 Телефоны:</b>\n"
    "+7 (4822) 71-07-71\n"
    "+7 (930) 180-77-99\n\n"
    "<b>🌐 Сайт:</b> <a href=\"https://nikoyar.ru\">nikoyar.ru</a>"
)


@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext):
    await state.clear()
    async with async_session() as session:
        await get_or_create_user(
            session,
            tg_id=message.from_user.id,
            username=message.from_user.username,
            full_name=message.from_user.full_name,
        )

    await message.answer(
        "👋 Добро пожаловать в бот дилерского центра <b>Никояр</b>!\n\n"
        "Официальный дилер <b>AODES</b> и <b>Royal Enfield</b> в Твери.\n\n"
        "Выберите раздел:",
        reply_markup=main_menu_kb(),
    )


@router.callback_query(F.data == "main_menu")
async def cb_main_menu(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    await callback.answer()
    await callback.message.edit_text(
        "Выберите раздел:",
        reply_markup=main_menu_kb(),
    )


@router.callback_query(F.data == "about")
async def cb_about(callback: CallbackQuery):
    await callback.answer()
    await callback.message.edit_text(ABOUT_TEXT, reply_markup=back_to_main_kb())


@router.callback_query(F.data == "contacts")
async def cb_contacts(callback: CallbackQuery):
    await callback.answer()
    from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🗺 Открыть на карте", url="https://yandex.ru/maps/?text=Тверь+Оснабрюкская+42")],
        [InlineKeyboardButton(text="◀️ Главное меню", callback_data="main_menu")],
    ])
    await callback.message.edit_text(CONTACTS_TEXT, reply_markup=kb, disable_web_page_preview=True)


@router.callback_query(F.data == "subscribe")
async def cb_subscribe(callback: CallbackQuery):
    await callback.answer()
    async with async_session() as session:
        user = await get_user(session, callback.from_user.id)
        is_sub = user.is_subscribed if user else False

    status = "✅ Вы <b>подписаны</b> на рассылку." if is_sub else "❌ Вы <b>не подписаны</b> на рассылку."
    await callback.message.edit_text(
        f"🔔 <b>Рассылка уведомлений</b>\n\n{status}\n\n"
        "Подписчики получают уведомления о новых акциях, скидках и мероприятиях.",
        reply_markup=subscribe_kb(is_sub),
    )


@router.callback_query(F.data == "subscribe_confirm")
async def cb_subscribe_confirm(callback: CallbackQuery):
    await callback.answer("Вы подписались на рассылку ✅")
    async with async_session() as session:
        await set_subscription(session, callback.from_user.id, True)
    await callback.message.edit_text(
        "✅ Вы успешно <b>подписались</b> на рассылку!\n\n"
        "Будем присылать уведомления о новых акциях и скидках.",
        reply_markup=subscribe_kb(True),
    )


@router.callback_query(F.data == "unsubscribe")
async def cb_unsubscribe(callback: CallbackQuery):
    await callback.answer("Вы отписались от рассылки")
    async with async_session() as session:
        await set_subscription(session, callback.from_user.id, False)
    await callback.message.edit_text(
        "🔕 Вы <b>отписались</b> от рассылки.\n\n"
        "Вы всегда можете подписаться снова.",
        reply_markup=subscribe_kb(False),
    )
