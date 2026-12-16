import { Suspense } from 'react'
import { Container, Form } from 'react-bootstrap'
import { Link, Navigate, Outlet, useLocation, useNavigate } from 'react-router-dom'
import { switchDemoRole } from '../api/auth'
import { DEMO_ACCOUNTS } from '../constants/demo'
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
  const { user, setUser, ready } = useAuth()
  const navigate = useNavigate()
  const { pathname } = useLocation()
  if (!ready) return <Loading />
  if (!user) return <Navigate to="/login" replace />
  if (user.role !== role) return <Navigate to={`/${user.role}`} replace />

  // Demo aid: jump between the demo accounts without logging out.
  const switchRole = async (e) => {
    const next = await switchDemoRole(e.target.value)
    setUser(next)
    navigate(`/${next.role}`)
  }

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
            <Form.Select size="sm" className="role-switch" aria-label="Demo: switch role" value={role} onChange={switchRole}>
              {DEMO_ACCOUNTS.map((a) => (
                <option key={a.role} value={a.role}>
                  {a.label}
                </option>
              ))}
            </Form.Select>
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
