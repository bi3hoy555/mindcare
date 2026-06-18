// src/hooks/useApi.ts
import { useState, useCallback } from 'react'

export function useApi<T>(
  apiFn: (...args: any[]) => Promise<{ data: T }>,
  opts: { immediate?: boolean } = {}
) {
  const [data,    setData]    = useState<T | null>(null)
  const [loading, setLoading] = useState(false)
  const [error,   setError]   = useState<string | null>(null)

  const execute = useCallback(async (...args: any[]) => {
    setLoading(true); setError(null)
    try {
      const res = await apiFn(...args)
      setData(res.data)
      return res.data
    } catch (e: any) {
      const msg = e.response?.data?.error || e.message || 'حدث خطأ'
      setError(msg)
      throw e
    } finally {
      setLoading(false)
    }
  }, [apiFn])

  return { data, loading, error, execute }
}
