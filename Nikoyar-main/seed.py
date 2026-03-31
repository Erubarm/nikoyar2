"""Наполнение БД тестовыми данными. Запускать один раз: venv/bin/python seed.py"""
import asyncio
from datetime import datetime

from db.database import init_db, async_session
from db.models import Product, Promo


PRODUCTS = [
    # Мотоциклы
    dict(
        name="Royal Enfield Bullet 350",
        category="Мотоциклы",
        description="Классический одноцилиндровый мотоцикл с узнаваемым характером и богатой историей.",
        specs='{"Двигатель": "349 куб.см", "Мощность": "20,2 л.с.", "КПП": "5 ступеней", "Бак": "13 л", "Снаряжённая масса": "195 кг"}',
        price=549000,
        is_available=True,
    ),
    dict(
        name="Royal Enfield Classic 350",
        category="Мотоциклы",
        description="Культовая модель в ретро-стиле. Комфортная посадка, современная начинка, классический облик.",
        specs='{"Двигатель": "349 куб.см", "Мощность": "20,2 л.с.", "КПП": "5 ступеней", "Бак": "13 л", "Снаряжённая масса": "195 кг"}',
        price=599000,
        is_available=True,
    ),
    dict(
        name="Royal Enfield Himalayan 450",
        category="Мотоциклы",
        description="Приключенческий эндуро для дальних путешествий. Новый двигатель 450 куб.см, TFT-дисплей, Bluetooth.",
        specs='{"Двигатель": "452 куб.см", "Мощность": "40 л.с.", "КПП": "6 ступеней", "Бак": "17 л", "Снаряжённая масса": "196 кг"}',
        price=849000,
        is_available=True,
    ),
    # Квадроциклы
    dict(
        name="AODES Pathcross 800L EPS",
        category="Квадроциклы",
        description="Мощный квадроцикл с электроусилителем руля. Подходит для сельхозработ и активного отдыха.",
        specs='{"Двигатель": "800 куб.см", "Мощность": "55 л.с.", "Привод": "4x4", "КПП": "CVT", "Тип": "Side-by-side"}',
        price=1290000,
        is_available=True,
    ),
    dict(
        name="AODES Pathcross 500",
        category="Квадроциклы",
        description="Компактный и манёвренный квадроцикл начального уровня. Отличный выбор для первого ATV.",
        specs='{"Двигатель": "500 куб.см", "Мощность": "38 л.с.", "Привод": "4x2 / 4x4", "КПП": "CVT"}',
        price=690000,
        is_available=True,
    ),
    # Снегоходы
    dict(
        name="AODES Pathmaster 800",
        category="Снегоходы",
        description="Утилитарный снегоход для охоты, рыбалки и хозяйственных нужд. Высокая надёжность.",
        specs='{"Двигатель": "800 куб.см", "Мощность": "65 л.с.", "Ширина гусеницы": "508 мм", "Бак": "40 л"}',
        price=980000,
        is_available=True,
    ),
    dict(
        name="AODES Pathmaster 600",
        category="Снегоходы",
        description="Лёгкий и экономичный снегоход. Идеален для прогулок и лесных троп.",
        specs='{"Двигатель": "600 куб.см", "Мощность": "50 л.с.", "Ширина гусеницы": "457 мм", "Бак": "35 л"}',
        price=750000,
        is_available=False,
    ),
    # Гидроциклы
    dict(
        name="AODES Aqua 1500",
        category="Гидроциклы",
        description="Спортивный гидроцикл для активного отдыха на воде. Трёхместный.",
        specs='{"Двигатель": "1500 куб.см", "Мощность": "160 л.с.", "Мест": "3", "Бак": "70 л"}',
        price=1450000,
        is_available=True,
    ),
    # Багги
    dict(
        name="AODES Buggy 1000 Sport",
        category="Багги",
        description="Спортивный мотовездеход для бездорожья. Каркасная безопасность, полный привод.",
        specs='{"Двигатель": "1000 куб.см", "Мощность": "90 л.с.", "Привод": "4x4", "Мест": "2"}',
        price=1890000,
        is_available=True,
    ),
]

PROMOS = [
    dict(
        title="Весенние скидки на квадроциклы AODES",
        description="С 1 марта по 30 апреля скидка 5% на все квадроциклы AODES в наличии. "
                    "Акция действует при покупке за наличный расчёт или с использованием кредита Тинькофф Банка.",
        start_date=datetime(2026, 3, 1),
        end_date=datetime(2026, 4, 30),
        is_active=True,
    ),
    dict(
        title="Бесплатное ТО при покупке Royal Enfield",
        description="При покупке любого мотоцикла Royal Enfield до конца мая — первое плановое ТО в подарок. "
                    "Экономия до 8 000 рублей.",
        start_date=datetime(2026, 3, 1),
        end_date=datetime(2026, 5, 31),
        is_active=True,
    ),
]


async def seed():
    await init_db()
    async with async_session() as session:
        # Проверяем, не заполнена ли уже БД
        from sqlalchemy import select
        existing = await session.execute(select(Product))
        if existing.scalars().first():
            print("БД уже содержит данные, пропускаем.")
            return

        for p in PRODUCTS:
            session.add(Product(**p))
        for pr in PROMOS:
            session.add(Promo(**pr))

        await session.commit()
        print(f"Добавлено товаров: {len(PRODUCTS)}, акций: {len(PROMOS)}")


if __name__ == "__main__":
    asyncio.run(seed())
