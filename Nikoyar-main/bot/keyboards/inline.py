from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

from db.models import Product, Promo


def main_menu_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🏍 Каталог", callback_data="catalog")],
        [InlineKeyboardButton(text="🔍 Поиск", callback_data="search")],
        [InlineKeyboardButton(text="🎁 Акции", callback_data="promos")],
        [InlineKeyboardButton(text="ℹ️ О компании", callback_data="about")],
        [InlineKeyboardButton(text="📞 Контакты", callback_data="contacts")],
        [InlineKeyboardButton(text="🔔 Подписка на рассылку", callback_data="subscribe")],
    ])


def back_to_main_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="◀️ Главное меню", callback_data="main_menu")]
    ])


def categories_kb(categories: list[str]) -> InlineKeyboardMarkup:
    ICONS = {
        "Мотоциклы": "🏍",
        "Квадроциклы": "🚙",
        "Снегоходы": "❄️",
        "Гидроциклы": "🚤",
        "Багги": "🏎",
    }
    buttons = [
        [InlineKeyboardButton(
            text=f"{ICONS.get(cat, '▪️')} {cat}",
            callback_data=f"cat:{cat}"
        )]
        for cat in categories
    ]
    buttons.append([InlineKeyboardButton(text="◀️ Главное меню", callback_data="main_menu")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def products_paged_kb(products: list[Product], category: str, offset: int, total: int, per_page: int = 5) -> InlineKeyboardMarkup:
    buttons = [
        [InlineKeyboardButton(
            text=f"{p.name} — {int(p.price):,} ₽".replace(",", " "),
            callback_data=f"product:{p.id}"
        )]
        for p in products
    ]
    nav = []
    if offset > 0:
        nav.append(InlineKeyboardButton(text="◀️", callback_data=f"cat:{category}:{offset - per_page}"))
    if offset + per_page < total:
        nav.append(InlineKeyboardButton(text="▶️", callback_data=f"cat:{category}:{offset + per_page}"))
    if nav:
        buttons.append(nav)
    buttons.append([InlineKeyboardButton(text="◀️ Категории", callback_data="catalog")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def products_kb(products: list[Product], category: str) -> InlineKeyboardMarkup:
    buttons = [
        [InlineKeyboardButton(
            text=f"{p.name} — {int(p.price):,} ₽".replace(",", " "),
            callback_data=f"product:{p.id}"
        )]
        for p in products
    ]
    buttons.append([InlineKeyboardButton(text="◀️ Категории", callback_data="catalog")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def product_kb(product_id: int, category: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📝 Оставить заявку", callback_data=f"request:{product_id}")],
        [InlineKeyboardButton(text="◀️ Назад к списку", callback_data=f"cat:{category}")],
        [InlineKeyboardButton(text="🏠 Главное меню", callback_data="main_menu")],
    ])


def promos_kb(promos: list[Promo]) -> InlineKeyboardMarkup:
    buttons = [
        [InlineKeyboardButton(text=p.title, callback_data=f"promo:{p.id}")]
        for p in promos
    ]
    buttons.append([InlineKeyboardButton(text="◀️ Главное меню", callback_data="main_menu")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def promo_kb(promo_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="◀️ Назад к акциям", callback_data="promos")],
        [InlineKeyboardButton(text="🏠 Главное меню", callback_data="main_menu")],
    ])


def subscribe_kb(is_subscribed: bool) -> InlineKeyboardMarkup:
    label = "🔕 Отписаться" if is_subscribed else "🔔 Подписаться"
    action = "unsubscribe" if is_subscribed else "subscribe_confirm"
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=label, callback_data=action)],
        [InlineKeyboardButton(text="◀️ Главное меню", callback_data="main_menu")],
    ])


def cancel_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="❌ Отмена", callback_data="main_menu")]
    ])


def search_results_kb(products: list[Product]) -> InlineKeyboardMarkup:
    buttons = [
        [InlineKeyboardButton(
            text=f"{p.name} — {int(p.price):,} ₽".replace(",", " "),
            callback_data=f"product:{p.id}"
        )]
        for p in products
    ]
    buttons.append([InlineKeyboardButton(text="◀️ Главное меню", callback_data="main_menu")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)
