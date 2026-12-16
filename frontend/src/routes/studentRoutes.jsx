/* eslint-disable react-refresh/only-export-components -- page modules load on demand; this file only declares routes */
import { lazy } from 'react'
import { Route } from 'react-router-dom'
import AppLayout from '../components/AppLayout'
import RequireProfile from '../pages/student/RequireProfile'

// Each page's code loads when it is first opened (the skeleton shows meanwhile: AppLayout's Suspense).
const StudentHome = lazy(() => import('../pages/student/StudentHome'))
const StudentMentorship = lazy(() => import('../pages/student/StudentMentorship'))
const StudentProfile = lazy(() => import('../pages/student/StudentProfile'))
const SubmitProblem = lazy(() => import('../pages/student/SubmitProblem'))

export default (
  <Route path="/student" element={<AppLayout role="student" />}>
    <Route path="profile" element={<StudentProfile />} />
    <Route element={<RequireProfile />}>
      <Route index element={<StudentHome />} />
      <Route path="problem/new" element={<SubmitProblem />} />
      <Route path="mentorship" element={<StudentMentorship />} />
    </Route>
  </Route>
)
