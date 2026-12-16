// Skeleton handoff (SCRUM-188). While a page's data loads, grey shapes in the page's own layout appear at
// once, so the wait never looks like nothing happened (the Doherty threshold). When the data arrives the
// content replaces them and clears from a soft blur (main.container > * in styles/motion.css).
// variant: "page" (title and panels, the default) or "lines" (a few lines inside a panel).

export function Skeleton({ width, height, className = '' }) {
  return <span className={`skeleton ${className}`} style={{ width, height }} />
}

function Lines({ count = 3 }) {
  return Array.from({ length: count }, (_, i) => <Skeleton key={i} className="skeleton-text" width={`${92 - i * 17}%`} />)
}

export default function Loading({ variant = 'page' }) {
  if (variant === 'lines') {
    return (
      <div role="status" aria-label="Loading">
        <Lines />
      </div>
    )
  }
  return (
    <div className="skeleton-page" role="status" aria-label="Loading">
      <Skeleton className="skeleton-title" />
      <div className="row g-4">
        <div className="col-lg-8 d-grid gap-4">
          <div className="skeleton-panel">
            <Skeleton className="skeleton-text" width="30%" height="1rem" />
            <Lines count={4} />
          </div>
          <div className="skeleton-panel">
            <Skeleton className="skeleton-text" width="25%" height="1rem" />
            <Lines />
          </div>
        </div>
        <div className="col-lg-4">
          <div className="skeleton-panel">
            <Skeleton className="skeleton-text" width="45%" height="1rem" />
            <Lines count={5} />
          </div>
        </div>
      </div>
    </div>
  )
}
