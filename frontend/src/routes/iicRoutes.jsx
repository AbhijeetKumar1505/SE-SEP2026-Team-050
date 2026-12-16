/* eslint-disable react-refresh/only-export-components -- page modules load on demand; this file only declares routes */
import { lazy } from 'react'
import { Route } from 'react-router-dom'
import AppLayout from '../components/AppLayout'

// Each page's code loads when it is first opened (the skeleton shows meanwhile: AppLayout's Suspense).
const CaseDetail = lazy(() => import('../pages/iic/CaseDetail'))
const MentorPool = lazy(() => import('../pages/iic/MentorPool'))
const MentorshipReview = lazy(() => import('../pages/iic/MentorshipReview'))
const Monitoring = lazy(() => import('../pages/iic/Monitoring'))
const ProblemQueue = lazy(() => import('../pages/iic/ProblemQueue'))
const Roster = lazy(() => import('../pages/iic/Roster'))
const ReviewAssign = lazy(() => import('../pages/iic/ReviewAssign'))
const Settings = lazy(() => import('../pages/iic/Settings'))

export default (
  <Route path="/iic" element={<AppLayout role="iic" />}>
    <Route index element={<ProblemQueue />} />
    <Route path="problems/:id" element={<ReviewAssign />} />
    <Route path="mentors" element={<MentorPool />} />
    <Route path="students" element={<Roster />} />
    <Route path="monitoring" element={<Monitoring />} />
    <Route path="mentorships/:id" element={<MentorshipReview />} />
    <Route path="cases/:id" element={<CaseDetail />} />
    <Route path="settings" element={<Settings />} />
  </Route>
)
