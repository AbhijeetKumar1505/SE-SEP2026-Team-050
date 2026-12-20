import { Suspense } from 'react'
import { Container } from 'react-bootstrap'
import { Link, Navigate, Outlet, useLocation } from 'react-router-dom'
import { NAV_LINKS } from '../constants/nav'
import { useAuth } from '../context/useAuth'
import Brand from './Brand'
import ErrorBoundary from './ErrorBoundary'
import Loading from './Loading'
import NotificationBell from './NotificationBell'
import PillNav from './PillNav'
import UserMenu from './UserMenu'

// Shell for one role: sends visitors to login and other roles to their own home.
// Each page's code loads when it is first opened; meanwhile its skeleton shows (Suspense).
export default function AppLayout({ role }) {
  const { user, ready } = useAuth()
  const { pathname } = useLocation()
  if (!ready) return <Loading />
  if (!user) return <Navigate to="/login" replace />
  if (user.role !== role) return <Navigate to={`/${user.role}`} replace />

  return (
    <div className="app-shell">
      <a className="skip-link" href="#main">
        Skip to content
      </a>
      <header className="app-header">
        <Container>
          <Link to={`/${role}`} className="text-decoration-none" aria-label="IITM BS Mentoring, home">
            <Brand />
          </Link>
          <PillNav links={NAV_LINKS[role]} />
          <div className="header-tools">
            <ErrorBoundary fallback={null}>
              <NotificationBell role={role} />
            </ErrorBoundary>
            <UserMenu />
          </div>
        </Container>
      </header>
      <Container as="main" id="main" tabIndex={-1}>
        <ErrorBoundary key={pathname}>
          <Suspense fallback={<Loading />}>
            <Outlet />
          </Suspense>
        </ErrorBoundary>
      </Container>
    </div>
  )
}
