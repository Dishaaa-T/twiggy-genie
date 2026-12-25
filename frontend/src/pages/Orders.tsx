/* oxlint-disable react/set-state-in-effect, react-hooks/exhaustive-deps */
import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import { apiRequest } from '../lib/api'
import type { Order } from '../types'

export function OrdersPage() {
  const { token } = useAuth()
  const { orderId } = useParams()
  const [orders, setOrders] = useState<Order[]>([])
  const [selected, setSelected] = useState<Order | null>(null)
  const [error, setError] = useState('')

  const load = async () => {
    if (!token) return
    try {
      const result = await apiRequest<Order[]>('/api/orders', {}, token)
      setOrders(result)
      if (orderId) {
        setSelected(result.find((order) => order.id === orderId) ?? null)
      } else {
        setSelected(result[0] ?? null)
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not load orders')
    }
  }

  useEffect(() => {
    void load()
  }, [token, orderId])

  const cancel = async () => {
    if (!selected) return
    try {
      setSelected(await apiRequest<Order>(
        `/api/orders/${selected.id}/cancel`,
        { method: 'POST' },
        token,
      ))
      await load()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not cancel order')
    }
  }

  const advance = async () => {
    if (!selected) return
    try {
      setSelected(await apiRequest<Order>(
        `/api/orders/${selected.id}/advance`,
        { method: 'POST' },
        token,
      ))
      await load()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not advance order')
    }
  }

  return (
    <div className="page">
      <div className="section-heading">
        <div>
          <span className="eyebrow">Order tracking</span>
          <h1>Your orders</h1>
        </div>
        <Link className="button secondary" to="/orders/confirm">New order</Link>
      </div>
      {error && <div className="error-box">{error}</div>}
      <div className="orders-layout">
        <aside className="order-list">
          {orders.map((order) => (
            <Link key={order.id} to={`/orders/${order.id}`} className={selected?.id === order.id ? 'active' : ''}>
              <span>{order.status}</span>
              <strong>₹{order.total}</strong>
              <small>{new Date(order.placed_at).toLocaleString()}</small>
            </Link>
          ))}
          {!orders.length && <div className="empty-state">No orders yet.</div>}
        </aside>
        {selected ? (
          <section className="order-detail">
            <div className="order-status-head">
              <div><span className="eyebrow">Order {selected.id.slice(0, 8)}</span><h2>{selected.status}</h2></div>
              <strong>₹{selected.total}</strong>
            </div>
            <div className="status-timeline">
              {selected.status_history.map((history, index) => (
                <div key={`${history.changed_at}-${index}`}>
                  <span />
                  <div><strong>{history.new_status}</strong><small>{new Date(history.changed_at).toLocaleString()}</small></div>
                </div>
              ))}
            </div>
            <div className="order-items">
              {selected.items.map((item) => (
                <div key={item.id}><span>{item.dish_name} × {item.quantity}</span><strong>₹{item.line_total}</strong></div>
              ))}
            </div>
            <div className="order-actions">
              {['PLACED', 'ACCEPTED', 'PREPARING'].includes(selected.status) && (
                <button className="button danger" onClick={() => void cancel()}>Cancel order</button>
              )}
              {selected.status !== 'DELIVERED' && selected.status !== 'CANCELLED' && (
                <button className="button secondary" onClick={() => void advance()}>Advance demo status</button>
              )}
            </div>
          </section>
        ) : <div className="empty-state">Select an order to view tracking.</div>}
      </div>
    </div>
  )
}
