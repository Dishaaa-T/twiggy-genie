import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import { AuthProvider } from './context/AuthContext'
import { Layout } from './components/Layout'
import { ProtectedRoute } from './components/ProtectedRoute'
import { AuthPage } from './pages/Auth'
import { ChatPage } from './pages/Chat'
import { DiscoveryPage } from './pages/Discovery'
import { Landing } from './pages/Landing'
import { OrderConfirmationPage } from './pages/OrderConfirmation'
import { OrdersPage } from './pages/Orders'
import { ProfilePage } from './pages/Profile'
import { RegisterPage } from './pages/Register'
import { RestaurantPage } from './pages/Restaurant'
import './App.css'

function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <Routes>
          <Route element={<Layout />}>
            <Route index element={<Landing />} />
            <Route path="/login" element={<AuthPage mode="login" />} />
            <Route path="/register" element={<RegisterPage />} />
            <Route path="/restaurants" element={<DiscoveryPage />} />
            <Route path="/restaurants/:id" element={<RestaurantPage />} />
            <Route element={<ProtectedRoute />}>
              <Route path="/profile" element={<ProfilePage />} />
              <Route path="/genie" element={<ChatPage />} />
              <Route path="/orders/confirm" element={<OrderConfirmationPage />} />
              <Route path="/orders" element={<OrdersPage />} />
              <Route path="/orders/:orderId" element={<OrdersPage />} />
            </Route>
            <Route path="*" element={<Navigate to="/" replace />} />
          </Route>
        </Routes>
      </AuthProvider>
    </BrowserRouter>
  )
}

export default App
