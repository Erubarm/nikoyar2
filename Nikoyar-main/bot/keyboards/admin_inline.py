from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

from db.models import Product, Promo, Request


def admin_menu_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🏍 Управление товарами", callback_data="adm:products")],
        [InlineKeyboardButton(text="🎁 Управление акциями", callback_data="adm:promos")],
        [InlineKeyboardButton(text="📢 Рассылка", callback_data="adm:broadcast")],
        [InlineKeyboardButton(text="📋 Заявки", callback_data="adm:requests")],
        [InlineKeyboardButton(text="📊 Статистика", callback_data="adm:stats")],
    ])


def back_to_admin_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="◀️ Админ-меню", callback_data="adm:menu")]
    ])


# ─── Товары ───────────────────────────────────────────────────────────────────

def products_admin_kb(products: list[Product]) -> InlineKeyboardMarkup:
    buttons = [
        [InlineKeyboardButton(text=f"✏️ {p.name}", callback_data=f"adm:product:{p.id}")]
        for p in products
    ]
    buttons.append([InlineKeyboardButton(text="➕ Добавить товар", callback_data="adm:product:add")])
    buttons.append([InlineKeyboardButton(text="◀️ Админ-меню", callback_data="adm:menu")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def product_admin_actions_kb(product_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="💰 Изменить цену", callback_data=f"adm:price:{product_id}")],
        [InlineKeyboardButton(text="🔄 Наличие", callback_data=f"adm:toggle:{product_id}")],
        [InlineKeyboardButton(text="🗑 Удалить", callback_data=f"adm:del_product:{product_id}")],
        [InlineKeyboardButton(text="◀️ Список товаров", callback_data="adm:products")],
    ])


def confirm_delete_product_kb(product_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✅ Да, удалить", callback_data=f"adm:confirm_del:{product_id}")],
        [InlineKeyboardButton(text="❌ Отмена", callback_data=f"adm:product:{product_id}")],
    ])


CATEGORIES = ["Мотоциклы", "Квадроциклы", "Снегоходы", "Гидроциклы", "Багги"]

def categories_admin_kb() -> InlineKeyboardMarkup:
    buttons = [
        [InlineKeyboardButton(text=cat, callback_data=f"adm:set_cat:{cat}")]
        for cat in CATEGORIES
    ]
    buttons.append([InlineKeyboardButton(text="❌ Отмена", callback_data="adm:menu")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


# ─── Акции ────────────────────────────────────────────────────────────────────

def promos_admin_kb(promos: list[Promo]) -> InlineKeyboardMarkup:
    buttons = []
    for p in promos:
        status = "✅" if p.is_active else "❌"
        buttons.append([InlineKeyboardButton(
            text=f"{status} {p.title}",
            callback_data=f"adm:promo:{p.id}"
        )])
    buttons.append([InlineKeyboardButton(text="➕ Добавить акцию", callback_data="adm:promo:add")])
    buttons.append([InlineKeyboardButton(text="◀️ Админ-меню", callback_data="adm:menu")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def promo_admin_actions_kb(promo_id: int, is_active: bool) -> InlineKeyboardMarkup:
    toggle_label = "❌ Деактивировать" if is_active else "✅ Активировать"
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=toggle_label, callback_data=f"adm:toggle_promo:{promo_id}")],
        [InlineKeyboardButton(text="🗑 Удалить", callback_data=f"adm:del_promo:{promo_id}")],
        [InlineKeyboardButton(text="◀️ Список акций", callback_data="adm:promos")],
    ])


# ─── Рассылка ─────────────────────────────────────────────────────────────────

def broadcast_confirm_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✅ Отправить", callback_data="adm:broadcast_send")],
        [InlineKeyboardButton(text="❌ Отмена", callback_data="adm:menu")],
    ])


def skip_photo_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="⏭ Без фото", callback_data="adm:broadcast_nophoto")],
        [InlineKeyboardButton(text="❌ Отмена", callback_data="adm:menu")],
    ])


# ─── Заявки ───────────────────────────────────────────────────────────────────

def requests_admin_kb(requests: list[Request], offset: int, total: int, limit: int = 5) -> InlineKeyboardMarkup:
    buttons = []
    nav = []
    if offset > 0:
        nav.append(InlineKeyboardButton(text="◀️", callback_data=f"adm:req_page:{offset - limit}"))
    if offset + limit < total:
        nav.append(InlineKeyboardButton(text="▶️", callback_data=f"adm:req_page:{offset + limit}"))
    if nav:
        buttons.append(nav)
    buttons.append([InlineKeyboardButton(text="◀️ Админ-меню", callback_data="adm:menu")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)
