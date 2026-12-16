import { Button, Container } from 'react-bootstrap'
import { Link } from 'react-router-dom'
import Brand from '../components/Brand'
import EmptyState from '../components/EmptyState'

// An address that leads nowhere: say so, and offer the way back.
export default function NotFound() {
  return (
    <div className="app-shell">
      <Container as="header" className="home-header">
        <Link to="/" className="text-decoration-none" aria-label="IITM BS Mentoring, home">
          <Brand />
        </Link>
      </Container>
      <Container as="main" id="main" className="py-5" style={{ maxWidth: '40rem' }}>
        <h1 className="h3 mb-3">Page not found</h1>
        <EmptyState
          art="conversation"
          title="Nothing lives at this address"
          action={
            <Button as={Link} to="/">
              Go to your home page
            </Button>
          }
        >
          Check the link, or start again from your home page.
        </EmptyState>
      </Container>
    </div>
  )
}
