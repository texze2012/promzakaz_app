# API ИС «ПромЗаказ»

Основные маршруты:

- `POST /api/auth/login` — вход;
- `GET /api/auth/me` — текущий пользователь;
- `GET/POST /api/clients/` — справочник клиентов;
- `GET/POST /api/materials/` — материалы;
- `PATCH /api/materials/{id}/stock` — изменение остатка;
- `GET/POST /api/orders/` — реестр и создание заказов;
- `PATCH /api/orders/{id}/status` — изменение статуса заказа;
- `POST /api/orders/{id}/materials` — резервирование материала;
- `GET/POST /api/orders/{id}/stages/` — производственные этапы;
- `PATCH /api/orders/{id}/stages/{stage_id}` — изменение этапа;
- `GET /api/reports/summary` — динамический отчет;
- `GET/POST /api/users/` — пользователи.

Все прикладные маршруты, кроме входа, требуют заголовок:

```text
Authorization: Bearer <token>
```
