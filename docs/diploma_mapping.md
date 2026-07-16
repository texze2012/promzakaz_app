# Соответствие проекта разделам ВКР

| Раздел ВКР | Реализация |
|---|---|
| Авторизация и роли | `routers/auth.py`, `services/security.py`, `models.User`, `models.Role` |
| Клиенты | `routers/clients.py`, таблица `clients` |
| Заказы | `routers/orders.py`, таблицы `orders`, `order_items`, `status_history` |
| Материалы | `routers/materials.py`, резервирование в `routers/orders.py` |
| Этапы производства | `routers/stages.py`, таблица `production_stages` |
| Отчеты | `routers/reports.py`, `services/reports.py` |
| Администрирование | `routers/users.py` |
| Журналирование | `models.AuditLog`, `services/audit.py` |
| Контрольный пример | заказ `PM-2026-00045`, создаваемый `seed.py` |
| Экранные формы | папка `frontend` |
| Тестирование | `backend/tests/test_basic.py` |
