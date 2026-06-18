// src/tests/useAsyncMap.test.ts
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { renderHook, act } from '@testing-library/react'
import { useAsyncMap } from '@/hooks/useAsync'

vi.mock('react-hot-toast', () => ({
  default: { success: vi.fn(), error: vi.fn() },
}))

describe('useAsyncMap', () => {
  beforeEach(() => vi.clearAllMocks())

  it('starts with all states empty', () => {
    const { result } = renderHook(() => useAsyncMap())
    expect(result.current.loading('any-key')).toBe(false)
    expect(result.current.error('any-key')).toBeNull()
  })

  it('tracks loading per key independently', async () => {
    const { result } = renderHook(() => useAsyncMap())

    let resolve1!: (v: string) => void
    let resolve2!: (v: string) => void
    const p1 = new Promise<string>(r => { resolve1 = r })
    const p2 = new Promise<string>(r => { resolve2 = r })

    act(() => {
      result.current.run('op1', () => p1)
      result.current.run('op2', () => p2)
    })

    expect(result.current.loading('op1')).toBe(true)
    expect(result.current.loading('op2')).toBe(true)

    await act(async () => { resolve1('done') })
    expect(result.current.loading('op1')).toBe(false)
    expect(result.current.loading('op2')).toBe(true)  // still loading

    await act(async () => { resolve2('done') })
    expect(result.current.loading('op2')).toBe(false)
  })

  it('sets error only for failing key', async () => {
    const { result } = renderHook(() => useAsyncMap())

    await act(async () => {
      await result.current.run('ok',   () => Promise.resolve('good'))
      await result.current.run('fail', () => Promise.reject(new Error('خطأ')))
    })

    expect(result.current.error('ok')).toBeNull()
    expect(result.current.error('fail')).toBe('خطأ')
  })

  it('clearError clears only the target key', async () => {
    const { result } = renderHook(() => useAsyncMap())

    await act(async () => {
      await result.current.run('a', () => Promise.reject(new Error('err-a')))
      await result.current.run('b', () => Promise.reject(new Error('err-b')))
    })

    act(() => { result.current.clearError('a') })

    expect(result.current.error('a')).toBeNull()
    expect(result.current.error('b')).toBe('err-b')
  })

  it('returns resolved value from run', async () => {
    const { result } = renderHook(() => useAsyncMap())
    let returnValue: number | undefined

    await act(async () => {
      returnValue = await result.current.run('fetch', () => Promise.resolve(99))
    })

    expect(returnValue).toBe(99)
  })
})
