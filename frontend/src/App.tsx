import { Navigate, Route, Routes } from 'react-router-dom'
import { AppLayout } from './layouts/AppLayout'
import { AdminDashboard } from './pages/Admin/AdminDashboard'
import { LandingMenu } from './pages/Landing/LandingMenu'
import { NGODashboard } from './pages/NGO/NGODashboard'
import { ProviderDashboard } from './pages/Provider/ProviderDashboard'
import { RescueRelayDashboard } from './pages/Relay/RescueRelayDashboard'
import { VolunteerDashboard } from './pages/Volunteer/VolunteerDashboard'

export default function App() {
  return <Routes><Route element={<AppLayout />}>
    <Route path="/" element={<LandingMenu />} />
    <Route path="/relay" element={<RescueRelayDashboard />} />
    <Route path="/provider" element={<ProviderDashboard />} />
    <Route path="/ngo" element={<NGODashboard />} />
    <Route path="/ngo/offers" element={<NGODashboard />} />
    <Route path="/ngo/history" element={<NGODashboard />} />
    <Route path="/ngo/profile" element={<NGODashboard />} />
    <Route path="/volunteer" element={<VolunteerDashboard />} />
    <Route path="/admin" element={<AdminDashboard />} />
    <Route path="*" element={<Navigate to="/" replace />} />
  </Route></Routes>
}
