/* oxlint-disable react/set-state-in-effect, react-hooks/exhaustive-deps */
import { useEffect, useState, type FormEvent } from 'react'
import { Link } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import { apiRequest } from '../lib/api'
import type { Diet, Restaurant } from '../types'

export function DiscoveryPage() {
  const { user } = useAuth()
  const [restaurants, setRestaurants] = useState<Restaurant[]>([])
  const [city, setCity] = useState('')
  const [cuisine, setCuisine] = useState('')
  const [diet, setDiet] = useState<Diet | ''>('')
  const [allergens, setAllergens] = useState('')
  const [maxPrice, setMaxPrice] = useState('')
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    if (user) {
      setCity(user.city)
      setDiet(user.diet)
      setAllergens(user.allergens.join(', '))
    }
  }, [user])

  const search = async (event?: FormEvent) => {
    event?.preventDefault()
    setLoading(true)
    setError('')
    const params = new URLSearchParams()
    if (city) params.set('city', city)
    if (cuisine) params.set('cuisine', cuisine)
    if (diet) params.set('diet', diet)
    if (maxPrice) params.set('max_price', maxPrice)
    allergens.split(',').map((item) => item.trim()).filter(Boolean)
      .forEach((item) => params.append('allergens', item))
    params.set('open_only', 'true')
    try {
      setRestaurants(await apiRequest<Restaurant[]>(`/api/restaurants?${params}`))
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Search failed')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    void search()
  }, [])

  return (
    <div className="page">
      <div className="section-heading">
        <div>
          <span className="eyebrow">Restaurant discovery</span>
          <h1>Find your next meal</h1>
        </div>
      </div>
      <form className="filter-bar" onSubmit={search}>
        <label>City<input value={city} onChange={(event) => setCity(event.target.value)} /></label>
        <label>Cuisine<input value={cuisine} onChange={(event) => setCuisine(event.target.value)} placeholder="South Indian" /></label>
        <label>Diet<select value={diet} onChange={(event) => setDiet(event.target.value as Diet | '')}><option value="">Any</option><option value="veg">Vegetarian</option><option value="jain">Jain</option><option value="eggetarian">Eggetarian</option><option value="nonveg">Non-vegetarian</option></select></label>
        <label>Allergens<input value={allergens} onChange={(event) => setAllergens(event.target.value)} placeholder="peanuts, gluten" /></label>
        <label>Max price<input type="number" value={maxPrice} onChange={(event) => setMaxPrice(event.target.value)} /></label>
        <button className="button primary">Search</button>
      </form>
      {error && <div className="error-box">{error}</div>}
      {loading ? <div className="loading">Searching restaurants...</div> : (
        <div className="restaurant-grid">
          {restaurants.map((restaurant) => (
            <Link key={restaurant.id} to={`/restaurants/${restaurant.id}`} className="restaurant-card">
              <span className="restaurant-cuisine">{restaurant.cuisine.join(' · ')}</span>
              <h2>{restaurant.name}</h2>
              <p>{restaurant.city} · {restaurant.is_open ? 'Open now' : 'Closed'}</p>
              <div className="card-meta">
                <strong>{restaurant.rating ? `★ ${restaurant.rating}` : 'New'}</strong>
                <span>Price band {restaurant.price_band ?? '-'}</span>
              </div>
            </Link>
          ))}
          {!restaurants.length && <div className="empty-state">No restaurants match these filters.</div>}
        </div>
      )}
    </div>
  )
}
