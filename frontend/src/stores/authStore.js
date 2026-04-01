/**
 * 全局状态管理 — 用户认证 & 应用数据
 */

import { create } from 'zustand'
import { api } from '../utils/api'

export const useAuthStore = create((set) => ({
  user: null,
  token: localStorage.getItem('studypal_token'),
  isLoggedIn: !!localStorage.getItem('studypal_token'),

  login: async (username, password) => {
    const data = await api.login({ username, password })
    localStorage.setItem('studypal_token', data.access_token)
    set({ token: data.access_token, isLoggedIn: true })
  },

  register: async (username, email, password) => {
    await api.register({ username, email, password })
    // 注册后自动登录
    const data = await api.login({ username, password })
    localStorage.setItem('studypal_token', data.access_token)
    set({ token: data.access_token, isLoggedIn: true })
  },

  logout: () => {
    localStorage.removeItem('studypal_token')
    set({ user: null, token: null, isLoggedIn: false })
  },

  setUser: (user) => set({ user }),
}))

export const useDashboardStore = create((set) => ({
  dashboard: null,
  loading: false,
  error: null,

  fetchDashboard: async () => {
    set({ loading: true, error: null })
    try {
      const data = await api.getDashboard()
      set({ dashboard: data, loading: false })
    } catch (err) {
      set({ error: err.message, loading: false })
    }
  },
}))
