import { useRef } from 'react'
import { Tabs } from 'react-bootstrap'
import useGlide from '../hooks/useGlide'

// React Bootstrap's Tabs as a pill track whose sky pill glides to the tab that was chosen (SCRUM-188).
// Takes the same props and <Tab> children as Tabs.
export default function GlideTabs(props) {
  const wrapper = useRef(null)
  useGlide(wrapper, '.nav-tabs')
  return (
    <div ref={wrapper}>
      <Tabs {...props} />
    </div>
  )
}
