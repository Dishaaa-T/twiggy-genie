import { Link } from 'react-router-dom'

export function Landing() {
  return (
    <div className="landing">
      <section className="hero-panel">
        <div>
          <span className="eyebrow">AI food ordering for India</span>
          <h1>Cravings, understood.</h1>
          <p>
            Tell Twiggy Genie what you want. It searches menus, respects dietary
            limits, previews your order, and asks before placing it.
          </p>
          <div className="hero-actions">
            <Link className="button primary" to="/restaurants">
              Explore restaurants
            </Link>
            <Link className="button secondary" to="/genie">
              Chat with Genie
            </Link>
          </div>
        </div>
        <div className="hero-card">
          <span className="hero-card-label">Try a request</span>
          <p>“Spicy vegetarian food under ₹300, no peanuts, delivered soon.”</p>
          <div className="hero-card-footer">
            <span>Diet-safe</span>
            <span>Preview first</span>
            <span>Confirm before order</span>
          </div>
        </div>
      </section>
      <section className="feature-grid">
        <article>
          <strong>01</strong>
          <h2>Search naturally</h2>
          <p>Describe cuisine, budget, spice, diet, or allergens in plain language.</p>
        </article>
        <article>
          <strong>02</strong>
          <h2>Preview every detail</h2>
          <p>See backend-calculated prices, ETA, and the full cart before ordering.</p>
        </article>
        <article>
          <strong>03</strong>
          <h2>Stay in control</h2>
          <p>Orders are placed only after explicit confirmation and server validation.</p>
        </article>
      </section>
    </div>
  )
}
