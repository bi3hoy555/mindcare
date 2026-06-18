// src/hooks/useAsync.ts
/**
 * useAsync — centralized async state management.
 *
 * Replaces scattered setSaving/setLoading + silent catch blocks.
 * Every async call now:
 *   1. Sets loading = true
 *   2. Clears previous error
 *   3. On failure → sets error + shows toast (no silent swallowing)
 *   4. Always resets loading in finally
 *
 * Usage:
 *   const { run, loading, error } = useAsync()
 *   await run(() => moodApi.log(form), { success: 'تم الحفظ ✅' })
 */

import { useState, useCallback } from 'react'
import toast from 'react-hot-toast'
import axios from 'axios'

interface RunOptions {
  /** Toast shown on success — omit to skip */
  success?: string
  /** Override the default error toast message */
  errorMsg?: string
  /** Called after success (receives return value) */
  onSuccess?: (data: any) => void
  /** Called after error */
  onError?: (err: unknown) => void
}

interface AsyncState {
  loading: boolean
  error: string | null
}

export function useAsync() {
  const [state, setState] = useState<AsyncState>({ loading: false, error: null })

  const run = useCallback(async <T>(
    fn: () => Promise<T>,
    opts: RunOptions = {}
  ): Promise<T | undefined> => {
    setState({ loading: true, error: null })
    try {
      const result = await fn()
      if (opts.success) toast.success(opts.success)
      opts.onSuccess?.(result)
      setState({ loading: false, error: null })
      return result
    } catch (err: unknown) {
      // Extract meaningful message from Axios errors or plain errors
      const message = extractMessage(err, opts.errorMsg)
      setState({ loading: false, error: message })
      toast.error(message)
      opts.onError?.(err)
      return undefined
    }
  }, [])

  const clearError = useCallback(() => {
    setState(s => ({ ...s, error: null }))
  }, [])

  return { ...state, run, clearError }
}

// ── Multiple independent async states ────────────────────────────────
/**
 * useAsyncMap — when a component has multiple independent async operations
 * (e.g. "save" and "generate" on the same page).
 *
 * Usage:
 *   const { run, loading } = useAsyncMap()
 *   run('save',     () => moodApi.log(form),    { success: 'تم' })
 *   run('generate', () => recsApi.generate(),   { success: 'جاهز' })
 *   loading('save')     // → boolean
 */
export function useAsyncMap() {
  const [states, setStates] = useState<Record<string, AsyncState>>({})

  const run = useCallback(async <T>(
    key: string,
    fn: () => Promise<T>,
    opts: RunOptions = {}
  ): Promise<T | undefined> => {
    setStates(s => ({ ...s, [key]: { loading: true, error: null } }))
    try {
      const result = await fn()
      if (opts.success) toast.success(opts.success)
      opts.onSuccess?.(result)
      setStates(s => ({ ...s, [key]: { loading: false, error: null } }))
      return result
    } catch (err: unknown) {
      const message = extractMessage(err, opts.errorMsg)
      setStates(s => ({ ...s, [key]: { loading: false, error: message } }))
      toast.error(message)
      opts.onError?.(err)
      return undefined
    }
  }, [])

  const loading    = useCallback((key: string) => states[key]?.loading ?? false, [states])
  const error      = useCallback((key: string) => states[key]?.error ?? null, [states])
  const clearError = useCallback((key: string) => {
    setStates(s => ({ ...s, [key]: { ...s[key], error: null } }))
  }, [])

  return { run, loading, error, clearError }
}

// ── Helper ────────────────────────────────────────────────────────────
function extractMessage(err: unknown, fallback?: string): string {
  if (axios.isAxiosError(err)) {
    // Server returned structured error
    const data = err.response?.data
    if (typeof data?.error   === 'string') return data.error
    if (typeof data?.message === 'string') return data.message
    if (typeof data?.detail  === 'string') return data.detail
    // HTTP status fallbacks
    if (err.response?.status === 401) return 'غير مصرح — يرجى تسجيل الدخول'
    if (err.response?.status === 403) return 'ليس لديك صلاحية لهذا الإجراء'
    if (err.response?.status === 404) return 'البيانات المطلوبة غير موجودة'
    if (err.response?.status === 422) return 'البيانات المُدخلة غير صحيحة'
    if (err.response?.status === 503) return 'الخدمة غير متاحة حالياً، حاول لاحقاً'
    if (err.response?.status && err.response.status >= 500) return 'خطأ في الخادم، حاول مرة أخرى'
    if (err.code === 'ECONNABORTED') return 'انتهى وقت الاتصال، تحقق من الإنترنت'
    if (err.code === 'ERR_NETWORK')  return 'تعذّر الاتصال بالخادم'
  }
  if (fallback) return fallback
  if (err instanceof Error) return err.message
  return 'حدث خطأ غير متوقع'
}
