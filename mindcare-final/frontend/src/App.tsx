// src/App.tsx
import { Suspense, lazy } from 'react'
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom'
import { Toaster } from 'react-hot-toast'
import { AuthProvider, useAuth } from './context/AuthContext'
import { ErrorBoundary } from './components/ErrorBoundary'
import Sidebar from './components/layout/Sidebar'

// ── Lazy-loaded pages (code splitting — each page is a separate chunk) ──
const Landing        = lazy(() => import('./pages/Landing'))
const Login          = lazy(() => import('./pages/Auth').then(m => ({ default: m.default })))
const Register       = lazy(() => import('./pages/Auth').then(m => ({ default: m.Register })))
const Dashboard      = lazy(() => import('./pages/Dashboard').then(m => ({ default: m.default })))
const Chat           = lazy(() => import('./pages/Chat'))
const Assessments    = lazy(() => import('./pages/Assessments'))
const MoodJournal    = lazy(() => import('./pages/MoodJournal'))
const Statistics     = lazy(() => import('./pages/Statistics'))
const Recommendations = lazy(() => import('./pages/Recommendations'))
const Detox          = lazy(() => import('./pages/Detox'))
const Crisis         = lazy(() => import('./pages/Crisis'))
const Settings       = lazy(() => import('./pages/Settings'))
const SentimentPage  = lazy(() => import('./pages/Sentiment'))

// ── Page loading spinner ──────────────────────────────────────────────
function PageLoader() {
  return (
    <div
      className="flex-1 flex items-center justify-center"
      role="status"
      aria-label="جارٍ تحميل الصفحة"
    >
      <div
        className="w-10 h-10 border-4 border-purple-200 border-t-purple-600 rounded-full animate-spin"
        aria-hidden="true"
      />
    </div>
  )
}

// ── Route guards ──────────────────────────────────────────────────────

/** Redirects logged-in users away from public pages (/, /login, /register) */
function GuestOnly({ children }: { children: React.ReactNode }) {
  const { user, loading } = useAuth()
  if (loading) return <PageLoader />
  return !user ? <>{children}</> : <Navigate to="/dashboard" replace />
}

/** Redirects unauthenticated users to /login */
function Protected({ children }: { children: React.ReactNode }) {
  const { user, loading } = useAuth()
  if (loading) return <PageLoader />
  return user ? <>{children}</> : <Navigate to="/login" replace />
}

function AppShell({ children }: { children: React.ReactNode }) {
  return (
    <div
      className="flex h-screen bg-[#FBF9FF] overflow-hidden"
      dir="rtl"
      lang="ar"
    >
      <Sidebar />
      {/* Main content landmark for screen readers */}
      <main
        id="main-content"
        className="flex-1 flex flex-col overflow-hidden"
        aria-label="المحتوى الرئيسي"
        tabIndex={-1}
      >
        {children}
      </main>
    </div>
  )
}

function ProtectedPage({ page }: { page: React.ReactNode }) {
  return (
    <Protected>
      <AppShell>
        <Suspense fallback={<PageLoader />}>
          {page}
        </Suspense>
      </AppShell>
    </Protected>
  )
}

export default function App() {
  return (
    <ErrorBoundary>
      <AuthProvider>
        <BrowserRouter>
          <Toaster
            position="top-center"
            toastOptions={{
              style: { fontFamily: 'Cairo', direction: 'rtl' },
              // Accessible: screen readers will announce toasts
              ariaProps: { role: 'status', 'aria-live': 'polite' },
            }}
          />
          {/* Skip-to-main link for keyboard users */}
          <a
            href="#main-content"
            className="sr-only focus:not-sr-only focus:absolute focus:top-2 focus:left-2 focus:z-50 focus:px-4 focus:py-2 focus:bg-purple-600 focus:text-white focus:rounded"
          >
            انتقل إلى المحتوى الرئيسي
          </a>

          <Routes>
            {/* ── Landing page (shown only to guests) ── */}
            <Route
              path="/"
              element={
                <GuestOnly>
                  <Suspense fallback={<PageLoader />}>
                    <Landing />
                  </Suspense>
                </GuestOnly>
              }
            />

            {/* ── Public auth routes ── */}
            <Route path="/login"    element={<GuestOnly><Suspense fallback={<PageLoader />}><Login /></Suspense></GuestOnly>} />
            <Route path="/register" element={<GuestOnly><Suspense fallback={<PageLoader />}><Register /></Suspense></GuestOnly>} />

            {/* ── Protected routes ── */}
            <Route path="/dashboard"   element={<ProtectedPage page={<Dashboard />} />} />
            <Route path="/chat"        element={<ProtectedPage page={<Chat />} />} />
            <Route path="/assessments" element={<ProtectedPage page={<Assessments />} />} />
            <Route path="/mood"        element={<ProtectedPage page={<MoodJournal />} />} />
            <Route path="/sentiment"   element={<ProtectedPage page={<SentimentPage />} />} />
            <Route path="/stats"       element={<ProtectedPage page={<Statistics />} />} />
            <Route path="/recs"        element={<ProtectedPage page={<Recommendations />} />} />
            <Route path="/detox"       element={<ProtectedPage page={<Detox />} />} />
            <Route path="/crisis"      element={<ProtectedPage page={<Crisis />} />} />
            <Route path="/settings"    element={<ProtectedPage page={<Settings />} />} />

            {/* ── Catch-all ── */}
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </BrowserRouter>
      </AuthProvider>
    </ErrorBoundary>
  )
}
