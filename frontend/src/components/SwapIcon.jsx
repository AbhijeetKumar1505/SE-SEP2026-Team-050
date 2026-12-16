// Cross-fade icons with blur (SCRUM-188): two Bootstrap icons share one spot. When `on` changes, the
// old icon blurs away as the new one sharpens, so the change reads as one icon changing state.
export default function SwapIcon({ on, from, to, className = '' }) {
  return (
    <span className={`swap-icon ${className}`} data-on={on ? 'true' : 'false'} aria-hidden="true">
      <i className={`bi ${from} swap-from`} />
      <i className={`bi ${to} swap-to`} />
    </span>
  )
}
