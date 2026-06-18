// src/tests/useAsync.test.ts
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { renderHook, act } from '@testing-library/react'
import { useAsync } from '@/hooks/useAsync'

// Mock react-hot-toast
vi.mock('react-hot-toast', () => ({
  default: {
    success: vi.fn(),
    error:   vi.fn(),
  },
}))

describe('useAsync', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  it('starts with loading=false and error=null', () => {
    const { result } = renderHook(() => useAsync())
    expect(result.current.loading).toBe(false)
    expect(result.current.error).toBeNull()
  })

  it('sets loading=true while running', async () => {
    const { result } = renderHook(() => useAsync())
    let resolvePromise!: (v: string) => void
    const promise = new Promise<string>(res => { resolvePromise = res })

    act(() => { result.current.run(() => promise) })
    expect(result.current.loading).toBe(true)

    await act(async () => { resolvePromise('done') })
    expect(result.current.loading).toBe(false)
  })

  it('returns the resolved value', async () => {
    const { result } = renderHook(() => useAsync())
    let returnValue: string | undefined

    await act(async () => {
      returnValue = await result.current.run(() => Promise.resolve('hello'))
    })

    expect(returnValue).toBe('hello')
    expect(result.current.error).toBeNull()
  })

  it('sets error on rejection', async () => {
    const { result } = renderHook(() => useAsync())

    await act(async () => {
      await result.current.run(() => Promise.reject(new Error('something broke')))
    })

    expect(result.current.error).toBe('something broke')
    expect(result.current.loading).toBe(false)
  })

  it('calls onSuccess callback', async () => {
    const { result } = renderHook(() => useAsync())
    const onSuccess = vi.fn()

    await act(async () => {
      await result.current.run(() => Promise.resolve(42), { onSuccess })
    })

    expect(onSuccess).toHaveBeenCalledWith(42)
  })

  it('calls onError callback on failure', async () => {
    const { result } = renderHook(() => useAsync())
    const onError = vi.fn()

    await act(async () => {
      await result.current.run(() => Promise.reject(new Error('oops')), { onError })
    })

    expect(onError).toHaveBeenCalled()
  })

  it('clears error with clearError()', async () => {
    const { result } = renderHook(() => useAsync())

    await act(async () => {
      await result.current.run(() => Promise.reject(new Error('fail')))
    })
    expect(result.current.error).not.toBeNull()

    act(() => { result.current.clearError() })
    expect(result.current.error).toBeNull()
  })
})
