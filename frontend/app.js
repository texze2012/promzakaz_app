const API_URL = 'http://127.0.0.1:8000';

const state = {
  token: sessionStorage.getItem('promzakaz_token') || '',
  user: JSON.parse(sessionStorage.getItem('promzakaz_user') || 'null'),
  orders: [],
  clients: [],
  materials: [],
  users: [],
  report: null,
  stages: [],
  selectedOrderId: null,
};

const loginView = document.querySelector('#loginView');
const appView = document.querySelector('#appView');
const loginForm = document.querySelector('#loginForm');
const logoutButton = document.querySelector('#logoutButton');
const apiStatus = document.querySelector('#apiStatus');
const navButtons = document.querySelectorAll('.nav-button');
const openViewButtons = document.querySelectorAll('[data-open-view]');
const ordersTable = document.querySelector('#ordersTable');
const clientsTable = document.querySelector('#clientsTable');
const materialsTable = document.querySelector('#materialsTable');
const usersTable = document.querySelector('#usersTable');
const orderForm = document.querySelector('#orderForm');
const formMessage = document.querySelector('#formMessage');
const orderSearch = document.querySelector('#orderSearch');
const addUserButton = document.querySelector('#addUserButton');

const STATUS_LABELS = {
  new: 'Новый',
  materials_check: 'Материалы проверены',
  waiting_purchase: 'Ожидает закупки',
  in_production: 'В производстве',
  ready: 'Готов',
  shipped: 'Отгружен',
  cancelled: 'Отменен',
};

const STAGE_LABELS = {
  planned: 'Ожидает',
  in_progress: 'В работе',
  completed: 'Завершен',
};

function formatDate(value, withTime = false) {
  if (!value) return '—';
  const parsed = new Date(value);
  if (Number.isNaN(parsed.getTime())) return value;
  return parsed.toLocaleString('ru-RU', withTime
    ? { day: '2-digit', month: '2-digit', year: 'numeric', hour: '2-digit', minute: '2-digit' }
    : { day: '2-digit', month: '2-digit', year: 'numeric' });
}

function normalizeDate(value) {
  if (!value) return null;
  if (/^\d{2}\.\d{2}\.\d{4}$/.test(value)) {
    const [day, month, year] = value.split('.');
    return `${year}-${month}-${day}`;
  }
  return value;
}

function translateStatus(status) {
  return STATUS_LABELS[status] || status || '—';
}

function stageBadgeClass(status) {
  return status === 'completed' ? 'done' : status === 'in_progress' ? 'work' : 'wait';
}

function displayOrderNumber(order, mode = 'short') {
  if (!order) return '—';
  if (mode === 'card') return order.order_number;
  if (order.order_number === 'PM-2026-00045') return 'PM-045';
  return order.order_number;
}

function authHeaders(extra = {}) {
  return {
    ...extra,
    ...(state.token ? { Authorization: `Bearer ${state.token}` } : {}),
  };
}

async function fetchJson(url, options = {}) {
  const response = await fetch(url, {
    ...options,
    headers: authHeaders({ 'Content-Type': 'application/json', ...(options.headers || {}) }),
  });
  const body = await response.json().catch(() => ({}));
  if (!response.ok) {
    if (response.status === 401) logout();
    throw new Error(body.detail || `Ошибка запроса: ${response.status}`);
  }
  return body;
}

function getClient(clientId) {
  return state.clients.find(item => Number(item.id) === Number(clientId));
}

function getClientName(clientId) {
  return getClient(clientId)?.name || `ID ${clientId}`;
}

function getSelectedOrder() {
  return state.orders.find(order => Number(order.id) === Number(state.selectedOrderId))
    || state.orders.find(order => order.order_number === 'PM-2026-00045')
    || state.orders[0];
}

async function login(event) {
  event.preventDefault();
  const formData = new FormData(loginForm);
  try {
    const response = await fetchJson(`${API_URL}/api/auth/login`, {
      method: 'POST',
      body: JSON.stringify({
        login: String(formData.get('login') || ''),
        password: String(formData.get('password') || ''),
      }),
    });
    state.token = response.access_token;
    state.user = response.user;
    sessionStorage.setItem('promzakaz_token', state.token);
    sessionStorage.setItem('promzakaz_user', JSON.stringify(state.user));
    loginView.classList.add('hidden');
    appView.classList.remove('hidden');
    await loadData();
  } catch (error) {
    alert(error.message);
  }
}

function logout() {
  state.token = '';
  state.user = null;
  sessionStorage.removeItem('promzakaz_token');
  sessionStorage.removeItem('promzakaz_user');
  appView.classList.add('hidden');
  loginView.classList.remove('hidden');
}

async function loadData() {
  apiStatus.textContent = 'API: загрузка';
  try {
    const [orders, clients, materials, report, users] = await Promise.all([
      fetchJson(`${API_URL}/api/orders/`),
      fetchJson(`${API_URL}/api/clients/`),
      fetchJson(`${API_URL}/api/materials/`),
      fetchJson(`${API_URL}/api/reports/summary`),
      fetchJson(`${API_URL}/api/users/`),
    ]);
    state.orders = orders;
    state.clients = clients;
    state.materials = materials;
    state.report = report;
    state.users = users;
    const diplomaOrder = state.orders.find(order => order.order_number === 'PM-2026-00045') || state.orders[0];
    state.selectedOrderId = diplomaOrder?.id || null;
    if (state.selectedOrderId) await loadStages(state.selectedOrderId);
    apiStatus.textContent = `API: подключено · ${state.user?.login || ''}`;
    renderAll();
  } catch (error) {
    apiStatus.textContent = 'API: ошибка';
    alert(`Не удалось загрузить данные: ${error.message}`);
  }
}

async function loadStages(orderId) {
  state.stages = await fetchJson(`${API_URL}/api/orders/${orderId}/stages/`);
}

function renderAll() {
  renderDashboard();
  renderOrders();
  renderClients();
  renderMaterials();
  renderOrderCard();
  renderStages();
  renderReports();
  renderUsers();
}

function renderDashboard() {
  const order = getSelectedOrder();
  if (!order) return;
  document.querySelector('#dashboardOrderNumber').textContent = displayOrderNumber(order, 'card');
  document.querySelector('#dashboardClient').textContent = getClientName(order.client_id);
  document.querySelector('#dashboardStatus').textContent = translateStatus(order.status);
  document.querySelector('#dashboardDeadline').textContent = formatDate(order.deadline);
  document.querySelector('#dashboardResponsible').textContent = order.responsible || '—';

  const counts = state.report?.dashboard_status_counts || {};
  const chart = document.querySelector('.mini-bars');
  const values = [
    ['Новые', counts.new || 0],
    ['В работе', counts.in_production || 0],
    ['Готово', counts.ready || 0],
    ['Ожидают закупки', counts.waiting_purchase || 0],
  ];
  const max = Math.max(...values.map(([, value]) => value), 1);
  chart.innerHTML = values.map(([label, value]) => `
    <div class="mini-bar-item"><b>${value}</b><i style="height:${Math.max(24, value / max * 118)}px"></i><span>${label}</span></div>
  `).join('');
}

function renderOrders() {
  const query = (orderSearch?.value || '').toLowerCase().trim();
  const rows = state.orders.filter(order => {
    const haystack = `${order.order_number} ${getClientName(order.client_id)} ${translateStatus(order.status)}`.toLowerCase();
    return haystack.includes(query);
  });
  ordersTable.innerHTML = rows.length ? rows.slice(0, 12).map(order => `
    <tr class="clickable-row" data-order-id="${order.id}">
      <td>${displayOrderNumber(order)}</td>
      <td>${getClientName(order.client_id)}</td>
      <td>${translateStatus(order.status)}</td>
      <td>${formatDate(order.deadline)}</td>
      <td>${order.responsible || '—'}</td>
    </tr>
  `).join('') : '<tr><td colspan="5">Заказы не найдены</td></tr>';

  ordersTable.querySelectorAll('[data-order-id]').forEach(row => {
    row.addEventListener('click', async () => {
      state.selectedOrderId = Number(row.dataset.orderId);
      await loadStages(state.selectedOrderId);
      renderDashboard();
      renderOrderCard();
      renderStages();
      openView('orderCard');
    });
  });
}

function renderOrderCard() {
  const order = getSelectedOrder();
  if (!order) return;
  document.querySelector('#orderCard .subtitle').textContent = `Карточка производственного заказа ${order.order_number}`;
  document.querySelector('#production .subtitle').textContent = `Этапы выполнения заказа ${order.order_number}`;
  document.querySelector('#cardClient').textContent = getClientName(order.client_id);
  document.querySelector('#cardProduct').textContent = order.product_name;
  document.querySelector('#cardCreated').textContent = formatDate(order.created_at);
  document.querySelector('#cardDeadline').textContent = formatDate(order.deadline);
  document.querySelector('#cardStatus').textContent = translateStatus(order.status);
  document.querySelector('#cardManager').textContent = order.responsible || '—';
}

function stageMarkup(stage, interactive = false) {
  const canEdit = ['master', 'admin'].includes(state.user?.role);
  const nextStatus = stage.status === 'planned' ? 'in_progress' : stage.status === 'in_progress' ? 'completed' : 'planned';
  const button = interactive && canEdit
    ? `<button class="badge ${stageBadgeClass(stage.status)} stage-action" data-stage-id="${stage.id}" data-next-status="${nextStatus}">${STAGE_LABELS[stage.status]}</button>`
    : `<b class="badge ${stageBadgeClass(stage.status)}">${STAGE_LABELS[stage.status]}</b>`;
  return `<div class="stage-row"><span>${stage.stage_name}</span>${button}</div>`;
}

function renderStages() {
  const card = document.querySelector('#orderCardStages');
  const production = document.querySelector('#productionStages');
  const markup = state.stages.length
    ? state.stages.map(stage => stageMarkup(stage, false)).join('')
    : '<div class="stage-row"><span>Этапы не созданы</span></div>';
  card.innerHTML = markup;
  production.innerHTML = state.stages.length
    ? state.stages.map(stage => stageMarkup(stage, true)).join('')
    : markup;
  production.querySelectorAll('.stage-action').forEach(button => {
    button.addEventListener('click', () => updateStage(Number(button.dataset.stageId), button.dataset.nextStatus));
  });
}

async function updateStage(stageId, status) {
  try {
    await fetchJson(`${API_URL}/api/orders/${state.selectedOrderId}/stages/${stageId}`, {
      method: 'PATCH',
      body: JSON.stringify({ status }),
    });
    await loadStages(state.selectedOrderId);
    renderStages();
  } catch (error) {
    alert(error.message);
  }
}

function renderClients() {
  clientsTable.innerHTML = state.clients.map(client => `
    <tr><td>${client.code}</td><td>${client.name}</td><td>${client.phone || '—'}</td><td>${client.email || '—'}</td><td>${client.orders_count}</td></tr>
  `).join('');
}

function renderMaterials() {
  materialsTable.innerHTML = state.materials.map(material => {
    const low = Number(material.quantity_available) <= Number(material.minimum_stock);
    return `<tr><td>${material.name}</td><td>${material.unit}</td><td>${material.quantity_available}</td><td>${material.minimum_stock}</td><td class="${low ? 'danger-text' : ''}">${low ? 'Ниже нормы' : 'Достаточно'}</td></tr>`;
  }).join('');
}

function renderReports() {
  if (!state.report) return;
  document.querySelector('#reportTotalOrders').textContent = state.report.total_orders;
  document.querySelector('#reportOnTime').textContent = `${state.report.on_time_percent}%`;
  document.querySelector('#reportAverageCycle').textContent = `${String(state.report.average_cycle_days).replace('.', ',')} дн.`;
  document.querySelector('#reportOverdue').textContent = state.report.overdue_orders;

  const months = ['Янв', 'Фев', 'Мар', 'Апр', 'Май', 'Июн', 'Июл', 'Авг', 'Сен', 'Окт', 'Ноя', 'Дек'];
  const now = new Date();
  const labels = Array.from({ length: 6 }, (_, index) => months[(now.getMonth() - 5 + index + 12) % 12]);
  const max = Math.max(...state.report.monthly_orders, 1);
  document.querySelector('#reportBars').innerHTML = state.report.monthly_orders.map((value, index) => `
    <div><i style="height:${Math.max(24, value / max * 168)}px"></i><span>${labels[index]}</span></div>
  `).join('');

  const p = state.report.status_percentages;
  const work = p.in_production || 0;
  const done = p.ready || 0;
  const fresh = p.new || 0;
  const buy = p.waiting_purchase || 0;
  document.querySelector('#reportDonut').style.background = `conic-gradient(#6695ed 0 ${work}%, #55b46e ${work}% ${work + done}%, #f4bc44 ${work + done}% ${work + done + fresh}%, #dc5f5a ${work + done + fresh}% 100%)`;
  document.querySelector('#reportLegend').innerHTML = `
    <li><i class="legend-work"></i>В работе — ${work}%</li>
    <li><i class="legend-done"></i>Готово — ${done}%</li>
    <li><i class="legend-new"></i>Новый — ${fresh}%</li>
    <li><i class="legend-buy"></i>Закупка — ${buy}%</li>`;
}

function roleLabel(role) {
  return { admin: 'Администратор', manager: 'Менеджер', warehouse: 'Кладовщик', master: 'Мастер', director: 'Руководитель' }[role] || role;
}

function renderUsers() {
  usersTable.innerHTML = state.users.map(user => `
    <tr><td>${user.full_name}</td><td>${user.login}</td><td>${roleLabel(user.role)}</td><td class="ok-text">${user.is_active ? 'Активен' : 'Отключен'}</td><td>${formatDate(user.last_login_at, true)}</td></tr>
  `).join('');
  addUserButton.disabled = state.user?.role !== 'admin';
  addUserButton.title = state.user?.role === 'admin' ? '' : 'Доступно только администратору';
}

function openView(viewId) {
  document.querySelectorAll('.view').forEach(view => view.classList.toggle('active-view', view.id === viewId));
  const activeView = document.querySelector(`#${viewId}`);
  const activeNav = activeView?.dataset.nav || viewId;
  navButtons.forEach(button => button.classList.toggle('active', button.dataset.view === activeNav));
}

async function createOrder(event) {
  event.preventDefault();
  formMessage.textContent = '';
  const formData = new FormData(orderForm);
  const clientName = String(formData.get('client_name') || '').trim();
  const client = state.clients.find(item => item.name.toLowerCase() === clientName.toLowerCase()) || state.clients[0];
  try {
    const created = await fetchJson(`${API_URL}/api/orders/`, {
      method: 'POST',
      body: JSON.stringify({
        order_number: null,
        client_id: client.id,
        product_name: String(formData.get('product_name') || ''),
        description: String(formData.get('description') || ''),
        quantity: 1,
        price: Number(formData.get('price') || 0),
        deadline: normalizeDate(formData.get('deadline_text')),
        responsible: String(formData.get('responsible') || ''),
      }),
    });
    formMessage.textContent = `Заказ ${created.order_number} успешно создан`;
    await loadData();
    state.selectedOrderId = created.id;
    await loadStages(created.id);
    renderAll();
    openView('orderCard');
  } catch (error) {
    formMessage.textContent = error.message;
  }
}

async function createUser() {
  if (state.user?.role !== 'admin') return;
  const login = prompt('Логин нового пользователя:');
  if (!login) return;
  const fullName = prompt('ФИО пользователя:');
  if (!fullName) return;
  const roleName = prompt('Роль: manager, warehouse, master, director или admin', 'manager');
  if (!roleName) return;
  try {
    await fetchJson(`${API_URL}/api/users/`, {
      method: 'POST',
      body: JSON.stringify({
        login,
        full_name: fullName,
        email: `${login}@prommebel.local`,
        password: 'demo',
        role_name: roleName,
      }),
    });
    state.users = await fetchJson(`${API_URL}/api/users/`);
    renderUsers();
  } catch (error) {
    alert(error.message);
  }
}

loginForm.addEventListener('submit', login);
logoutButton.addEventListener('click', logout);
orderForm.addEventListener('submit', createOrder);
orderSearch.addEventListener('input', renderOrders);
addUserButton.addEventListener('click', createUser);
navButtons.forEach(button => button.addEventListener('click', () => openView(button.dataset.view)));
openViewButtons.forEach(button => button.addEventListener('click', () => openView(button.dataset.openView)));

if (state.token) {
  loginView.classList.add('hidden');
  appView.classList.remove('hidden');
  loadData();
}
