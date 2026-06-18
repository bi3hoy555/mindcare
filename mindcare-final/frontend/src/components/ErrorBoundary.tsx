// src/components/ErrorBoundary.tsx
import { Component, type ReactNode } from 'react'

interface Props  { children: ReactNode }
interface State  { hasError: boolean; error: Error | null }

export class ErrorBoundary extends Component<Props, State> {
  constructor(props: Props) {
    super(props)
    this.state = { hasError: false, error: null }
  }

  static getDerivedStateFromError(error: Error): State {
    return { hasError: true, error }
  }

  componentDidCatch(error: Error, info: { componentStack: string }) {
    // In production, send to error tracking service (e.g. Sentry)
    console.error('[ErrorBoundary]', error, info)
  }

  render() {
    if (!this.state.hasError) return this.props.children

    return (
      <div
        className="min-h-screen flex items-center justify-center bg-[#FBF9FF]"
        role="alert"
        aria-live="assertive"
        aria-atomic="true"
      >
        <div className="text-center max-w-md p-8">
          <span className="text-6xl mb-4 block" aria-hidden="true">⚠️</span>
          <h2 className="text-xl font-bold text-gray-800 mb-2">
            حدث خطأ غير متوقع
          </h2>
          <p className="text-gray-500 text-sm mb-6">
            {this.state.error?.message ?? 'خطأ غير معروف'}
          </p>
          <button
            onClick={() => window.location.reload()}
            aria-label="إعادة تحميل الصفحة"
            className="px-6 py-2 bg-purple-600 text-white rounded-lg text-sm font-medium
                       hover:bg-purple-700 transition-colors
                       focus:outline-none focus:ring-2 focus:ring-purple-400 focus:ring-offset-2"
          >
            إعادة تحميل
          </button>
        </div>
      </div>
    )
  }
}
