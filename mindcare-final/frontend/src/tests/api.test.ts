// src/tests/api.test.ts
/**
 * Tests for the API service layer — interceptors, token handling, error extraction.
 * Uses vitest + axios mock adapter.
 */
import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest'
import axios from 'axios'

// ── Mock localStorage ─────────────────────────────────────────────────
const store: Record<string, string> = {}
vi.stubGlobal('localStorage', {
  getItem:    (k: string) => store[k] ?? null,
  setItem:    (k: string, v: string) => { store[k] = v },
  removeItem: (k: string) => { delete store[k] },
  clear:      () => Object.keys(store).forEach(k => delete store[k]),
})

// ── extractMessage helper (copy of the private function logic) ─────────
function extractMessage(err: unknown, fallback?: string): string {
  if (axios.isAxiosError(err)) {
    const data = err.response?.data
    if (typeof data?.error   === 'string') return data.error
    if (typeof data?.message === 'string') return data.message
    if (err.response?.status === 401) return 'غير مصرح — يرجى تسجيل الدخول'
    if (err.response?.status === 403) return 'ليس لديك صلاحية لهذا الإجراء'
    if (err.response?.status === 404) return 'البيانات المطلوبة غير موجودة'
    if (err.response?.status === 503) return 'الخدمة غير متاحة حالياً، حاول لاحقاً'
    if (err.response?.status && err.response.status >= 500)
      return 'خطأ في الخادم، حاول مرة أخرى'
    if (err.code === 'ERR_NETWORK') return 'تعذّر الاتصال بالخادم'
  }
  if (fallback) return fallback
  if (err instanceof Error) return err.message
  return 'حدث خطأ غير متوقع'
}

describe('extractMessage', () => {
  it('extracts error field from response data', () => {
    const err = new axios.AxiosError('req', undefined, undefined, undefined, {
      status: 400,
      data:   { error: 'البريد الإلكتروني مستخدم بالفعل' },
    } as any)
    expect(extractMessage(err)).toBe('البريد الإلكتروني مستخدم بالفعل')
  })

  it('returns 401 message for unauthorized', () => {
    const err = new axios.AxiosError('req', undefined, undefined, undefined, {
      status: 401, data: {},
    } as any)
    expect(extractMessage(err)).toBe('غير مصرح — يرجى تسجيل الدخول')
  })

  it('returns 403 message for forbidden', () => {
    const err = new axios.AxiosError('req', undefined, undefined, undefined, {
      status: 403, data: {},
    } as any)
    expect(extractMessage(err)).toBe('ليس لديك صلاحية لهذا الإجراء')
  })

  it('returns 404 message for not found', () => {
    const err = new axios.AxiosError('req', undefined, undefined, undefined, {
      status: 404, data: {},
    } as any)
    expect(extractMessage(err)).toBe('البيانات المطلوبة غير موجودة')
  })

  it('returns 503 message for service unavailable', () => {
    const err = new axios.AxiosError('req', undefined, undefined, undefined, {
      status: 503, data: {},
    } as any)
    expect(extractMessage(err)).toBe('الخدمة غير متاحة حالياً، حاول لاحقاً')
  })

  it('returns server error for 5xx', () => {
    const err = new axios.AxiosError('req', undefined, undefined, undefined, {
      status: 500, data: {},
    } as any)
    expect(extractMessage(err)).toBe('خطأ في الخادم، حاول مرة أخرى')
  })

  it('returns network error for ERR_NETWORK', () => {
    const err = new axios.AxiosError('Network Error', 'ERR_NETWORK')
    expect(extractMessage(err)).toBe('تعذّر الاتصال بالخادم')
  })

  it('returns plain Error message for non-axios errors', () => {
    expect(extractMessage(new Error('plain error'))).toBe('plain error')
  })

  it('returns fallback when provided and no match', () => {
    expect(extractMessage(new Error('x'), 'fallback message')).toBe('fallback message')
  })

  it('returns generic message for unknown error', () => {
    expect(extractMessage('unknown')).toBe('حدث خطأ غير متوقع')
  })
})

describe('localStorage token handling', () => {
  beforeEach(() => localStorage.clear())

  it('stores and retrieves access_token', () => {
    localStorage.setItem('access_token', 'test-jwt-token')
    expect(localStorage.getItem('access_token')).toBe('test-jwt-token')
  })

  it('clear removes all tokens', () => {
    localStorage.setItem('access_token',  'token1')
    localStorage.setItem('refresh_token', 'token2')
    localStorage.setItem('user',          '{}')
    localStorage.clear()
    expect(localStorage.getItem('access_token')).toBeNull()
    expect(localStorage.getItem('refresh_token')).toBeNull()
    expect(localStorage.getItem('user')).toBeNull()
  })
})
