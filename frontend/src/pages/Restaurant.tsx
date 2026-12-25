import { useEffect, useState } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import { apiRequest } from '../lib/api'
import type { Dish, Restaurant } from '../types'

export function RestaurantPage() {
  const { id = '' } = useParams()
  const navigate = useNavigate()
  const { token, user } = useAuth()
  const [restaurant, setRestaurant] = useState<Restaurant | null>(null)
  const [dishes, setDishes] = useState<Dish[]>([])
  const [loading, setLoading] = useState(true)
  const [message, setMessage] = useState('')

  useEffect(() => {
    const load = async () => {
      try {
        const [restaurantResult, menuResult] = await Promise.all([
          apiRequest<Restaurant>(`/api/restaurants/${id}`),
          apiRequest<Dish[]>(`/api/restaurants/${id}/menu`),
        ])
        setRestaurant(restaurantResult)
        setDishes(menuResult)
      } finally {
        setLoading(false)
      }
    }
    void load()
  }, [id])

  const addDish = async (dish: Dish) => {
    if (!token) {
      navigate('/login')
      return
    }
    try {
      await apiRequest('/api/cart/items', {
        method: 'POST',
        body: JSON.stringify({ dish_id: dish.id, quantity: 1 }),
      }, token)
      setMessage(`${dish.name} added to cart`)
    } catch (err) {
      setMessage(err instanceof Error ? err.message : 'Could not add dish')
    }
  }

  if (loading) return <div className="loading">Loading menu...</div>
  if (!restaurant) return <div className="empty-state">Restaurant not found.</div>

  return (
    <div className="page">
      <div className="restaurant-hero">
        <div>
          <span className="eyebrow">{restaurant.cuisine.join(' · ')}</span>
          <h1>{restaurant.name}</h1>
          <p>{restaurant.city} · {restaurant.is_open ? 'Open now' : 'Closed'}</p>
        </div>
        <strong className="rating">★ {restaurant.rating ?? 'New'}</strong>
      </div>
      {message && <div className="status-box">{message}</div>}
      <div className="menu-grid">
        {dishes.map((dish) => (
          <article className="dish-card" key={dish.id}>
            <div>
              <span className={`diet-dot ${dish.is_veg ? 'veg' : 'nonveg'}`} />
              <h2>{dish.name}</h2>
              <p>{dish.spice_level ?? 'Spice level not set'} · {dish.prep_time_minutes} min prep</p>
              <small>{dish.allergens.length ? `Allergens: ${dish.allergens.join(', ')}` : 'No listed allergens'}</small>
            </div>
            <div className="dish-actions">
              <strong>₹{dish.price}</strong>
              <button className="button secondary" onClick={() => void addDish(dish)} disabled={!restaurant.is_open}>
                Add
              </button>
            </div>
          </article>
        ))}
      </div>
      {!dishes.length && <div className="empty-state">No dishes match the current profile.</div>}
      {user && <p className="profile-note">Menu is shown with your {user.diet} and allergen preferences.</p>}
    </div>
  )
}
