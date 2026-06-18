// src/services/api.ts
import axios from 'axios'
import type {
  AuthResponse,
  MoodLogDto,
  MoodInsightDto,
  AssessmentResultDto,
  ChatSessionDto,
  ChatMessageDto,
  RecommendationDto,
  DetoxSummaryDto,
  DashboardDto,
} from '../types'

// ── Request shape types ──────────────────────────────────────────────
interface RegisterData   { fullName: string; email: string; password: string; dateOfBirth?: string; gender?: string }
interface LoginData      { email: string; password: string }
interface LogMoodData    { moodType: string; moodScore: number; notes?: string; tags?: string }
interface SubmitAssessData { code: string; answers: number[] }
interface LogDetoxData   { logDate: string; screenMinutes: number; breaksTaken: number; offlineActivity?: string; notes?: string }
interface CreateDetoxData { dailyScreenGoal: number; breakInterval: number; startDate: string }

const BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:5000/api/v1'

export const api = axios.create({ baseURL: BASE_URL })

// Auto-attach JWT
api.interceptors.request.use(cfg => {
  const token = localStorage.getItem('access_token')
  if (token) cfg.headers.Authorization = `Bearer ${token}`
  return cfg
})

// Auto-refresh on 401
api.interceptors.response.use(
  r => r,
  async err => {
    if (err.response?.status === 401) {
      const refresh = localStorage.getItem('refresh_token')
      if (refresh) {
        try {
          const { data } = await axios.post(`${BASE_URL}/auth/refresh`, { refreshToken: refresh })
          localStorage.setItem('access_token',  data.accessToken)
          localStorage.setItem('refresh_token', data.refreshToken)
          // Keep stored user profile in sync if server returned updated data
          if (data.userId || data.fullName || data.email) {
            const u = { id: data.userId, fullName: data.fullName, email: data.email }
            localStorage.setItem('user', JSON.stringify(u))
          }
          err.config.headers.Authorization = `Bearer ${data.accessToken}`
          return api.request(err.config)
        } catch {
          localStorage.clear()
          window.location.href = '/login'
        }
      }
    }
    return Promise.reject(err)
  }
)

// ── Auth ──────────────────────────────────────
export const authApi = {
  register: (d: RegisterData) => api.post<AuthResponse>('/auth/register', d),
  login:    (d: LoginData)     => api.post<AuthResponse>('/auth/login', d),
  logout:   ()            => api.post('/auth/logout'),
}

// ── Mood ──────────────────────────────────────
export const moodApi = {
  log:      (d: LogMoodData) => api.post<MoodLogDto>('/mood', d),
  insights: (days = 30)   => api.get(`/mood/insights?days=${days}`),
  history:  (page = 1)    => api.get(`/mood/history?page=${page}`),
}

// ── Assessment ────────────────────────────────
export const assessApi = {
  submit:  (d: SubmitAssessData) => api.post<AssessmentResultDto>('/assessment/submit', d),
  history: ()             => api.get('/assessment/history'),
  latest:  (code: string) => api.get(`/assessment/latest/${code}`),
}

// ── Chat ──────────────────────────────────────
export const chatApi = {
  startSession: (title?: string)           => api.post('/chat/sessions', { title }),
  getSessions:  ()                         => api.get('/chat/sessions'),
  getSession:   (id: number)               => api.get(`/chat/sessions/${id}`),
  send:         (id: number, content: str) => api.post(`/chat/sessions/${id}/messages`, { content }),
}

type str = string

// ── Emotion ───────────────────────────────────
export const emotionApi = {
  detect:    (text: string)              => api.post('/emotion/detect', { text }),
  sentiment: (text: string, fd?: object) => api.post('/emotion/sentiment', { text, faceData: fd }),
}

// ── Recommendations ───────────────────────────
export const recsApi = {
  get:      ()         => api.get('/recommendation'),
  generate: ()         => api.post('/recommendation/generate'),
  markRead: (id: number) => api.patch(`/recommendation/${id}/read`),
}

// ── Detox ─────────────────────────────────────
export const detoxApi = {
  createPlan: (d: CreateDetoxData) => api.post('/detox/plan', d),
  logDay:     (d: LogDetoxData)     => api.post('/detox/log', d),
  summary:    ()       => api.get('/detox/summary'),
}

// ── Dashboard ─────────────────────────────────
export const dashboardApi = {
  get: () => api.get('/dashboard'),
}

// ── Settings ──────────────────────────────────
export const settingsApi = {
  getApiKey:    ()                   => api.get('/settings/apikey'),
  saveApiKey:   (apiKey: string)     => api.post('/settings/apikey', { apiKey }),
  deleteApiKey: ()                   => api.delete('/settings/apikey'),
}

// ════════════════════════════════════════════════════════════════════
//  Direct AI-service calls (port 8000) — Task 1 & Task 3
// ════════════════════════════════════════════════════════════════════
const AI_URL = import.meta.env.VITE_AI_URL || 'http://localhost:8000'

export const aiService = axios.create({ baseURL: `${AI_URL}/api/v1` })

// Task 1 — mood-based books & movies
export const mediaRecsApi = {
  get: (mood: string, limit = 6) =>
    aiService.get('/media-recommendations', { params: { mood, limit } }),
}

// Task 3 — screen-time addiction analysis
export interface AddictionInput {
  daily_screen_time:  number
  social_media_usage: number
  total_app_usage:    number
  number_of_apps:     number
  productivity_usage: number
  gaming_usage:       number
  age:                number
}
export const addictionApi = {
  analyze: (data: AddictionInput) => aiService.post('/addiction/analyze', data),
}
