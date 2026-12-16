import { useEffect, useState } from 'react'
import { Button } from 'react-bootstrap'

// Button to progress (SCRUM-188). Pressing it fills the button from the left like a progress bar while
// the work runs (`busy`, such as React Hook Form's isSubmitting), so there is feedback at once. When the
// work finishes, it shows a tick and pulses once, then returns to its label. Pass ok={false} when the
// work failed, so it goes straight back without the tick. The three labels share one spot, so the
// button never changes size.
export default function ProgressButton({
  busy = false,
  ok = true,
  busyLabel,
  doneLabel = 'Done',
  children,
  className = '',
  disabled,
  ...props
}) {
  const [previous, setPrevious] = useState(busy)
  const [done, setDone] = useState(false)
  if (busy !== previous) {
    setPrevious(busy)
    setDone(!busy && ok)
  }
  useEffect(() => {
    if (!done) return undefined
    const timer = setTimeout(() => setDone(false), 1400)
    return () => clearTimeout(timer)
  }, [done])

  const state = busy ? 'busy' : done ? 'done' : 'idle'
  return (
    <Button {...props} className={`btn-progress ${className}`} data-state={state} aria-busy={busy} disabled={disabled || busy}>
      <span className="progress-label">
        <span className="progress-main" aria-hidden={state !== 'idle'}>
          {children}
        </span>
        <span className="progress-alt progress-busy" aria-hidden={state !== 'busy'}>
          {busyLabel ?? children}
        </span>
        <span className="progress-alt progress-done" aria-hidden={state !== 'done'}>
          <i className="bi bi-check2 me-1" />
          {doneLabel}
        </span>
      </span>
    </Button>
  )
}
