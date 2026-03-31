import asyncio
import json

from aiogram import Router, F
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import Message, CallbackQuery

from config import ADMIN_IDS
from aiogram.exceptions import TelegramForbiddenError, TelegramBadRequest

from db.crud import (
    get_all_products, get_product, add_product, update_product, delete_product,
    get_all_promos, get_promo, add_promo, update_promo, delete_promo,
    get_all_requests, get_product as get_prod,
    get_users_count, get_subscribers_count, get_requests_count, get_subscribers,
    get_top_products, get_views_last_days, get_total_views, mark_user_blocked,
)
from db.database import async_session
from bot.keyboards.admin_inline import (
    admin_menu_kb, back_to_admin_kb,
    products_admin_kb, product_admin_actions_kb, confirm_delete_product_kb, categories_admin_kb,
    promos_admin_kb, promo_admin_actions_kb,
    broadcast_confirm_kb, skip_photo_kb,
    requests_admin_kb,
)
from bot.states.states import AddProductState, EditPriceState, AddPromoState, BroadcastState

router = Router()

REQUESTS_PER_PAGE = 5


def is_admin(user_id: int) -> bool:
    return user_id in ADMIN_IDS


async def safe_edit_text(message, text: str, reply_markup=None):
    """edit_text, но если сообщение — фото, удаляем его и отправляем новое."""
    try:
        await message.edit_text(text, reply_markup=reply_markup)
    except TelegramBadRequest:
        try:
            await message.delete()
        except Exception:
            pass
        await message.answer(text, reply_markup=reply_markup)


# ─── Вход в админ-панель ─────────────────────────────────────────────────────

@router.message(Command("admin"))
async def cmd_admin(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        await message.answer("⛔ У вас нет доступа к админ-панели.")
        return
    await state.clear()
    await message.answer("🔧 <b>Админ-панель</b>\n\nВыберите раздел:", reply_markup=admin_menu_kb())


@router.callback_query(F.data == "adm:menu")
async def cb_admin_menu(callback: CallbackQuery, state: FSMContext):
    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ Нет доступа", show_alert=True)
        return
    await state.clear()
    await callback.answer()
    await safe_edit_text(callback.message, "🔧 <b>Админ-панель</b>\n\nВыберите раздел:", reply_markup=admin_menu_kb())


# ─── Статистика ───────────────────────────────────────────────────────────────

@router.callback_query(F.data == "adm:stats")
async def cb_stats(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        return
    await callback.answer()
    async with async_session() as session:
        users = await get_users_count(session)
        subs = await get_subscribers_count(session)
        reqs = await get_requests_count(session)
        products = await get_all_products(session)
        total_views = await get_total_views(session)
        top_products = await get_top_products(session, limit=3)
        daily_views = await get_views_last_days(session, days=7)

    text = (
        "📊 <b>Статистика</b>\n\n"
        f"👤 Пользователей: <b>{users}</b>\n"
        f"🔔 Подписчиков: <b>{subs}</b>\n"
        f"📋 Заявок: <b>{reqs}</b>\n"
        f"🏍 Товаров в каталоге: <b>{len(products)}</b>\n"
        f"👁 Всего просмотров: <b>{total_views}</b>\n"
    )

    if top_products:
        text += "\n🔥 <b>Топ просматриваемых:</b>\n"
        for i, (name, views) in enumerate(top_products, 1):
            text += f"{i}. {name} — {views} просм.\n"

    if daily_views:
        text += "\n📅 <b>Просмотры за 7 дней:</b>\n"
        for day, views in daily_views:
            text += f"{day}: {views}\n"

    await callback.message.edit_text(text, reply_markup=back_to_admin_kb())


# ─── Заявки ───────────────────────────────────────────────────────────────────

@router.callback_query(F.data == "adm:requests")
async def cb_requests(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        return
    await callback.answer()
    await show_requests(callback, offset=0)


@router.callback_query(F.data.startswith("adm:req_page:"))
async def cb_requests_page(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        return
    await callback.answer()
    offset = int(callback.data.split(":")[-1])
    await show_requests(callback, offset=offset)


async def show_requests(callback: CallbackQuery, offset: int):
    async with async_session() as session:
        all_reqs = await get_all_requests(session)
        total = len(all_reqs)
        page = all_reqs[offset:offset + REQUESTS_PER_PAGE]
        product_names = {}
        for req in page:
            if req.product_id and req.product_id not in product_names:
                p = await get_prod(session, req.product_id)
                product_names[req.product_id] = p.name if p else "—"

    if not all_reqs:
        await callback.message.edit_text("📋 Заявок пока нет.", reply_markup=back_to_admin_kb())
        return

    text = f"📋 <b>Заявки</b> ({offset + 1}–{min(offset + REQUESTS_PER_PAGE, total)} из {total})\n\n"
    for req in page:
        product_name = product_names.get(req.product_id, "—")
        text += (
            f"#{req.id} | {req.created_at.strftime('%d.%m.%Y %H:%M')}\n"
            f"👤 {req.name} | 📞 {req.phone}\n"
            f"🏍 {product_name}\n\n"
        )

    await callback.message.edit_text(
        text,
        reply_markup=requests_admin_kb(page, offset, total, REQUESTS_PER_PAGE),
    )


# ─── Товары: список ───────────────────────────────────────────────────────────

@router.callback_query(F.data == "adm:products")
async def cb_products_list(callback: CallbackQuery, state: FSMContext):
    if not is_admin(callback.from_user.id):
        return
    await state.clear()
    await callback.answer()
    async with async_session() as session:
        products = await get_all_products(session)
    await callback.message.edit_text(
        "🏍 <b>Управление товарами</b>\n\nВыберите товар для редактирования или добавьте новый:",
        reply_markup=products_admin_kb(products),
    )


@router.callback_query(F.data.startswith("adm:product:") & ~F.data.contains("add"))
async def cb_product_detail(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        return
    product_id = int(callback.data.split(":")[-1])
    await callback.answer()
    async with async_session() as session:
        p = await get_product(session, product_id)
    if not p:
        await callback.message.edit_text("Товар не найден.", reply_markup=back_to_admin_kb())
        return
    price_str = f"{int(p.price):,}".replace(",", " ")
    availability = "✅ В наличии" if p.is_available else "🕐 Под заказ"
    await callback.message.edit_text(
        f"<b>{p.name}</b>\n"
        f"Категория: {p.category}\n"
        f"Цена: <b>{price_str} ₽</b>\n"
        f"Статус: {availability}",
        reply_markup=product_admin_actions_kb(product_id),
    )


# ─── Товары: добавление ───────────────────────────────────────────────────────

@router.callback_query(F.data == "adm:product:add")
async def cb_product_add(callback: CallbackQuery, state: FSMContext):
    if not is_admin(callback.from_user.id):
        return
    await callback.answer()
    await state.set_state(AddProductState.name)
    await callback.message.edit_text(
        "➕ <b>Добавление товара</b>\n\nШаг 1/6 — Введите название модели:",
        reply_markup=back_to_admin_kb(),
    )


@router.message(AddProductState.name)
async def add_product_name(message: Message, state: FSMContext):
    await state.update_data(name=message.text.strip())
    await state.set_state(AddProductState.category)
    await message.answer(
        "Шаг 2/6 — Выберите категорию:",
        reply_markup=categories_admin_kb(),
    )


@router.callback_query(F.data.startswith("adm:set_cat:"))
async def add_product_category(callback: CallbackQuery, state: FSMContext):
    category = callback.data.split(":")[-1]
    await state.update_data(category=category)
    await state.set_state(AddProductState.description)
    await callback.answer()
    await callback.message.edit_text(
        f"Категория: <b>{category}</b>\n\nШаг 3/6 — Введите описание товара:"
    )


@router.message(AddProductState.description)
async def add_product_description(message: Message, state: FSMContext):
    await state.update_data(description=message.text.strip())
    await state.set_state(AddProductState.specs)
    await message.answer(
        "Шаг 4/6 — Введите характеристики в формате:\n"
        "<code>Двигатель: 350 куб.см\nМощность: 20 л.с.\nКПП: 5 ступеней</code>\n\n"
        "Или отправьте <code>-</code> чтобы пропустить."
    )


@router.message(AddProductState.specs)
async def add_product_specs(message: Message, state: FSMContext):
    text = message.text.strip()
    if text == "-":
        await state.update_data(specs=None)
    else:
        specs_dict = {}
        for line in text.splitlines():
            if ":" in line:
                key, _, val = line.partition(":")
                specs_dict[key.strip()] = val.strip()
        await state.update_data(specs=json.dumps(specs_dict, ensure_ascii=False))
    await state.set_state(AddProductState.price)
    await message.answer("Шаг 5/6 — Введите цену в рублях (только число):")


@router.message(AddProductState.price)
async def add_product_price(message: Message, state: FSMContext):
    try:
        price = float(message.text.strip().replace(" ", ""))
    except ValueError:
        await message.answer("❌ Введите корректную цену (только цифры):")
        return
    await state.update_data(price=price)
    await state.set_state(AddProductState.photo)
    await message.answer(
        "Шаг 6/6 — Отправьте фото товара или <code>-</code> чтобы пропустить:"
    )


@router.message(AddProductState.photo)
async def add_product_photo(message: Message, state: FSMContext):
    data = await state.get_data()
    await state.clear()

    photo_id = None
    if message.photo:
        photo_id = message.photo[-1].file_id
    elif message.text and message.text.strip() == "-":
        photo_id = None
    else:
        await message.answer("❌ Отправьте фото или <code>-</code>:")
        await state.set_state(AddProductState.photo)
        return

    async with async_session() as session:
        product = await add_product(
            session,
            name=data["name"],
            category=data["category"],
            description=data.get("description"),
            specs=data.get("specs"),
            price=data["price"],
            photo_id=photo_id,
            is_available=True,
        )

    price_str = f"{int(product.price):,}".replace(",", " ")
    await message.answer(
        f"✅ Товар <b>{product.name}</b> добавлен!\n"
        f"Категория: {product.category}\n"
        f"Цена: {price_str} ₽",
        reply_markup=back_to_admin_kb(),
    )


# ─── Товары: изменение цены ───────────────────────────────────────────────────

@router.callback_query(F.data.startswith("adm:price:"))
async def cb_edit_price(callback: CallbackQuery, state: FSMContext):
    if not is_admin(callback.from_user.id):
        return
    product_id = int(callback.data.split(":")[-1])
    await state.update_data(product_id=product_id)
    await state.set_state(EditPriceState.waiting_price)
    await callback.answer()
    await callback.message.edit_text("💰 Введите новую цену в рублях:")


@router.message(EditPriceState.waiting_price)
async def process_new_price(message: Message, state: FSMContext):
    try:
        price = float(message.text.strip().replace(" ", ""))
    except ValueError:
        await message.answer("❌ Введите корректную цену (только цифры):")
        return
    data = await state.get_data()
    await state.clear()
    async with async_session() as session:
        await update_product(session, data["product_id"], price=price)
        p = await get_product(session, data["product_id"])
    price_str = f"{int(price):,}".replace(",", " ")
    await message.answer(
        f"✅ Цена на <b>{p.name}</b> обновлена: <b>{price_str} ₽</b>",
        reply_markup=back_to_admin_kb(),
    )


# ─── Товары: наличие ─────────────────────────────────────────────────────────

@router.callback_query(F.data.startswith("adm:toggle:"))
async def cb_toggle_availability(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        return
    product_id = int(callback.data.split(":")[-1])
    await callback.answer()
    async with async_session() as session:
        p = await get_product(session, product_id)
        new_status = not p.is_available
        await update_product(session, product_id, is_available=new_status)
    status_text = "✅ В наличии" if new_status else "🕐 Под заказ"
    await callback.message.edit_text(
        f"Статус товара <b>{p.name}</b> изменён: {status_text}",
        reply_markup=product_admin_actions_kb(product_id),
    )


# ─── Товары: удаление ─────────────────────────────────────────────────────────

@router.callback_query(F.data.startswith("adm:del_product:"))
async def cb_delete_product_confirm(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        return
    product_id = int(callback.data.split(":")[-1])
    await callback.answer()
    async with async_session() as session:
        p = await get_product(session, product_id)
    await callback.message.edit_text(
        f"🗑 Удалить товар <b>{p.name}</b>?\n\nЭто действие нельзя отменить.",
        reply_markup=confirm_delete_product_kb(product_id),
    )


@router.callback_query(F.data.startswith("adm:confirm_del:"))
async def cb_delete_product(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        return
    product_id = int(callback.data.split(":")[-1])
    await callback.answer()
    async with async_session() as session:
        p = await get_product(session, product_id)
        name = p.name if p else "Товар"
        await delete_product(session, product_id)
    await callback.message.edit_text(
        f"✅ Товар <b>{name}</b> удалён.",
        reply_markup=back_to_admin_kb(),
    )


# ─── Акции: список ───────────────────────────────────────────────────────────

@router.callback_query(F.data == "adm:promos")
async def cb_promos_list(callback: CallbackQuery, state: FSMContext):
    if not is_admin(callback.from_user.id):
        return
    await state.clear()
    await callback.answer()
    async with async_session() as session:
        promos = await get_all_promos(session)
    await callback.message.edit_text(
        "🎁 <b>Управление акциями</b>\n\nВыберите акцию или добавьте новую:",
        reply_markup=promos_admin_kb(promos),
    )


@router.callback_query(F.data.startswith("adm:promo:") & ~F.data.contains("add"))
async def cb_promo_detail(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        return
    promo_id = int(callback.data.split(":")[-1])
    await callback.answer()
    async with async_session() as session:
        p = await get_promo(session, promo_id)
    if not p:
        await callback.message.edit_text("Акция не найдена.", reply_markup=back_to_admin_kb())
        return
    status = "✅ Активна" if p.is_active else "❌ Неактивна"
    dates = ""
    if p.start_date and p.end_date:
        dates = f"\n📅 {p.start_date.strftime('%d.%m.%Y')} – {p.end_date.strftime('%d.%m.%Y')}"
    await callback.message.edit_text(
        f"<b>{p.title}</b>\n{status}{dates}\n\n{p.description or ''}",
        reply_markup=promo_admin_actions_kb(promo_id, p.is_active),
    )


# ─── Акции: добавление ────────────────────────────────────────────────────────

@router.callback_query(F.data == "adm:promo:add")
async def cb_promo_add(callback: CallbackQuery, state: FSMContext):
    if not is_admin(callback.from_user.id):
        return
    await callback.answer()
    await state.set_state(AddPromoState.title)
    await callback.message.edit_text(
        "➕ <b>Добавление акции</b>\n\nШаг 1/3 — Введите заголовок акции:",
        reply_markup=back_to_admin_kb(),
    )


@router.message(AddPromoState.title)
async def add_promo_title(message: Message, state: FSMContext):
    await state.update_data(title=message.text.strip())
    await state.set_state(AddPromoState.description)
    await message.answer("Шаг 2/3 — Введите описание акции:")


@router.message(AddPromoState.description)
async def add_promo_description(message: Message, state: FSMContext):
    await state.update_data(description=message.text.strip())
    await state.set_state(AddPromoState.dates)
    await message.answer(
        "Шаг 3/3 — Введите даты в формате:\n"
        "<code>01.03.2026-30.04.2026</code>\n\n"
        "Или отправьте <code>-</code> чтобы пропустить."
    )


@router.message(AddPromoState.dates)
async def add_promo_dates(message: Message, state: FSMContext):
    from datetime import datetime
    data = await state.get_data()
    await state.clear()

    start_date = end_date = None
    text = message.text.strip()
    if text != "-":
        try:
            parts = text.split("-")
            start_date = datetime.strptime(parts[0].strip(), "%d.%m.%Y")
            end_date = datetime.strptime(parts[1].strip(), "%d.%m.%Y")
        except (ValueError, IndexError):
            await message.answer("❌ Неверный формат дат. Попробуйте снова: <code>01.03.2026-30.04.2026</code>")
            await state.set_state(AddPromoState.dates)
            return

    async with async_session() as session:
        promo = await add_promo(
            session,
            title=data["title"],
            description=data.get("description"),
            start_date=start_date,
            end_date=end_date,
            is_active=True,
        )
    await message.answer(
        f"✅ Акция <b>{promo.title}</b> добавлена и активна!",
        reply_markup=back_to_admin_kb(),
    )


# ─── Акции: переключение статуса и удаление ───────────────────────────────────

@router.callback_query(F.data.startswith("adm:toggle_promo:"))
async def cb_toggle_promo(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        return
    promo_id = int(callback.data.split(":")[-1])
    await callback.answer()
    async with async_session() as session:
        p = await get_promo(session, promo_id)
        new_status = not p.is_active
        await update_promo(session, promo_id, is_active=new_status)
    status_text = "✅ активирована" if new_status else "❌ деактивирована"
    await callback.message.edit_text(
        f"Акция <b>{p.title}</b> {status_text}.",
        reply_markup=promo_admin_actions_kb(promo_id, new_status),
    )


@router.callback_query(F.data.startswith("adm:del_promo:"))
async def cb_delete_promo(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        return
    promo_id = int(callback.data.split(":")[-1])
    await callback.answer()
    async with async_session() as session:
        p = await get_promo(session, promo_id)
        name = p.title if p else "Акция"
        await delete_promo(session, promo_id)
    await callback.message.edit_text(
        f"✅ Акция <b>{name}</b> удалена.",
        reply_markup=back_to_admin_kb(),
    )


# ─── Рассылка ─────────────────────────────────────────────────────────────────

@router.callback_query(F.data == "adm:broadcast")
async def cb_broadcast(callback: CallbackQuery, state: FSMContext):
    if not is_admin(callback.from_user.id):
        return
    await callback.answer()
    await state.set_state(BroadcastState.waiting_text)
    await callback.message.edit_text(
        "📢 <b>Рассылка</b>\n\nВведите текст сообщения для рассылки:",
        reply_markup=back_to_admin_kb(),
    )


@router.message(BroadcastState.waiting_text)
async def broadcast_text(message: Message, state: FSMContext):
    await state.update_data(text=message.text.strip())
    await state.set_state(BroadcastState.waiting_photo)
    await message.answer(
        "📷 Отправьте фото для рассылки или нажмите «Без фото»:",
        reply_markup=skip_photo_kb(),
    )


@router.callback_query(F.data == "adm:broadcast_nophoto")
async def broadcast_nophoto(callback: CallbackQuery, state: FSMContext):
    await state.update_data(photo_id=None)
    await state.set_state(BroadcastState.confirm)
    await callback.answer()
    data = await state.get_data()
    await callback.message.edit_text(
        f"📢 <b>Превью рассылки:</b>\n\n{data['text']}\n\n"
        "Отправить всем подписчикам?",
        reply_markup=broadcast_confirm_kb(),
    )


@router.message(BroadcastState.waiting_photo)
async def broadcast_photo(message: Message, state: FSMContext):
    if not message.photo:
        await message.answer("❌ Отправьте фото или нажмите «Без фото»:", reply_markup=skip_photo_kb())
        return
    photo_id = message.photo[-1].file_id
    await state.update_data(photo_id=photo_id)
    await state.set_state(BroadcastState.confirm)
    data = await state.get_data()
    await message.answer_photo(
        photo=photo_id,
        caption=f"📢 <b>Превью рассылки:</b>\n\n{data['text']}\n\nОтправить всем подписчикам?",
        reply_markup=broadcast_confirm_kb(),
    )


@router.callback_query(F.data == "adm:broadcast_send")
async def broadcast_send(callback: CallbackQuery, state: FSMContext):
    if not is_admin(callback.from_user.id):
        return
    data = await state.get_data()
    await state.clear()
    await callback.answer()
    await safe_edit_text(callback.message, "📤 Рассылка запущена...")

    async with async_session() as session:
        subscribers = await get_subscribers(session)

    sent = 0
    errors = 0
    blocked = 0
    bot = callback.bot

    for user in subscribers:
        try:
            if data.get("photo_id"):
                await bot.send_photo(user.id, photo=data["photo_id"], caption=data["text"])
            else:
                await bot.send_message(user.id, data["text"])
            sent += 1
        except TelegramForbiddenError:
            blocked += 1
            async with async_session() as s:
                await mark_user_blocked(s, user.id)
        except Exception:
            errors += 1
        await asyncio.sleep(0.05)

    await callback.message.answer(
        f"✅ <b>Рассылка завершена</b>\n\n"
        f"📨 Отправлено: <b>{sent}</b>\n"
        f"🚫 Заблокировали бота: <b>{blocked}</b>\n"
        f"❌ Других ошибок: <b>{errors}</b>",
        reply_markup=back_to_admin_kb(),
    )
