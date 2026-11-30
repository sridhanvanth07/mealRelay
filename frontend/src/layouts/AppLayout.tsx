import { Outlet } from 'react-router-dom'
import { ConnectionStatus } from '../components/ConnectionStatus'
import { Sidebar } from '../components/Sidebar'

export function AppLayout() {
  return <div className="min-h-screen md:flex"><Sidebar /><main className="min-w-0 flex-1 px-5 py-7 sm:px-8 sm:py-10 lg:px-12"><div className="mx-auto mb-6 flex max-w-6xl justify-end"><ConnectionStatus /></div><Outlet /></main></div>
}
