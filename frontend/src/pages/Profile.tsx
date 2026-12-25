/* oxlint-disable react/set-state-in-effect */
import { useEffect, useState, type FormEvent } from 'react'
import { useAuth } from '../context/AuthContext'
import { apiRequest } from '../lib/api'
import type { Address, Diet } from '../types'

export function ProfilePage() {
  const { token, user, refreshUser } = useAuth()
  const [addresses, setAddresses] = useState<Address[]>([])
  const [fullName, setFullName] = useState('')
  const [diet, setDiet] = useState<Diet>('veg')
  const [city, setCity] = useState('')
  const [allergens, setAllergens] = useState('')
  const [addressLine, setAddressLine] = useState('')
  const [addressCity, setAddressCity] = useState('')
  const [message, setMessage] = useState('')

  useEffect(() => {
    if (!user) return
    setFullName(user.full_name)
    setDiet(user.diet)
    setCity(user.city)
    setAllergens(user.allergens.join(', '))
  }, [user])

  useEffect(() => {
    if (!token) return
    apiRequest<Address[]>('/api/users/me/addresses', {}, token)
      .then(setAddresses)
      .catch(() => setAddresses([]))
  }, [token])

  const saveProfile = async (event: FormEvent) => {
    event.preventDefault()
    await apiRequest('/api/users/me', {
      method: 'PATCH',
      body: JSON.stringify({
        full_name: fullName,
        diet,
        city,
        allergens: allergens.split(',').map((item) => item.trim()).filter(Boolean),
      }),
    }, token)
    await refreshUser()
    setMessage('Profile saved')
  }

  const addAddress = async (event: FormEvent) => {
    event.preventDefault()
    const address = await apiRequest<Address>('/api/users/me/addresses', {
      method: 'POST',
      body: JSON.stringify({
        label: 'Home',
        address_line: addressLine,
        city: addressCity,
        is_default: true,
      }),
    }, token)
    setAddresses((current) => [...current, address])
    setAddressLine('')
    setAddressCity('')
    setMessage('Address added')
  }

  return (
    <div className="page profile-page">
      <div className="section-heading">
        <div>
          <span className="eyebrow">Your preferences</span>
          <h1>Profile & delivery</h1>
        </div>
      </div>
      <div className="profile-grid">
        <form className="panel" onSubmit={saveProfile}>
          <h2>Food preferences</h2>
          <label>Full name<input value={fullName} onChange={(event) => setFullName(event.target.value)} /></label>
          <label>Diet<select value={diet} onChange={(event) => setDiet(event.target.value as Diet)}><option value="veg">Vegetarian</option><option value="jain">Jain</option><option value="eggetarian">Eggetarian</option><option value="nonveg">Non-vegetarian</option></select></label>
          <label>City<input value={city} onChange={(event) => setCity(event.target.value)} /></label>
          <label>Allergens<input value={allergens} onChange={(event) => setAllergens(event.target.value)} /></label>
          <button className="button primary">Save profile</button>
        </form>
        <form className="panel" onSubmit={addAddress}>
          <h2>Delivery address</h2>
          <label>Address line<input value={addressLine} onChange={(event) => setAddressLine(event.target.value)} required /></label>
          <label>City<input value={addressCity} onChange={(event) => setAddressCity(event.target.value)} required /></label>
          <button className="button secondary">Add address</button>
          <div className="address-list">
            {addresses.map((address) => (
              <div key={address.id}><strong>{address.label}</strong><span>{address.address_line}, {address.city}</span></div>
            ))}
          </div>
        </form>
      </div>
      {message && <div className="status-box">{message}</div>}
    </div>
  )
}
