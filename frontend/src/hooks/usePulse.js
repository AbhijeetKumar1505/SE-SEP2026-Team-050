import { useCallback, useRef } from 'react'

// Pulse to confirm (SCRUM-188): put `ref` on the thing that changed and call `pulse()` once the change
// is saved. It glows once in apricot (.pulse-confirm in styles/motion.css).
export default function usePulse() {
  const ref = useRef(null)
  const pulse = useCallback(() => {
    const el = ref.current
    if (!el) return
    el.classList.remove('pulse-confirm')
    void el.offsetWidth // restarts the animation when it pulses twice in a row
    el.classList.add('pulse-confirm')
  }, [])
  return [ref, pulse]
}
