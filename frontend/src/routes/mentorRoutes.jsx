/* eslint-disable react-refresh/only-export-components -- page modules load on demand; this file only declares routes */
import { lazy } from 'react'
import { Route } from 'react-router-dom'
import AppLayout from '../components/AppLayout'

// Each page's code loads when it is first opened (the skeleton shows meanwhile: AppLayout's Suspense).
const MentorAvailability = lazy(() => import('../pages/mentor/MentorAvailability'))
const MentorDashboard = lazy(() => import('../pages/mentor/MentorDashboard'))
const MentorWorkspace = lazy(() => import('../pages/mentor/MentorWorkspace'))

export default (
  <Route path="/mentor" element={<AppLayout role="mentor" />}>
    <Route index element={<MentorDashboard />} />
    <Route path="availability" element={<MentorAvailability />} />
    <Route path="mentorships/:id" element={<MentorWorkspace />} />
  </Route>
)
