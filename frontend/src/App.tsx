import { useEffect, useState } from 'react'
import { LayoutDashboard, LogOut, Menu, Package, Truck, Users as UsersIcon, X } from 'lucide-react'
import { api, errorMessage } from './api'
import { Brand, ErrorState, Loading } from './components'
import Dashboard from './Dashboard'
import Inventory from './Inventory'
import Login from './Login'
import Orders from './Orders'
import Users from './Users'
import { roleLabels, type User } from './types'

type Screen = 'resumen' | 'inventario' | 'ordenes' | 'usuarios'
const storageKey = 'nexo_access_token'

function currentScreen(): Screen {
  const value = window.location.hash.slice(1)
  return value === 'inventario' || value === 'ordenes' || value === 'usuarios' ? value : 'resumen'
}

function Layout({ user, token, onLogout }: { user: User; token: string; onLogout: () => void }) {
  const [screen, setScreen] = useState(currentScreen)
  const [mobileMenu, setMobileMenu] = useState(false)
  const staff = user.role !== 'cliente'
  const visibleScreen = screen === 'usuarios' && user.role !== 'admin' ? 'resumen' : screen
  const menu = [
    { id: 'resumen' as const, label: 'Resumen general', icon: LayoutDashboard },
    { id: 'inventario' as const, label: staff ? 'Inventario' : 'Catálogo', icon: Package },
    { id: 'ordenes' as const, label: staff ? 'Órdenes de envío' : 'Mis órdenes', icon: Truck },
    ...(user.role === 'admin' ? [{ id: 'usuarios' as const, label: 'Usuarios', icon: UsersIcon }] : []),
  ]

  useEffect(() => {
    const onHash = () => { setScreen(currentScreen()); setMobileMenu(false) }
    window.addEventListener('hashchange', onHash)
    return () => window.removeEventListener('hashchange', onHash)
  }, [])

  function navigate(target: Screen) {
    window.location.hash = target
    setScreen(target)
    setMobileMenu(false)
  }

  const initials = user.email.split('@')[0].slice(0, 2).toUpperCase()
  return <div className="app-layout">
    {mobileMenu && <button aria-label="Cerrar navegación" className="mobile-overlay" onClick={() => setMobileMenu(false)} />}
    <aside className={`sidebar ${mobileMenu ? 'sidebar-open' : ''}`}>
      <div className="sidebar-brand"><Brand light /><button className="mobile-close" aria-label="Cerrar menú" onClick={() => setMobileMenu(false)}><X size={23} /></button></div>
      <nav aria-label="Navegación principal"><span className="nav-section">Gestionar</span>{menu.map(({ id, label, icon: Icon }) => <button className={`nav-link ${visibleScreen === id ? 'nav-active' : ''}`} key={id} aria-current={visibleScreen === id ? 'page' : undefined} onClick={() => navigate(id)}><Icon size={21} strokeWidth={1.8} /><span>{label}</span></button>)}</nav>
      <div className="sidebar-footer"><div className="sidebar-profile"><div className="avatar">{initials}</div><div><strong>{user.email.split('@')[0]}</strong><small>{roleLabels[user.role]}</small></div></div><button className="logout" onClick={onLogout}><LogOut size={19} />Cerrar sesión</button></div>
    </aside>
    <div className="application">
      <header className="topbar"><div className="topbar-left"><button className="icon-button mobile-open" aria-label="Abrir menú" onClick={() => setMobileMenu(true)}><Menu size={24} /></button><span>Nexo Logístico</span></div><div className="topbar-profile"><span className="profile-role">{roleLabels[user.role]}</span><span className="avatar header-avatar" title={user.email}>{initials}</span></div></header>
      <main className="workspace">
        {visibleScreen === 'resumen' && <Dashboard user={user} token={token} goToOrders={() => navigate('ordenes')} goToProducts={() => navigate('inventario')} />}
        {visibleScreen === 'inventario' && <Inventory user={user} token={token} />}
        {visibleScreen === 'ordenes' && <Orders user={user} token={token} />}
        {visibleScreen === 'usuarios' && <Users token={token} />}
      </main>
    </div>
  </div>
}

export default function App() {
  const [token, setToken] = useState(() => sessionStorage.getItem(storageKey) || '')
  const [user, setUser] = useState<User | null>(null)
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')
  const [revision, setRevision] = useState(0)

  function logout() {
    sessionStorage.removeItem(storageKey)
    setToken('')
    setUser(null)
    window.location.hash = ''
  }

  useEffect(() => {
    const expired = () => { logout(); setMessage('Tu sesión expiró. Inicia sesión de nuevo.') }
    window.addEventListener('session-expired', expired)
    return () => window.removeEventListener('session-expired', expired)
  }, [])

  useEffect(() => {
    if (!token) return
    const controller = new AbortController()
    setError('')
    api<User>('/auth/me', token, { signal: controller.signal })
      .then(profile => { if (!controller.signal.aborted) setUser(profile) })
      .catch(cause => { if (!controller.signal.aborted) setError(errorMessage(cause)) })
    return () => controller.abort()
  }, [token, revision])

  if (!token) return <Login message={message} onLogin={value => { sessionStorage.setItem(storageKey, value); setMessage(''); setToken(value) }} />
  if (error) return <main className="session-state"><Brand /><ErrorState message={error} retry={() => setRevision(value => value + 1)} /><button className="button secondary" onClick={logout}>Cerrar sesión</button></main>
  if (!user) return <main className="session-state"><Brand /><Loading /></main>
  return <Layout user={user} token={token} onLogout={() => { logout(); setMessage('') }} />
}
