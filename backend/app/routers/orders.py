from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from .. import models, schemas
from ..database import get_db
from ..services.audit import write_audit_log
from ..services.orders import (
    create_default_stages,
    ensure_product,
    generate_order_number,
)
from ..services.security import get_current_user, require_roles

router = APIRouter(prefix="/api/orders", tags=["orders"])

ALLOWED_ORDER_STATUSES = {
    "new",
    "materials_check",
    "waiting_purchase",
    "in_production",
    "ready",
    "shipped",
    "cancelled",
}


@router.get("/", response_model=list[schemas.OrderRead])
def list_orders(
    status_filter: str | None = None,
    db: Session = Depends(get_db),
    _: models.User = Depends(get_current_user),
):
    query = db.query(models.Order)
    if status_filter:
        query = query.filter(models.Order.status == status_filter)
    return query.order_by(models.Order.created_at.desc()).all()


@router.post("/", response_model=schemas.OrderRead, status_code=status.HTTP_201_CREATED)
def create_order(
    payload: schemas.OrderCreate,
    db: Session = Depends(get_db),
    user: models.User = Depends(require_roles("manager", "admin")),
):
    client = (
        db.query(models.Client)
        .filter(models.Client.id == payload.client_id)
        .first()
    )
    if not client:
        raise HTTPException(status_code=400, detail="Клиент не существует")

    order_number = payload.order_number or generate_order_number(db)
    if db.query(models.Order).filter(models.Order.order_number == order_number).first():
        raise HTTPException(status_code=400, detail="Номер заказа уже существует")

    order_data = payload.model_dump(exclude={"order_number"})
    order = models.Order(order_number=order_number, **order_data)
    db.add(order)
    db.flush()

    product = ensure_product(db, payload.product_name, payload.price)
    db.add(
        models.OrderItem(
            order_id=order.id,
            product_id=product.id,
            quantity=payload.quantity,
            price=payload.price,
        )
    )
    create_default_stages(db, order.id)
    db.add(
        models.StatusHistory(
            order_id=order.id,
            old_status=None,
            new_status="new",
            changed_by=user.login,
            comment="Заказ создан",
        )
    )
    write_audit_log(
        db,
        user_id=user.id,
        order_id=order.id,
        action="create",
        entity="order",
        entity_id=order.id,
        details={"order_number": order.order_number},
    )
    db.commit()
    db.refresh(order)
    return order


@router.get("/{order_id}", response_model=schemas.OrderRead)
def get_order(
    order_id: int,
    db: Session = Depends(get_db),
    _: models.User = Depends(get_current_user),
):
    order = db.query(models.Order).filter(models.Order.id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Заказ не найден")
    return order


@router.patch("/{order_id}/status", response_model=schemas.OrderRead)
def update_order_status(
    order_id: int,
    payload: schemas.OrderStatusUpdate,
    db: Session = Depends(get_db),
    user: models.User = Depends(require_roles("manager", "master", "admin")),
):
    if payload.new_status not in ALLOWED_ORDER_STATUSES:
        raise HTTPException(status_code=400, detail="Недопустимый статус")
    order = db.query(models.Order).filter(models.Order.id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Заказ не найден")

    old_status = order.status
    order.status = payload.new_status
    order.updated_at = datetime.utcnow()
    if payload.new_status in {"ready", "shipped"} and order.completed_at is None:
        order.completed_at = datetime.utcnow()

    db.add(
        models.StatusHistory(
            order_id=order.id,
            old_status=old_status,
            new_status=payload.new_status,
            changed_by=user.login,
            comment=payload.comment,
        )
    )
    write_audit_log(
        db,
        user_id=user.id,
        order_id=order.id,
        action="change_status",
        entity="order",
        entity_id=order.id,
        details={"old": old_status, "new": payload.new_status},
    )
    db.commit()
    db.refresh(order)
    return order


@router.post("/{order_id}/materials", response_model=schemas.OrderMaterialResult)
def reserve_material_for_order(
    order_id: int,
    payload: schemas.OrderMaterialCreate,
    db: Session = Depends(get_db),
    user: models.User = Depends(require_roles("manager", "warehouse", "admin")),
):
    order = db.query(models.Order).filter(models.Order.id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Заказ не найден")
    material = (
        db.query(models.Material)
        .filter(models.Material.id == payload.material_id)
        .first()
    )
    if not material:
        raise HTTPException(status_code=404, detail="Материал не найден")

    reserved = material.quantity_available >= payload.quantity_required
    relation = models.OrderMaterial(
        order_id=order_id,
        material_id=payload.material_id,
        quantity_required=payload.quantity_required,
        reserved=reserved,
        reserved_at=datetime.utcnow() if reserved else None,
    )
    db.add(relation)

    if reserved:
        material.quantity_available -= payload.quantity_required
        if order.status in {"new", "waiting_purchase"}:
            order.status = "materials_check"
        message = "Материал зарезервирован"
    else:
        old_status = order.status
        order.status = "waiting_purchase"
        db.add(
            models.StatusHistory(
                order_id=order.id,
                old_status=old_status,
                new_status="waiting_purchase",
                changed_by=user.login,
                comment=f"Недостаточно материала: {material.name}",
            )
        )
        message = "Недостаточный остаток. Заказ переведен в статус «Ожидает закупки»"

    write_audit_log(
        db,
        user_id=user.id,
        order_id=order.id,
        action="reserve_material",
        entity="material",
        entity_id=material.id,
        details={"required": payload.quantity_required, "reserved": reserved},
    )
    db.commit()

    return schemas.OrderMaterialResult(
        order_id=order.id,
        material_id=material.id,
        quantity_required=payload.quantity_required,
        reserved=reserved,
        remaining_stock=material.quantity_available,
        order_status=order.status,
        message=message,
    )
