import { Dropdown } from 'react-bootstrap'
import { useNavigate } from 'react-router-dom'
import { ROLE_LABELS } from '../constants/nav'
import { useAuth } from '../context/useAuth'
import { initials } from '../utils/format'

// Avatar and name; the menu holds Log out.
export default function UserMenu() {
  const { user, logout } = useAuth()
  const navigate = useNavigate()
  const role = ROLE_LABELS[user.role]
  return (
    <Dropdown align="end">
      <Dropdown.Toggle variant="link" bsPrefix="user-toggle" className="border-0" aria-label={`Account: ${user.name}, ${role}`}>
        <span className="avatar">{initials(user.name)}</span>
        <span className="user-text text-start lh-sm">
          <strong className="d-block">{user.name}</strong>
          <small className="text-muted">{user.roll ? `${role}, ${user.roll}` : role}</small>
        </span>
      </Dropdown.Toggle>
      <Dropdown.Menu>
        <Dropdown.Item
          onClick={async () => {
            await logout()
            navigate('/login')
          }}
        >
          <i className="bi bi-box-arrow-right me-2" />
          Log out
        </Dropdown.Item>
      </Dropdown.Menu>
    </Dropdown>
  )
}
