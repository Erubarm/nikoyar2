from datetime import datetime, timedelta

from sqlalchemy import select, update, delete, func
from sqlalchemy.ext.asyncio import AsyncSession

from db.models import User, Product, Promo, Request, ProductView


# ─── User ────────────────────────────────────────────────────────────────────

async def get_or_create_user(session: AsyncSession, tg_id: int, username: str | None, full_name: str | None) -> User:
    user = await session.get(User, tg_id)
    if not user:
        user = User(id=tg_id, username=username, full_name=full_name)
        session.add(user)
        await session.commit()
    return user


async def get_user(session: AsyncSession, tg_id: int) -> User | None:
    return await session.get(User, tg_id)


async def set_subscription(session: AsyncSession, tg_id: int, value: bool):
    await session.execute(update(User).where(User.id == tg_id).values(is_subscribed=value))
    await session.commit()


async def get_subscribers(session: AsyncSession) -> list[User]:
    result = await session.execute(select(User).where(User.is_subscribed == True))
    return list(result.scalars().all())


async def get_users_count(session: AsyncSession) -> int:
    result = await session.execute(select(User))
    return len(result.scalars().all())


async def get_subscribers_count(session: AsyncSession) -> int:
    result = await session.execute(select(User).where(User.is_subscribed == True))
    return len(result.scalars().all())


async def mark_user_blocked(session: AsyncSession, tg_id: int):
    await session.execute(update(User).where(User.id == tg_id).values(is_blocked=True))
    await session.commit()


# ─── Product ──────────────────────────────────────────────────────────────────

async def get_categories(session: AsyncSession) -> list[str]:
    result = await session.execute(select(Product.category).distinct())
    return list(result.scalars().all())


async def get_products_by_category(session: AsyncSession, category: str) -> list[Product]:
    result = await session.execute(
        select(Product).where(Product.category == category).order_by(Product.name)
    )
    return list(result.scalars().all())


async def get_product(session: AsyncSession, product_id: int) -> Product | None:
    return await session.get(Product, product_id)


async def search_products(session: AsyncSession, query: str) -> list[Product]:
    result = await session.execute(
        select(Product).where(Product.name.ilike(f"%{query}%"))
    )
    return list(result.scalars().all())


async def get_all_products(session: AsyncSession) -> list[Product]:
    result = await session.execute(select(Product).order_by(Product.category, Product.name))
    return list(result.scalars().all())


async def add_product(session: AsyncSession, **kwargs) -> Product:
    product = Product(**kwargs)
    session.add(product)
    await session.commit()
    await session.refresh(product)
    return product


async def update_product(session: AsyncSession, product_id: int, **kwargs):
    await session.execute(update(Product).where(Product.id == product_id).values(**kwargs))
    await session.commit()


async def delete_product(session: AsyncSession, product_id: int):
    await session.execute(delete(Product).where(Product.id == product_id))
    await session.commit()


# ─── Promo ────────────────────────────────────────────────────────────────────

async def get_active_promos(session: AsyncSession) -> list[Promo]:
    result = await session.execute(select(Promo).where(Promo.is_active == True))
    return list(result.scalars().all())


async def get_all_promos(session: AsyncSession) -> list[Promo]:
    result = await session.execute(select(Promo).order_by(Promo.id.desc()))
    return list(result.scalars().all())


async def get_promo(session: AsyncSession, promo_id: int) -> Promo | None:
    return await session.get(Promo, promo_id)


async def add_promo(session: AsyncSession, **kwargs) -> Promo:
    promo = Promo(**kwargs)
    session.add(promo)
    await session.commit()
    await session.refresh(promo)
    return promo


async def update_promo(session: AsyncSession, promo_id: int, **kwargs):
    await session.execute(update(Promo).where(Promo.id == promo_id).values(**kwargs))
    await session.commit()


async def delete_promo(session: AsyncSession, promo_id: int):
    await session.execute(delete(Promo).where(Promo.id == promo_id))
    await session.commit()


# ─── Request ──────────────────────────────────────────────────────────────────

async def add_request(session: AsyncSession, user_id: int, name: str, phone: str, product_id: int | None = None) -> Request:
    req = Request(user_id=user_id, name=name, phone=phone, product_id=product_id)
    session.add(req)
    await session.commit()
    await session.refresh(req)
    return req


async def get_all_requests(session: AsyncSession) -> list[Request]:
    result = await session.execute(
        select(Request).order_by(Request.created_at.desc())
    )
    return list(result.scalars().all())


async def get_requests_count(session: AsyncSession) -> int:
    result = await session.execute(select(Request))
    return len(result.scalars().all())


# ─── ProductView ──────────────────────────────────────────────────────────────

async def add_product_view(session: AsyncSession, product_id: int, user_id: int):
    view = ProductView(product_id=product_id, user_id=user_id)
    session.add(view)
    await session.commit()


async def get_top_products(session: AsyncSession, limit: int = 5) -> list[tuple[str, int]]:
    result = await session.execute(
        select(Product.name, func.count(ProductView.id).label("views"))
        .join(ProductView, Product.id == ProductView.product_id)
        .group_by(Product.id)
        .order_by(func.count(ProductView.id).desc())
        .limit(limit)
    )
    return [(row.name, row.views) for row in result.all()]


async def get_views_last_days(session: AsyncSession, days: int = 7) -> list[tuple[str, int]]:
    since = datetime.utcnow() - timedelta(days=days)
    day_label = func.to_char(ProductView.viewed_at, "DD.MM").label("day")
    result = await session.execute(
        select(
            day_label,
            func.count(ProductView.id).label("views"),
        )
        .where(ProductView.viewed_at >= since)
        .group_by(day_label)
        .order_by(func.min(ProductView.viewed_at))
    )
    return [(row.day, row.views) for row in result.all()]


async def get_total_views(session: AsyncSession) -> int:
    result = await session.execute(select(func.count(ProductView.id)))
    return result.scalar() or 0
