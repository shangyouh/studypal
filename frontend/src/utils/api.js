/**
 * API 请求工具
 */

const BASE_URL = '/api'

function getToken() {
  return localStorage.getItem('studypal_token')
}

async function request(path, options = {}) {
  const token = getToken()
  const headers = {
    'Content-Type': 'application/json',
    ...(token ? { Authorization: `Bearer ${token}` } : {}),
    ...options.headers,
  }

  const res = await fetch(`${BASE_URL}${path}`, {
    ...options,
    headers,
  })

  if (!res.ok) {
    const error = await res.json().catch(() => ({ detail: '请求失败' }))
    throw new Error(error.detail || `HTTP ${res.status}`)
  }

  return res.json()
}

export const api = {
  // 认证
  register: (data) => request('/auth/register', { method: 'POST', body: JSON.stringify(data) }),
  login: (data) => request('/auth/login', { method: 'POST', body: JSON.stringify(data) }),

  // 学习
  setupGoal: (data) => request('/study/setup-goal', { method: 'POST', body: JSON.stringify(data) }),
  getTodayTasks: () => request('/study/tasks/today'),
  completeTask: (id, data) => request(`/study/tasks/${id}/complete`, { method: 'POST', body: JSON.stringify(data) }),
  checkin: (data) => request('/study/checkin', { method: 'POST', body: JSON.stringify(data) }),
  getDashboard: () => request('/study/dashboard'),

  // 对话
  chat: (message) => request('/chat/', { method: 'POST', body: JSON.stringify({ message }) }),
}
