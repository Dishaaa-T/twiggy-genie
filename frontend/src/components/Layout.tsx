import { NavLink, Outlet } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'

export function Layout() {
  const { token, user, logout } = useAuth()

  return (
    <div className="app-shell">
      <header className="topbar">
        <NavLink to="/" className="brand">
          <span className="brand-mark">TG</span>
          <span>Twiggy Genie</span>
        </NavLink>
        <nav>
          <NavLink to="/restaurants">Restaurants</NavLink>
          {token && (
            <>
              <NavLink to="/genie">Genie Chat</NavLink>
              <NavLink to="/orders">Orders</NavLink>
              <NavLink to="/profile">Profile</NavLink>
              <button className="nav-button" onClick={logout}>
                Logout{user ? ` · ${user.full_name.split(' ')[0]}` : ''}
              </button>
            </>
          )}
          {!token && <NavLink to="/login">Sign in</NavLink>}
        </nav>
      </header>
      <main>
        <Outlet />
      </main>
      <footer>AI-assisted ordering. Every order requires backend validation.</footer>
    </div>
  )
}
