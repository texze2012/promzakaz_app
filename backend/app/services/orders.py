from datetime import datetime

from sqlalchemy.orm import Session

from .. import models


DEFAULT_STAGES = [
    "Замер и согласование",
    "Подготовка материалов",
    "Изготовление корпуса",
    "Сборка и контроль",
]


def generate_order_number(db: Session) -> str:
    year = datetime.now().year
    prefix = f"PM-{year}-"
    existing = db.query(models.Order.order_number).filter(models.Order.order_number.like(f"{prefix}%")).all()
    numbers: list[int] = []
    for (value,) in existing:
        try:
            numbers.append(int(value.rsplit("-", 1)[1]))
        except (ValueError, IndexError):
            continue
    return f"{prefix}{max(numbers, default=0) + 1:05d}"


def ensure_product(db: Session, name: str, base_price: float) -> models.Product:
    product = db.query(models.Product).filter(models.Product.name == name).first()
    if product is None:
        product = models.Product(name=name, base_price=base_price)
        db.add(product)
        db.flush()
    return product


def create_default_stages(db: Session, order_id: int) -> list[models.ProductionStage]:
    stages: list[models.ProductionStage] = []
    for index, name in enumerate(DEFAULT_STAGES, start=1):
        stage = models.ProductionStage(
            order_id=order_id,
            stage_name=name,
            sort_order=index,
            status="planned",
        )
        db.add(stage)
        stages.append(stage)
    return stages
