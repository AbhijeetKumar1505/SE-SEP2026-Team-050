/* eslint-disable react-refresh/only-export-components -- page modules load on demand; this file only declares routes */
import { lazy } from 'react'
import { Route } from 'react-router-dom'
import AppLayout from '../components/AppLayout'

// Each page's code loads when it is first opened (the skeleton shows meanwhile: AppLayout's Suspense).
const Insights = lazy(() => import('../pages/leadership/Insights'))

export default (
  <Route path="/leadership" element={<AppLayout role="leadership" />}>
    <Route index element={<Insights />} />
  </Route>
)
