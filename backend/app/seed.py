import argparse
from datetime import date, datetime, time, timedelta

from .database import Base, SessionLocal, engine
from .models import (
    AuditLog,
    Client,
    Material,
    Order,
    OrderItem,
    OrderMaterial,
    Product,
    ProductionStage,
    Role,
    StatusHistory,
    User,
)
from .services.orders import DEFAULT_STAGES
from .services.security import hash_password


ROLE_DATA = [
    ("admin", "Администратор системы"),
    ("manager", "Менеджер по работе с заказами"),
    ("warehouse", "Кладовщик"),
    ("master", "Мастер производства"),
    ("director", "Руководитель"),
]


def _create_order(
    db,
    *,
    order_number: str,
    client: Client,
    product: Product,
    status: str,
    created_at: datetime,
    deadline: date,
    responsible: str,
    price: float,
    completed_at: datetime | None = None,
    description: str | None = None,
) -> Order:
    order = Order(
        order_number=order_number,
        client_id=client.id,
        product_name=product.name,
        description=description or f"Изготовление изделия: {product.name}",
        quantity=1,
        price=price,
        deadline=deadline,
        status=status,
        responsible=responsible,
        created_at=created_at,
        updated_at=completed_at or created_at,
        completed_at=completed_at,
    )
    db.add(order)
    db.flush()
    db.add(OrderItem(order_id=order.id, product_id=product.id, quantity=1, price=price))
    db.add(
        StatusHistory(
            order_id=order.id,
            old_status=None,
            new_status=status,
            changed_by="seed",
            changed_at=created_at,
            comment="Начальный статус демонстрационного заказа",
        )
    )
    return order


def _add_stages(db, order: Order, special: bool = False) -> None:
    statuses = ["completed", "completed", "in_progress", "planned"] if special else ["planned"] * 4
    for index, (name, stage_status) in enumerate(zip(DEFAULT_STAGES, statuses, strict=True), start=1):
        db.add(
            ProductionStage(
                order_id=order.id,
                stage_name=name,
                sort_order=index,
                status=stage_status,
                planned_date=order.deadline,
                completed_at=order.created_at + timedelta(days=index) if stage_status == "completed" else None,
            )
        )


def seed_database(reset: bool = False) -> None:
    if reset:
        Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()

    try:
        if db.query(Client).count() > 0 and not reset:
            print("Тестовые данные уже существуют. Для пересоздания используйте: python -m app.seed --reset")
            return

        roles = {name: Role(name=name, description=description) for name, description in ROLE_DATA}
        db.add_all(roles.values())
        db.flush()

        users = [
            User(login="admin", full_name="Админов Александр Александрович", email="admin@prommebel.local", password_hash=hash_password("demo"), role_id=roles["admin"].id),
            User(login="manager", full_name="Сидорова Наталья Павловна", email="manager@prommebel.local", password_hash=hash_password("demo"), role_id=roles["manager"].id),
            User(login="store", full_name="Кузнецов Дмитрий Валерьевич", email="store@prommebel.local", password_hash=hash_password("demo"), role_id=roles["warehouse"].id),
            User(login="master", full_name="Иванов Павел Петрович", email="master@prommebel.local", password_hash=hash_password("demo"), role_id=roles["master"].id),
            User(login="director", full_name="Рыбаков Сергей Олегович", email="director@prommebel.local", password_hash=hash_password("demo"), role_id=roles["director"].id),
        ]
        db.add_all(users)

        clients = [
            Client(code="C-001", name="Петров А.С.", phone="+7 900 123-45-67", email="petrov@mail.ru", address="г. Москва"),
            Client(code="C-002", name="ООО Альфа", phone="+7 900 345-67-89", email="office@alfa.ru", address="г. Москва, ул. Лесная, д. 10"),
            Client(code="C-003", name="Смирнов Д.В.", phone="+7 900 111-22-33", email="smirnov@mail.ru", address="г. Москва"),
            Client(code="C-004", name="ИП Кузнецов", phone="+7 921 111-00-55", email="kuznetsov@mail.ru", address="г. Химки"),
        ]
        db.add_all(clients)
        db.flush()

        products = [
            Product(name="Шкаф-купе", base_price=68_500),
            Product(name="Офисный стеллаж", base_price=42_000),
            Product(name="Кухонный модуль", base_price=36_500),
            Product(name="Тумба под ТВ", base_price=28_000),
        ]
        db.add_all(products)
        db.flush()

        materials = [
            Material(code="LDSP-16-BEL", name="ЛДСП белая", unit="лист", quantity_available=18, minimum_stock=10, price_per_unit=2200),
            Material(code="EDGE-PVC-2", name="Кромка ПВХ 2 мм", unit="м", quantity_available=42, minimum_stock=20, price_per_unit=25),
            Material(code="HETTICH-SET", name="Фурнитура Hettich", unit="компл.", quantity_available=7, minimum_stock=8, price_per_unit=420),
            Material(code="GUIDE-SET", name="Направляющие", unit="компл.", quantity_available=12, minimum_stock=6, price_per_unit=780),
        ]
        db.add_all(materials)
        db.flush()

        today = date.today()
        now = datetime.utcnow().replace(microsecond=0)

        key_orders = [
            ("PM-024", clients[1], products[1], "in_production", now - timedelta(days=3), today + timedelta(days=4), "Иванов", 42_000),
            ("PM-2026-00045", clients[0], products[0], "in_production", now - timedelta(days=2), today + timedelta(days=6), "Сидорова Н.П.", 68_500),
            ("PM-048", clients[3], products[2], "ready", now - timedelta(days=1), today + timedelta(days=10), "Иванов", 36_500),
            ("PM-051", clients[2], products[3], "new", now, today + timedelta(days=12), "Макеева", 28_000),
        ]
        created_orders: list[Order] = []
        for number, client, product, status_value, created_at, deadline, responsible, price in key_orders:
            order = _create_order(
                db,
                order_number=number,
                client=client,
                product=product,
                status=status_value,
                created_at=created_at,
                deadline=deadline,
                responsible=responsible,
                price=price,
            )
            created_orders.append(order)
            _add_stages(db, order, special=number == "PM-2026-00045")

        # Итоговое распределение для отчета: 40% в работе, 30% готово/отгружено,
        # 20% новых и 10% ожидающих закупки. Всего 240 заказов.
        target_counts = {"in_production": 96, "ready": 5, "shipped": 67, "new": 48, "waiting_purchase": 24}
        existing_counts = {key: sum(order.status == key for order in created_orders) for key in target_counts}
        remaining = {key: target_counts[key] - existing_counts.get(key, 0) for key in target_counts}

        recent_targets = {"new": 12, "in_production": 28, "ready": 4, "shipped": 5, "waiting_purchase": 5}
        recent_existing = {key: sum(order.status == key for order in created_orders) for key in recent_targets}
        recent_remaining = {key: recent_targets[key] - recent_existing.get(key, 0) for key in recent_targets}

        counter = 100
        overdue_active_left = 6
        shipped_index = 0
        for status_value, count in remaining.items():
            for index in range(count):
                is_recent = recent_remaining.get(status_value, 0) > 0
                if is_recent:
                    recent_remaining[status_value] -= 1
                    created_at = now - timedelta(days=(index % 6) + 1, hours=index % 12)
                else:
                    month_offset = (index % 5) + 1
                    created_at = now - timedelta(days=month_offset * 30 + (index % 20))

                active = status_value not in {"ready", "shipped", "cancelled"}
                if active and overdue_active_left > 0:
                    deadline = today - timedelta(days=overdue_active_left)
                    overdue_active_left -= 1
                else:
                    deadline = today + timedelta(days=(index % 25) + 3)

                completed_at = None
                if status_value == "shipped":
                    cycle_days = 8 if shipped_index < 27 else 9
                    shipped_index += 1
                    completed_at = created_at + timedelta(days=cycle_days)
                    # Первые 61 отгружены в срок, оставшиеся 6 - с опозданием.
                    if shipped_index <= 61:
                        deadline = completed_at.date() + timedelta(days=1)
                    else:
                        deadline = completed_at.date() - timedelta(days=1)

                product = products[counter % len(products)]
                client = clients[counter % len(clients)]
                order = _create_order(
                    db,
                    order_number=f"PM-2026-{counter:05d}",
                    client=client,
                    product=product,
                    status=status_value,
                    created_at=created_at,
                    deadline=deadline,
                    responsible=["Сидорова Н.П.", "Иванов П.П.", "Макеева О.В."][counter % 3],
                    price=product.base_price,
                    completed_at=completed_at,
                )
                _add_stages(db, order)
                counter += 1

        diploma_order = db.query(Order).filter(Order.order_number == "PM-2026-00045").one()
        db.add_all(
            [
                OrderMaterial(order_id=diploma_order.id, material_id=materials[0].id, quantity_required=4, reserved=True, reserved_at=now),
                OrderMaterial(order_id=diploma_order.id, material_id=materials[1].id, quantity_required=12, reserved=True, reserved_at=now),
            ]
        )
        db.add(
            AuditLog(
                user_id=users[1].id,
                order_id=diploma_order.id,
                action="create",
                entity="order",
                entity_id=diploma_order.id,
                details='{"source":"seed","control_example":true}',
                created_at=now - timedelta(days=2),
            )
        )

        db.commit()
        print("Тестовые данные добавлены: 240 заказов, пользователи, материалы, этапы и журнал аудита")
        print("Демо-вход: manager / demo, admin / demo, master / demo, store / demo")
    finally:
        db.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Заполнение базы демонстрационными данными")
    parser.add_argument("--reset", action="store_true", help="Удалить старые данные и создать демо-базу заново")
    args = parser.parse_args()
    seed_database(reset=args.reset)
