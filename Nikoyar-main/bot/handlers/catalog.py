import json

from aiogram import Router, F
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from db.crud import (
    get_categories, get_products_by_category,
    get_product, search_products, get_active_promos, get_promo,
    add_request, get_user, add_product_view,
)
from db.database import async_session
from bot.keyboards.inline import (
    categories_kb, products_kb, products_paged_kb, product_kb,
    promos_kb, promo_kb, cancel_kb, search_results_kb, back_to_main_kb,
)
from bot.states.states import SearchState, RequestState

router = Router()

PRODUCTS_PER_PAGE = 5


# ─── Каталог ─────────────────────────────────────────────────────────────────

@router.callback_query(F.data == "catalog")
async def cb_catalog(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    await callback.answer()
    async with async_session() as session:
        categories = await get_categories(session)

    await callback.message.edit_text(
        "🏍 <b>Каталог техники</b>\n\nВыберите категорию:",
        reply_markup=categories_kb(categories),
    )


@router.callback_query(F.data.startswith("cat:"))
async def cb_category(callback: CallbackQuery):
    parts = callback.data.split(":")
    category = parts[1]
    offset = int(parts[2]) if len(parts) > 2 else 0
    await callback.answer()
    async with async_session() as session:
        products = await get_products_by_category(session, category)

    if not products:
        await callback.message.edit_text(
            f"В категории <b>{category}</b> пока нет товаров.",
            reply_markup=back_to_main_kb(),
        )
        return

    total = len(products)
    page = products[offset:offset + PRODUCTS_PER_PAGE]
    await callback.message.edit_text(
        f"<b>{category}</b>\n"
        f"<i>Показано {offset + 1}–{min(offset + PRODUCTS_PER_PAGE, total)} из {total}</i>\n\n"
        "Выберите модель:",
        reply_markup=products_paged_kb(page, category, offset, total),
    )


@router.callback_query(F.data.startswith("product:"))
async def cb_product(callback: CallbackQuery):
    product_id = int(callback.data.split(":")[1])
    await callback.answer()
    async with async_session() as session:
        product = await get_product(session, product_id)

    if not product:
        await callback.message.edit_text("Товар не найден.", reply_markup=back_to_main_kb())
        return

    async with async_session() as session:
        await add_product_view(session, product_id, callback.from_user.id)

    availability = "✅ В наличии" if product.is_available else "🕐 Под заказ"
    price_str = f"{int(product.price):,}".replace(",", " ")

    text = (
        f"<b>{product.name}</b>\n\n"
        f"📦 {availability}\n"
        f"💰 <b>{price_str} ₽</b>\n\n"
    )

    if product.description:
        text += f"{product.description}\n\n"

    if product.specs:
        try:
            specs = json.loads(product.specs)
            text += "📋 <b>Характеристики:</b>\n"
            for key, val in specs.items():
                text += f"• {key}: {val}\n"
        except (json.JSONDecodeError, TypeError):
            pass

    kb = product_kb(product.id, product.category)

    if product.photo_id:
        await callback.message.delete()
        await callback.message.answer_photo(photo=product.photo_id, caption=text, reply_markup=kb)
    else:
        await callback.message.edit_text(text, reply_markup=kb)


# ─── Поиск ───────────────────────────────────────────────────────────────────

@router.callback_query(F.data == "search")
async def cb_search(callback: CallbackQuery, state: FSMContext):
    await callback.answer()
    await state.set_state(SearchState.waiting_query)
    await callback.message.edit_text(
        "🔍 <b>Поиск по каталогу</b>\n\nВведите название модели:",
        reply_markup=cancel_kb(),
    )


@router.message(SearchState.waiting_query)
async def process_search(message: Message, state: FSMContext):
    query = message.text.strip()
    await state.clear()

    async with async_session() as session:
        products = await search_products(session, query)

    if not products:
        from bot.keyboards.inline import main_menu_kb
        await message.answer(
            f"По запросу «<b>{query}</b>» ничего не найдено.\n\nПопробуйте другой запрос.",
            reply_markup=main_menu_kb(),
        )
        return

    await message.answer(
        f"🔍 По запросу «<b>{query}</b>» найдено {len(products)} модел(ей):",
        reply_markup=search_results_kb(products),
    )


# ─── Акции ───────────────────────────────────────────────────────────────────

@router.callback_query(F.data == "promos")
async def cb_promos(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    await callback.answer()
    async with async_session() as session:
        promos = await get_active_promos(session)

    if not promos:
        await callback.message.edit_text(
            "🎁 Сейчас активных акций нет.\n\nПодпишитесь на рассылку, чтобы узнавать об акциях первыми!",
            reply_markup=back_to_main_kb(),
        )
        return

    await callback.message.edit_text(
        "🎁 <b>Текущие акции и спецпредложения</b>\n\nВыберите акцию:",
        reply_markup=promos_kb(promos),
    )


@router.callback_query(F.data.startswith("promo:"))
async def cb_promo(callback: CallbackQuery):
    promo_id = int(callback.data.split(":")[1])
    await callback.answer()
    async with async_session() as session:
        promo = await get_promo(session, promo_id)

    if not promo:
        await callback.message.edit_text("Акция не найдена.", reply_markup=back_to_main_kb())
        return

    text = f"🎁 <b>{promo.title}</b>\n\n"
    if promo.description:
        text += f"{promo.description}\n\n"
    if promo.start_date and promo.end_date:
        text += (
            f"📅 Действует: "
            f"{promo.start_date.strftime('%d.%m.%Y')} – {promo.end_date.strftime('%d.%m.%Y')}"
        )

    await callback.message.edit_text(text, reply_markup=promo_kb(promo_id))


# ─── Заявка ───────────────────────────────────────────────────────────────────

@router.callback_query(F.data.startswith("request:"))
async def cb_request_start(callback: CallbackQuery, state: FSMContext):
    product_id = int(callback.data.split(":")[1])
    await state.update_data(product_id=product_id)
    await state.set_state(RequestState.waiting_name)
    await callback.answer()
    await callback.message.answer(
        "📝 <b>Заявка на обратную связь</b>\n\nВведите ваше имя:",
        reply_markup=cancel_kb(),
    )


@router.message(RequestState.waiting_name)
async def process_request_name(message: Message, state: FSMContext):
    await state.update_data(name=message.text.strip())
    await state.set_state(RequestState.waiting_phone)
    await message.answer(
        "📞 Введите ваш номер телефона:",
        reply_markup=cancel_kb(),
    )


@router.message(RequestState.waiting_phone)
async def process_request_phone(message: Message, state: FSMContext):
    data = await state.get_data()
    await state.clear()

    phone = message.text.strip()
    name = data["name"]
    product_id = data.get("product_id")

    async with async_session() as session:
        req = await add_request(session, message.from_user.id, name, phone, product_id)
        product = await get_product(session, product_id) if product_id else None

    await message.answer(
        "✅ <b>Заявка принята!</b>\n\n"
        f"Имя: {name}\n"
        f"Телефон: {phone}\n\n"
        "Наш менеджер свяжется с вами в ближайшее время.\n"
        "Режим работы: Пн–Пт 09:00–19:00, Сб 10:00–17:00.",
        reply_markup=back_to_main_kb(),
    )

    # Уведомление администраторам
    from config import ADMIN_IDS
    product_info = f"\nТовар: <b>{product.name}</b>" if product else ""
    admin_text = (
        "📬 <b>Новая заявка!</b>\n\n"
        f"👤 Имя: {name}\n"
        f"📞 Телефон: {phone}\n"
        f"🆔 Telegram: @{message.from_user.username or '—'}"
        f"{product_info}"
    )
    bot = message.bot
    for admin_id in ADMIN_IDS:
        try:
            await bot.send_message(admin_id, admin_text)
        except Exception:
            pass
