import { useState, type FormEvent } from 'react'
import { Navigate, useNavigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import type { Diet } from '../types'

export function AuthPage({ mode }: { mode: 'login' | 'register' }) {
  const { token, login, register } = useAuth()
  const navigate = useNavigate()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [fullName, setFullName] = useState('')
  const [diet, setDiet] = useState<Diet>('veg')
  const [allergens, setAllergens] = useState('')
  const [city, setCity] = useState('Pune')
  const [budget, setBudget] = useState(500)
  const [error, setError] = useState('')
  const [submitting, setSubmitting] = useState(false)

  if (token) return <Navigate to="/restaurants" replace />

  const submit = async (event: FormEvent) => {
    event.preventDefault()
    setSubmitting(true)
    setError('')
    try {
      if (mode === 'login') {
        await login(email, password)
      } else {
        await register({
          email,
          password,
          full_name: fullName,
          diet,
          allergens: allergens
            .split(',')
            .map((item) => item.trim())
            .filter(Boolean),
          default_budget: budget,
          city,
        })
      }
      navigate('/restaurants')
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Authentication failed')
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="auth-page">
      <form className="auth-card" onSubmit={submit}>
        <span className="eyebrow">{mode === 'login' ? 'Welcome back' : 'Start ordering'}</span>
        <h1>{mode === 'login' ? 'Sign in' : 'Create your profile'}</h1>
        {mode === 'register' && (
          <label>
            Full name
            <input value={fullName} onChange={(event) => setFullName(event.target.value)} required />
          </label>
        )}
        <label>
          Email
          <input type="email" value={email} onChange={(event) => setEmail(event.target.value)} required />
        </label>
        <label>
          Password
          <input type="password" value={password} onChange={(event) => setPassword(event.target.value)} minLength={8} required />
        </label>
        {mode === 'register' && (
          <>
            <div className="form-grid">
              <label>
                Diet
                <select value={diet} onChange={(event) => setDiet(event.target.value as Diet)}>
                  <option value="veg">Vegetarian</option>
                  <option value="jain">Jain</option>
                  <option value="eggetarian">Eggetarian</option>
                  <option value="nonveg">Non-vegetarian</option>
                </select>
              </label>
              <label>
                Default budget
                <input type="number" min="1" value={budget} onChange={(event) => setBudget(Number(event.target.value))} />
              </label>
            </div>
            <label>
              City
              <input value={city} onChange={(event) => setCity(event.target.value)} required />
            </label>
            <label>
              Allergens (comma separated)
              <input value={allergens} onChange={(event) => setAllergens(event.target.value)} placeholder="peanuts, gluten" />
            </label>
          </>
        )}
        {error && <div className="error-box">{error}</div>}
        <button className="button primary" disabled={submitting}>
          {submitting ? 'Please wait...' : mode === 'login' ? 'Sign in' : 'Create account'}
        </button>
      </form>
    </div>
  )
}
