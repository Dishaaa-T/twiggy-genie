import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { apiRequest } from '../lib/api'
import type { Restaurant } from '../types'

const FOOD_IMAGES = [
  'https://images.unsplash.com/photo-1504674900247-0877df9cc836?auto=format&fit=crop&w=900&q=80',
  'https://images.unsplash.com/photo-1547592180-85f173990554?auto=format&fit=crop&w=900&q=80',
  'https://images.unsplash.com/photo-1565958011703-44f9829ba187?auto=format&fit=crop&w=900&q=80',
  'https://images.unsplash.com/photo-1513104890138-7c749659a591?auto=format&fit=crop&w=900&q=80',
]

function restaurantImage(id: string): string {
  const index = [...id].reduce(
    (sum, character) => sum + character.charCodeAt(0),
    0,
  )
  return FOOD_IMAGES[index % FOOD_IMAGES.length]
}

export function Landing() {
  const [restaurants, setRestaurants] = useState<Restaurant[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    let active = true
    apiRequest<Restaurant[]>('/api/restaurants?open_only=true')
      .then((result) => {
        if (active) setRestaurants(result.slice(0, 6))
      })
      .catch((err: Error) => {
        if (active) setError(err.message)
      })
      .finally(() => {
        if (active) setLoading(false)
      })
    return () => {
      active = false
    }
  }, [])

  return (
    <div className="landing home-page">
      <section className="home-hero">
        <div className="home-hero-copy">
          <span className="eyebrow">India's AI-powered food companion</span>
          <h1>
            Good food,<br />
            <span>made simple.</span>
          </h1>
          <p>
            Discover nearby restaurants, respect your diet and allergens, and
            order with confidence—all through one intelligent conversation.
          </p>
          <div className="hero-actions">
            <Link className="button primary hero-primary" to="/restaurants">
              Start Ordering
            </Link>
            <Link className="button hero-secondary" to="/genie">
              Meet Genie AI
            </Link>
          </div>
          <div className="hero-proof">
            <span>Diet-aware</span>
            <span>Backend-priced</span>
            <span>Confirm before order</span>
          </div>
        </div>
        <div className="hero-image-wrap">
          <img
            className="hero-food-image"
            src="https://images.unsplash.com/photo-1504674900247-0877df9cc836?auto=format&fit=crop&w=1200&q=85"
            alt="A table filled with colorful Indian dishes"
          />
          <div className="hero-float-card">
            <span>Genie found it</span>
            <strong>Vegetarian · under ₹300</strong>
            <small>Allergen-safe match</small>
          </div>
          <div className="hero-rating">
            <strong>4.8</strong>
            <span>Fresh picks</span>
          </div>
        </div>
      </section>

      <section className="how-it-works">
        <div className="section-heading home-section-heading">
          <div>
            <span className="eyebrow">How it works</span>
            <h2>From craving to confirmation</h2>
          </div>
          <p>
            A clear, safe ordering flow—powered by AI but controlled by the
            backend.
          </p>
        </div>
        <div className="steps-grid">
          <article>
            <span>01</span>
            <h3>Tell Genie what you want</h3>
            <p>
              Describe your craving, budget, diet, spice preference, or
              allergens in natural language.
            </p>
          </article>
          <article>
            <span>02</span>
            <h3>Review the matched menu</h3>
            <p>
              Genie searches live restaurants and menus while backend rules
              enforce your restrictions.
            </p>
          </article>
          <article>
            <span>03</span>
            <h3>Preview and confirm</h3>
            <p>
              See the final price and ETA. An order is placed only after your
              explicit confirmation.
            </p>
          </article>
        </div>
      </section>

      <section className="featured-section">
        <div className="section-heading home-section-heading">
          <div>
            <span className="eyebrow">Featured near you</span>
            <h2>Open restaurants worth trying</h2>
          </div>
          <Link to="/restaurants">View all restaurants →</Link>
        </div>

        {loading && (
          <div className="featured-loading">Loading featured restaurants...</div>
        )}
        {error && (
          <div className="error-box" role="alert">
            Could not load featured restaurants. {error}
          </div>
        )}
        {!loading && !error && restaurants.length === 0 && (
          <div className="empty-state">No open restaurants are available now.</div>
        )}
        {!loading && !error && restaurants.length > 0 && (
          <div className="featured-grid">
            {restaurants.map((restaurant) => (
              <Link
                key={restaurant.id}
                to={`/restaurants/${restaurant.id}`}
                className="featured-card"
              >
                <div className="featured-image-wrap">
                  <img
                    src={restaurantImage(restaurant.id)}
                    alt={`Food from ${restaurant.name}`}
                    loading="lazy"
                  />
                  <span className="featured-rating">
                    ★ {restaurant.rating ?? 'New'}
                  </span>
                </div>
                <div className="featured-card-copy">
                  <span>{restaurant.cuisine.join(' · ')}</span>
                  <h3>{restaurant.name}</h3>
                  <p>
                    {restaurant.city} · {restaurant.is_open ? 'Open now' : 'Closed'}
                  </p>
                </div>
              </Link>
            ))}
          </div>
        )}
      </section>

      <section className="home-cta">
        <div>
          <span className="eyebrow">Meet your food guide</span>
          <h2>Not sure what to order?</h2>
          <p>
            Ask Genie in plain language. It will find, compare, and prepare a
            safe cart for you.
          </p>
        </div>
        <Link className="button primary" to="/genie">
          Meet Genie AI
        </Link>
      </section>
    </div>
  )
}
