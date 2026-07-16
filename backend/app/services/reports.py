from collections import Counter
from datetime import date, datetime, timedelta

from sqlalchemy.orm import Session

from .. import models, schemas


def build_report_summary(db: Session) -> schemas.ReportSummary:
    orders = db.query(models.Order).all()
    materials = db.query(models.Material).all()
    today = date.today()

    raw_counts = Counter(order.status for order in orders)
    grouped = {
        "in_production": raw_counts.get("in_production", 0),
        "ready": raw_counts.get("ready", 0) + raw_counts.get("shipped", 0),
        "new": raw_counts.get("new", 0),
        "waiting_purchase": raw_counts.get("waiting_purchase", 0),
    }
    total = len(orders)
    status_percentages = {
        key: round(value * 100 / total) if total else 0
        for key, value in grouped.items()
    }

    recent_cutoff = datetime.utcnow() - timedelta(days=7)
    recent_orders = [order for order in orders if order.created_at >= recent_cutoff]
    dashboard_status_counts = {
        "new": sum(order.status == "new" for order in recent_orders),
        "in_production": sum(order.status == "in_production" for order in recent_orders),
        "ready": sum(order.status in {"ready", "shipped"} for order in recent_orders),
        "waiting_purchase": sum(order.status == "waiting_purchase" for order in recent_orders),
    }

    shipped = [order for order in orders if order.status == "shipped" and order.completed_at]
    on_time = [order for order in shipped if order.deadline and order.completed_at.date() <= order.deadline]
    on_time_percent = round(len(on_time) * 100 / len(shipped)) if shipped else 0

    cycle_days = [
        (order.completed_at - order.created_at).total_seconds() / 86400
        for order in shipped
        if order.completed_at
    ]
    average_cycle_days = round(sum(cycle_days) / len(cycle_days), 1) if cycle_days else 0.0

    overdue_orders = sum(
        order.deadline is not None
        and order.deadline < today
        and order.status not in {"ready", "shipped", "cancelled"}
        for order in orders
    )

    low_stock_materials = sum(
        material.quantity_available <= material.minimum_stock
        for material in materials
    )

    monthly_orders: list[int] = []
    for offset in range(5, -1, -1):
        month = (today.month - offset - 1) % 12 + 1
        year = today.year + (today.month - offset - 1) // 12
        monthly_orders.append(sum(order.created_at.year == year and order.created_at.month == month for order in orders))

    return schemas.ReportSummary(
        total_orders=total,
        total_revenue=round(sum(order.price for order in orders), 2),
        orders_by_status=dict(raw_counts),
        status_percentages=status_percentages,
        dashboard_status_counts=dashboard_status_counts,
        low_stock_materials=low_stock_materials,
        overdue_orders=overdue_orders,
        on_time_percent=on_time_percent,
        average_cycle_days=average_cycle_days,
        monthly_orders=monthly_orders,
    )
