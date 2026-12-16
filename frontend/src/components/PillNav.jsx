import { useRef } from 'react'
import { NavLink, useLocation } from 'react-router-dom'
import useGlide from '../hooks/useGlide'

// A role's navigation as a pill track. The sky pill glides to the page that was opened (SCRUM-188).
// links = [[path, label, pages under it]]
export default function PillNav({ links, label = 'Main' }) {
  const track = useRef(null)
  const { pathname } = useLocation()
  useGlide(track)
  const under = (pages = []) => pages.some((page) => pathname.startsWith(page))
  return (
    <nav aria-label={label} className="flex-grow-1 d-flex">
      <ul ref={track} className="pill-nav">
        {links.map(([to, text, pages]) => (
          <li key={to}>
            <NavLink to={to} end className={({ isActive }) => (isActive || under(pages) ? 'active' : undefined)}>
              {text}
            </NavLink>
          </li>
        ))}
      </ul>
    </nav>
  )
}
