// ===== LocalStorage 키 =====
const AUTH_KEYS = {
  FLAG: 'is_logged_in',
  EMAIL: 'user_email',
  USERS: 'users', // [{ name, email, password }]
};

// ===== 상태 확인 =====
function isLoggedIn() {
  const v = localStorage.getItem(AUTH_KEYS.FLAG);
  return v === true || v === 'true';
}
function getUserEmail() {
  return localStorage.getItem(AUTH_KEYS.EMAIL) || '';
}

// ===== 사용자 DB (localStorage) =====
function _getUsersRaw() {
  try { return JSON.parse(localStorage.getItem(AUTH_KEYS.USERS)) || []; }
  catch { return []; }
}
function _setUsersRaw(list) {
  localStorage.setItem(AUTH_KEYS.USERS, JSON.stringify(list));
}
function userExists(email) {
  const users = _getUsersRaw();
  return users.some(u => (u.email || '').toLowerCase() === email.toLowerCase());
}
function registerUser({ name, email, password }) {
  const users = _getUsersRaw();
  if (users.some(u => u.email.toLowerCase() === email.toLowerCase())) {
    throw new Error('이미 가입된 이메일');
  }
  users.push({ name, email, password });
  _setUsersRaw(users);
  return true;
}
function validateLogin(email, password) {
  const users = _getUsersRaw();
  const u = users.find(u => (u.email || '').toLowerCase() === email.toLowerCase());
  return !!(u && u.password === password);
}

// ===== 세션 처리 =====
function login(email) {
  localStorage.setItem(AUTH_KEYS.FLAG, 'true'); // 문자열로 통일
  localStorage.setItem(AUTH_KEYS.EMAIL, email);
}
function logout() {
  localStorage.setItem(AUTH_KEYS.FLAG, 'false');
  localStorage.removeItem(AUTH_KEYS.EMAIL);
}
function requireAuth({ redirectTo = 'index.html' } = {}) {
  if (!isLoggedIn()) {
    alert('로그인이 필요합니다.');
    window.location.href = redirectTo;
  }
}
