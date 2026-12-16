import { useEffect } from 'react'
import { Dropdown } from 'react-bootstrap'
import { Link, useLocation } from 'react-router-dom'
import { getNotifications, markNotificationRead } from '../api/notifications'
import useFetch from '../hooks/useFetch'
import SwapIcon from './SwapIcon'

// Bell with a count and a list of what needs attention. Refreshes on navigation and when opened.
// When something new arrives, the outline bell cross-fades into a filled one.
export default function NotificationBell({ role }) {
  const { pathname } = useLocation()
  const [items, reload] = useFetch(getNotifications, role)
  useEffect(() => {
    reload()
  }, [pathname, reload])
  const count = items?.length ?? 0
  return (
    <Dropdown align="end" onToggle={(open) => open && reload()}>
      <Dropdown.Toggle
        variant="link"
        bsPrefix="icon-button"
        className="position-relative border-0 p-0"
        aria-label={count ? `Notifications, ${count} new` : 'Notifications'}
      >
        <SwapIcon on={count > 0} from="bi-bell" to="bi-bell-fill" />
        {count > 0 && <span className="count">{count}</span>}
      </Dropdown.Toggle>
      <Dropdown.Menu className="notification-menu">
        <Dropdown.Header>Notifications</Dropdown.Header>
        {count === 0 && <Dropdown.ItemText className="text-muted">You’re all caught up.</Dropdown.ItemText>}
        {items?.map((n) => (
          <Dropdown.Item
            key={n.id}
            as={Link}
            to={n.to}
            className="text-wrap"
            onClick={() => markNotificationRead(n.id).then(reload, () => {})}
          >
            {n.text}
          </Dropdown.Item>
        ))}
      </Dropdown.Menu>
    </Dropdown>
  )
}
