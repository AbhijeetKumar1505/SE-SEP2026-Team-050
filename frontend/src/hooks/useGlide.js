import { useLayoutEffect } from 'react'

// Tap pill glide (SCRUM-188): one pill slides under whichever item in a track is `.active`.
// The track draws the pill as its ::before (see .glide in styles/motion.css); this hook only measures.
// It follows the active item when the route or tab changes (a class change) and when the track resizes.
// `selector` picks the track inside `ref`, for components that render their own markup, such as Tabs.
export default function useGlide(ref, selector) {
  useLayoutEffect(() => {
    const track = selector ? ref.current?.querySelector(selector) : ref.current
    if (!track) return undefined
    track.classList.add('glide')
    let first = true

    const place = () => {
      const active = track.querySelector('.active')
      if (!active) {
        track.classList.remove('glide-ready')
        return
      }
      const box = track.getBoundingClientRect()
      const item = active.getBoundingClientRect()
      track.style.setProperty('--glide-x', `${item.left - box.left - track.clientLeft + track.scrollLeft}px`)
      track.style.setProperty('--glide-w', `${item.width}px`)
      track.style.setProperty('--glide-top', `${item.top - box.top - track.clientTop}px`)
      track.style.setProperty('--glide-h', `${item.height}px`)
      // The first placement jumps straight there; only later changes glide.
      track.classList.toggle('glide-instant', first)
      track.classList.add('glide-ready')
      // A track that scrolls (on a phone) brings the active item into view; only the track moves,
      // never the page.
      const left = active.offsetLeft - track.clientLeft
      if (left < track.scrollLeft || left + active.offsetWidth > track.scrollLeft + track.clientWidth) {
        track.scrollTo({ left: Math.max(0, left - 16), behavior: first ? 'auto' : 'smooth' })
      }
      first = false
    }

    place()
    const onMutation = (records) => {
      if (records.some((r) => r.target !== track)) place()
    }
    const mutations = new MutationObserver(onMutation)
    mutations.observe(track, { subtree: true, attributes: true, attributeFilter: ['class'] })
    const resizes = new ResizeObserver(() => place())
    resizes.observe(track)
    return () => {
      mutations.disconnect()
      resizes.disconnect()
    }
  }, [ref, selector])
}
