import { useEffect, useState, type FormEvent } from 'react'
import { useNavigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import { apiRequest } from '../lib/api'
import type { Address, Order, OrderPreview } from '../types'

export function OrderConfirmationPage() {
  const { token } = useAuth()
  const navigate = useNavigate()
  const [addresses, setAddresses] = useState<Address[]>([])
  const [addressId, setAddressId] = useState('')
  const [preview, setPreview] = useState<OrderPreview | null>(null)
  const [secondConfirmed, setSecondConfirmed] = useState(false)
  const [error, setError] = useState('')
  const [placing, setPlacing] = useState(false)

  useEffect(() => {
    if (!token) return
    apiRequest<Address[]>('/api/users/me/addresses', {}, token)
      .then((result) => {
        setAddresses(result)
        setAddressId(result.find((address) => address.is_default)?.id ?? result[0]?.id ?? '')
      })
      .catch((err: Error) => setError(err.message))
  }, [token])

  const loadPreview = async (event: FormEvent) => {
    event.preventDefault()
    setError('')
    try {
      setPreview(await apiRequest<OrderPreview>(
        '/api/orders/preview',
        {
          method: 'POST',
          body: JSON.stringify({ address_id: addressId || null }),
        },
        token,
      ))
      setSecondConfirmed(false)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not preview order')
    }
  }

  const placeOrder = async () => {
    if (!preview) return
    setPlacing(true)
    setError('')
    try {
      const order = await apiRequest<Order>(
        '/api/orders',
        {
          method: 'POST',
          body: JSON.stringify({
            address_id: preview.address_id,
            high_value_confirmed: secondConfirmed,
          }),
        },
        token,
      )
      navigate(`/orders/${order.id}`)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not place order')
    } finally {
      setPlacing(false)
    }
  }

  return (
    <div className="page">
      <div className="section-heading">
        <div>
          <span className="eyebrow">Order confirmation</span>
          <h1>Review before placing</h1>
        </div>
      </div>
      <form className="preview-controls" onSubmit={loadPreview}>
        <label>
          Delivery address
          <select value={addressId} onChange={(event) => setAddressId(event.target.value)} required>
            <option value="">Choose address</option>
            {addresses.map((address) => (
              <option key={address.id} value={address.id}>
                {address.label} · {address.address_line}, {address.city}
              </option>
            ))}
          </select>
        </label>
        <button className="button primary">Preview order</button>
      </form>
      {error && <div className="error-box">{error}</div>}
      {preview && (
        <section className="preview-card">
          <div className="preview-header">
            <div>
              <span className="eyebrow">Backend-calculated preview</span>
              <h2>₹{preview.total}</h2>
            </div>
            <span className="eta-pill">{preview.estimated_delivery_minutes} min ETA</span>
          </div>
          <div className="preview-details">
            <div>
              <strong>Deliver to</strong>
              <p>{preview.address_line}, {preview.city}</p>
            </div>
            <div>
              <strong>ETA source</strong>
              <p>{preview.eta_source === 'coordinates' ? `${preview.distance_km?.toFixed(1)} km route` : '30-minute travel fallback'}</p>
            </div>
          </div>
          <div className="preview-items">
            {preview.items.map((item) => (
              <div key={item.id}>
                <span>{item.dish_name} × {item.quantity}</span>
                <strong>₹{item.line_total}</strong>
              </div>
            ))}
          </div>
          <div className="preview-total">
            <span>Subtotal ₹{preview.subtotal}</span>
            <span>Delivery ₹{preview.delivery_fee}</span>
          </div>
          {preview.requires_second_confirmation && (
            <label className="confirmation-check">
              <input type="checkbox" checked={secondConfirmed} onChange={(event) => setSecondConfirmed(event.target.checked)} />
              I explicitly confirm this order above ₹2,000.
            </label>
          )}
          <button
            className="button primary place-button"
            onClick={() => void placeOrder()}
            disabled={placing || (preview.requires_second_confirmation && !secondConfirmed)}
          >
            {placing ? 'Placing order...' : 'Place order'}
          </button>
        </section>
      )}
    </div>
  )
}
