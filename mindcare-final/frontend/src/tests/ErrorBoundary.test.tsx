// src/tests/ErrorBoundary.test.tsx
import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest'
import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { ErrorBoundary } from '@/components/ErrorBoundary'

// A component that throws on demand
function Bomb({ shouldThrow }: { shouldThrow: boolean }) {
  if (shouldThrow) throw new Error('قنبلة اختبار')
  return <div>محتوى طبيعي</div>
}

// Suppress React's error output in test console
const suppressConsole = () => {
  const spy = vi.spyOn(console, 'error').mockImplementation(() => {})
  return () => spy.mockRestore()
}

describe('ErrorBoundary', () => {
  let restoreConsole: () => void

  beforeEach(() => { restoreConsole = suppressConsole() })
  afterEach(()  => { restoreConsole() })

  it('renders children when there is no error', () => {
    render(
      <ErrorBoundary>
        <Bomb shouldThrow={false} />
      </ErrorBoundary>
    )
    expect(screen.getByText('محتوى طبيعي')).toBeInTheDocument()
  })

  it('renders fallback UI when a child throws', () => {
    render(
      <ErrorBoundary>
        <Bomb shouldThrow={true} />
      </ErrorBoundary>
    )
    expect(screen.getByText('حدث خطأ غير متوقع')).toBeInTheDocument()
    expect(screen.getByText('قنبلة اختبار')).toBeInTheDocument()
  })

  it('shows a reload button in fallback UI', () => {
    render(
      <ErrorBoundary>
        <Bomb shouldThrow={true} />
      </ErrorBoundary>
    )
    expect(screen.getByRole('button', { name: /إعادة تحميل/i })).toBeInTheDocument()
  })

  it('fallback has role=alert for accessibility', () => {
    render(
      <ErrorBoundary>
        <Bomb shouldThrow={true} />
      </ErrorBoundary>
    )
    expect(screen.getByRole('alert')).toBeInTheDocument()
  })

  it('reload button calls window.location.reload', async () => {
    const reloadMock = vi.fn()
    Object.defineProperty(window, 'location', {
      value: { reload: reloadMock },
      writable: true,
    })

    render(
      <ErrorBoundary>
        <Bomb shouldThrow={true} />
      </ErrorBoundary>
    )

    await userEvent.click(screen.getByRole('button', { name: /إعادة تحميل/i }))
    expect(reloadMock).toHaveBeenCalledOnce()
  })
})
