import { BRAND } from '../constants/brand'

// The mark: two speech bubbles, a student's (apricot) and a mentor's (sky), in one conversation.
// Each bubble's square corner is where it speaks from, as in the homepage's hero.
export function BrandMark({ className = 'brand-mark' }) {
  return (
    <svg className={className} viewBox="0 0 40 40" aria-hidden="true" focusable="false">
      <path d="M22 5h11.5A2.5 2.5 0 0 1 36 7.5V16a8 8 0 0 1-8 8h-6a8 8 0 0 1-8-8v-3a8 8 0 0 1 8-8Z" fill="#8db9f0" />
      <path
        d="M12 15.5h6.5a8 8 0 0 1 8 8V27a8 8 0 0 1-8 8H6.5A2.5 2.5 0 0 1 4 32.5v-9a8 8 0 0 1 8-8Z"
        fill="#f5b69e"
        stroke="#fff"
        strokeWidth="2.5"
      />
    </svg>
  )
}

export default function Brand() {
  return (
    <span className="brand">
      <BrandMark />
      <span className="brand-name">{BRAND.name}</span>
    </span>
  )
}
