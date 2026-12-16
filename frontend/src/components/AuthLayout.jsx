import { Link } from 'react-router-dom'
import Brand from './Brand'
import Conversation from './Conversation'

// Frame for the pre-login pages: the form on the left, and on wide screens a still picture of what the
// platform is for on the right. `action` is the one button in the top bar, such as "Create an account".
export default function AuthLayout({ action, children }) {
  return (
    <div className="auth-page app-shell">
      <a className="skip-link" href="#main">
        Skip to content
      </a>
      <div className="auth-main">
        <div className="auth-top">
          <Link to="/" className="text-decoration-none" aria-label="IITM BS Mentoring, home">
            <Brand />
          </Link>
          {action}
        </div>
        <main id="main" tabIndex={-1} className="auth-card">
          {children}
        </main>
      </div>
      <aside className="auth-aside" aria-hidden="true">
        <div>
          <Conversation
            photo="desk"
            student={{ text: 'Which electives help most for a data analyst role?', meta: 'A student’s problem' }}
            mentor={{ text: 'Take Business Analytics, then build one dashboard project. Let’s plan it.', meta: 'A mentor’s next step' }}
          />
          <p className="auth-aside-quote">Mentors are IITM BS graduates who have been where you are.</p>
        </div>
      </aside>
    </div>
  )
}
