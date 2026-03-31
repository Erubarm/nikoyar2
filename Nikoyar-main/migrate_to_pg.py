"""
Миграция данных из SQLite в PostgreSQL.

Использование:
    1. Убедись, что PostgreSQL запущен и база nikoyar создана
    2. Пропиши DATABASE_URL в .env (postgresql+asyncpg://...)
    3. python migrate_to_pg.py
"""
import asyncio
from datetime import datetime

import aiosqlite
from sqlalchemy.ext.asyncio import AsyncSession

from config import DATABASE_URL
from db.database import engine, async_session, init_db
from db.models import Base, User, Product, Promo, ProductView, Request


SQLITE_PATH = "nikoyar.db"


def parse_dt(value):
    """Конвертирует строку даты из SQLite в datetime объект."""
    if value is None:
        return None
    if isinstance(value, datetime):
        return value
    for fmt in ("%Y-%m-%d %H:%M:%S.%f", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d"):
        try:
            return datetime.strptime(value, fmt)
        except ValueError:
            continue
    raise ValueError(f"Не удалось распарсить дату: {value}")


async def migrate():
    if "sqlite" in DATABASE_URL:
        print("❌ DATABASE_URL указывает на SQLite. Пропиши PostgreSQL URL в .env")
        return

    # Пересоздаём таблицы в PostgreSQL (очищаем старые данные от неудачных попыток)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    print("Таблицы пересозданы в PostgreSQL")

    # Читаем данные из SQLite
    async with aiosqlite.connect(SQLITE_PATH) as db:
        db.row_factory = aiosqlite.Row

        # --- Users ---
        cursor = await db.execute("SELECT * FROM user")
        users = await cursor.fetchall()

        # --- Products ---
        cursor = await db.execute("SELECT * FROM product")
        products = await cursor.fetchall()

        # --- Promos ---
        cursor = await db.execute("SELECT * FROM promo")
        promos = await cursor.fetchall()

        # --- ProductViews ---
        cursor = await db.execute("SELECT * FROM product_view")
        views = await cursor.fetchall()

        # --- Requests ---
        cursor = await db.execute("SELECT * FROM request")
        requests = await cursor.fetchall()

    print(f"Прочитано из SQLite: "
          f"{len(users)} юзеров, {len(products)} товаров, "
          f"{len(promos)} акций, {len(views)} просмотров, {len(requests)} заявок")

    # Пишем в PostgreSQL
    async with async_session() as session:  # type: AsyncSession
        for row in users:
            session.add(User(
                id=row["id"],
                username=row["username"],
                full_name=row["full_name"],
                is_subscribed=bool(row["is_subscribed"]),
                is_admin=bool(row["is_admin"]),
                is_blocked=bool(row["is_blocked"]),
                created_at=parse_dt(row["created_at"]),
            ))
        await session.flush()

        for row in products:
            session.add(Product(
                id=row["id"],
                name=row["name"],
                category=row["category"],
                description=row["description"],
                specs=row["specs"],
                price=row["price"],
                photo_id=row["photo_id"],
                is_available=bool(row["is_available"]),
                created_at=parse_dt(row["created_at"]),
            ))
        await session.flush()

        for row in promos:
            session.add(Promo(
                id=row["id"],
                title=row["title"],
                description=row["description"],
                start_date=parse_dt(row["start_date"]),
                end_date=parse_dt(row["end_date"]),
                is_active=bool(row["is_active"]),
            ))
        await session.flush()

        for row in views:
            session.add(ProductView(
                id=row["id"],
                product_id=row["product_id"],
                user_id=row["user_id"],
                viewed_at=parse_dt(row["viewed_at"]),
            ))
        await session.flush()

        for row in requests:
            session.add(Request(
                id=row["id"],
                user_id=row["user_id"],
                product_id=row["product_id"],
                phone=row["phone"],
                name=row["name"],
                created_at=parse_dt(row["created_at"]),
            ))

        await session.commit()

    # Сбрасываем автоинкремент-последовательности в PostgreSQL,
    # чтобы новые записи не конфликтовали с перенесёнными ID
    async with engine.begin() as conn:
        for table in ("product", "promo", "product_view", "request"):
            await conn.execute(
                __import__("sqlalchemy").text(
                    f"SELECT setval(pg_get_serial_sequence('{table}', 'id'), "
                    f"COALESCE((SELECT MAX(id) FROM {table}), 1))"
                )
            )

    print("✅ Миграция завершена!")


if __name__ == "__main__":
    asyncio.run(migrate())
