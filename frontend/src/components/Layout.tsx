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
          {!token && (
            <>
              <NavLink to="/login">Sign in</NavLink>
              <NavLink className="nav-register" to="/register">
                Register / Get Started
              </NavLink>
            </>
          )}
        </nav>
      </header>
      <main>
        <Outlet />
      </main>
      <footer className="site-footer">
        <div>
          <span className="brand footer-brand">
            <span className="brand-mark">TG</span>
            <span>Twiggy Genie</span>
          </span>
          <p>
            AI-assisted food ordering with backend validation, dietary safety,
            and explicit confirmation.
          </p>
        </div>
        <div className="footer-links">
          <NavLink to="/restaurants">Restaurants</NavLink>
          <NavLink to="/genie">Meet Genie AI</NavLink>
          <NavLink to="/register">Get Started</NavLink>
        </div>
        <small>© {new Date().getFullYear()} Twiggy Genie</small>
      </footer>
    </div>
  )
}
