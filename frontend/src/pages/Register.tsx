import { useState, type FormEvent } from 'react'
import { Link, Navigate, useNavigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import type { Diet } from '../types'

export function RegisterPage() {
  const { token, register } = useAuth()
  const navigate = useNavigate()
  const [fullName, setFullName] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [confirmPassword, setConfirmPassword] = useState('')
  const [city, setCity] = useState('Pune')
  const [diet, setDiet] = useState<Diet>('veg')
  const [allergens, setAllergens] = useState('')
  const [budget, setBudget] = useState(500)
  const [validationError, setValidationError] = useState('')
  const [apiError, setApiError] = useState('')
  const [submitting, setSubmitting] = useState(false)

  if (token) return <Navigate to="/restaurants" replace />

  const submit = async (event: FormEvent) => {
    event.preventDefault()
    setValidationError('')
    setApiError('')

    if (password.length < 8) {
      setValidationError('Password must be at least 8 characters.')
      return
    }
    if (password !== confirmPassword) {
      setValidationError('Passwords do not match.')
      return
    }

    setSubmitting(true)
    try {
      await register({
        email,
        password,
        full_name: fullName.trim(),
        diet,
        allergens: allergens
          .split(',')
          .map((item) => item.trim())
          .filter(Boolean),
        default_budget: budget,
        city: city.trim(),
      })
      navigate('/restaurants')
    } catch (err) {
      setApiError(
        err instanceof Error ? err.message : 'Could not create your account.',
      )
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="auth-page register-page">
      <form className="auth-card register-card" onSubmit={submit}>
        <span className="eyebrow">Join Twiggy Genie</span>
        <h1>Create your account</h1>
        <p className="auth-intro">
          Set your food preferences once. Genie will respect them on every
          search and cart update.
        </p>

        <label>
          Full name
          <input
            value={fullName}
            onChange={(event) => setFullName(event.target.value)}
            autoComplete="name"
            required
          />
        </label>
        <label>
          Email
          <input
            type="email"
            value={email}
            onChange={(event) => setEmail(event.target.value)}
            autoComplete="email"
            required
          />
        </label>

        <div className="form-grid">
          <label>
            Password
            <input
              type="password"
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              autoComplete="new-password"
              minLength={8}
              required
            />
          </label>
          <label>
            Confirm password
            <input
              type="password"
              value={confirmPassword}
              onChange={(event) => setConfirmPassword(event.target.value)}
              autoComplete="new-password"
              minLength={8}
              required
            />
          </label>
        </div>

        <div className="form-grid">
          <label>
            City
            <input
              value={city}
              onChange={(event) => setCity(event.target.value)}
              autoComplete="address-level2"
              required
            />
          </label>
          <label>
            Dietary preference
            <select
              value={diet}
              onChange={(event) => setDiet(event.target.value as Diet)}
            >
              <option value="veg">Vegetarian</option>
              <option value="jain">Jain</option>
              <option value="eggetarian">Eggetarian</option>
              <option value="nonveg">Non-vegetarian</option>
            </select>
          </label>
        </div>

        <label>
          Allergens
          <input
            value={allergens}
            onChange={(event) => setAllergens(event.target.value)}
            placeholder="peanuts, dairy, gluten"
          />
          <small>Separate multiple allergens with commas.</small>
        </label>

        <label>
          Typical meal budget (₹)
          <input
            type="number"
            min="1"
            value={budget}
            onChange={(event) => setBudget(Number(event.target.value))}
            required
          />
        </label>

        {validationError && (
          <div className="error-box" role="alert">
            {validationError}
          </div>
        )}
        {apiError && (
          <div className="error-box" role="alert">
            {apiError}
          </div>
        )}

        <button className="button primary auth-submit" disabled={submitting}>
          {submitting ? 'Creating account...' : 'Create account'}
        </button>
        <p className="auth-switch">
          Already have an account? <Link to="/login">Sign in</Link>
        </p>
      </form>
    </div>
  )
}
