from datetime import date, datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class LoginRequest(BaseModel):
    login: str = Field(..., min_length=3, max_length=50)
    password: str = Field(..., min_length=4, max_length=100)


class AuthUser(BaseModel):
    id: int
    login: str
    full_name: str
    role: str


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: AuthUser


class RoleRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    description: Optional[str]


class UserCreate(BaseModel):
    login: str = Field(..., min_length=3, max_length=50)
    full_name: str = Field(..., min_length=3, max_length=150)
    email: str
    password: str = Field(..., min_length=4, max_length=100)
    role_name: str


class UserRead(BaseModel):
    id: int
    login: str
    full_name: str
    email: str
    role: str
    is_active: bool
    created_at: datetime
    last_login_at: Optional[datetime]


class ClientBase(BaseModel):
    code: Optional[str] = None
    name: str = Field(..., min_length=2, max_length=150)
    phone: Optional[str] = None
    email: Optional[str] = None
    address: Optional[str] = None
    comment: Optional[str] = None


class ClientCreate(ClientBase):
    pass


class ClientRead(ClientBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime
    orders_count: int = 0


class ProductRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    base_price: float


class MaterialBase(BaseModel):
    code: Optional[str] = None
    name: str
    unit: str = "шт."
    quantity_available: float = Field(default=0, ge=0)
    minimum_stock: float = Field(default=0, ge=0)
    price_per_unit: float = Field(default=0, ge=0)


class MaterialCreate(MaterialBase):
    pass


class MaterialRead(MaterialBase):
    model_config = ConfigDict(from_attributes=True)

    id: int


class OrderMaterialCreate(BaseModel):
    material_id: int
    quantity_required: float = Field(..., gt=0)


class OrderMaterialResult(BaseModel):
    order_id: int
    material_id: int
    quantity_required: float
    reserved: bool
    remaining_stock: float
    order_status: str
    message: str


class OrderCreate(BaseModel):
    order_number: Optional[str] = None
    client_id: int
    product_name: str = Field(..., min_length=2, max_length=150)
    description: Optional[str] = None
    quantity: int = Field(default=1, ge=1)
    price: float = Field(default=0, ge=0)
    deadline: Optional[date] = None
    responsible: Optional[str] = None


class OrderRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    order_number: str
    client_id: int
    product_name: str
    description: Optional[str]
    quantity: int
    price: float
    deadline: Optional[date]
    status: str
    responsible: Optional[str]
    created_at: datetime
    updated_at: datetime
    completed_at: Optional[datetime]


class OrderStatusUpdate(BaseModel):
    new_status: str
    comment: Optional[str] = None


class ProductionStageCreate(BaseModel):
    stage_name: str
    sort_order: int = 0
    status: str = "planned"
    planned_date: Optional[date] = None
    comment: Optional[str] = None


class ProductionStageUpdate(BaseModel):
    status: str
    comment: Optional[str] = None


class ProductionStageRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    order_id: int
    stage_name: str
    sort_order: int
    status: str
    planned_date: Optional[date]
    completed_at: Optional[datetime]
    comment: Optional[str]


class ReportSummary(BaseModel):
    total_orders: int
    total_revenue: float
    orders_by_status: dict[str, int]
    status_percentages: dict[str, int]
    dashboard_status_counts: dict[str, int]
    low_stock_materials: int
    overdue_orders: int
    on_time_percent: int
    average_cycle_days: float
    monthly_orders: list[int]
