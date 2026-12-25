export type Diet = 'veg' | 'jain' | 'eggetarian' | 'nonveg'

export interface UserProfile {
  id: string
  email: string
  full_name: string
  phone?: string | null
  diet: Diet
  allergens: string[]
  default_budget: string
  city: string
  created_at: string
  updated_at: string
}

export interface Address {
  id: string
  label: string
  address_line: string
  city: string
  latitude?: number | null
  longitude?: number | null
  is_default: boolean
  created_at: string
}

export interface Restaurant {
  id: string
  name: string
  city: string
  cuisine: string[]
  description?: string | null
  latitude?: number | null
  longitude?: number | null
  rating?: string | null
  open_hours: unknown
  is_open: boolean
  price_band?: string | null
}

export interface Dish {
  id: string
  restaurant_id: string
  name: string
  description?: string | null
  price: string
  is_veg: boolean
  is_jain_friendly: boolean
  spice_level?: string | null
  allergens: string[]
  category?: string | null
  prep_time_minutes: number
  rating?: string | null
  is_available: boolean
}

export interface CartItem {
  id: string
  dish_id: string
  dish_name: string
  quantity: number
  unit_price: string
  line_total: string
  special_instructions?: string | null
  is_veg: boolean
  is_jain_friendly: boolean
  allergens: string[]
  spice_level?: string | null
  prep_time_minutes: number
}

export interface Cart {
  cart_id: string
  status: string
  restaurant_id?: string | null
  items: CartItem[]
  subtotal: string
}

export interface OrderPreview {
  cart_id: string
  restaurant_id: string
  address_id: string
  address_line: string
  city: string
  items: CartItem[]
  subtotal: string
  delivery_fee: string
  total: string
  estimated_delivery_minutes: number
  distance_km?: number | null
  travel_minutes: number
  eta_source: 'coordinates' | 'fallback'
  requires_second_confirmation: boolean
}

export interface OrderItem {
  id: string
  dish_id: string
  dish_name: string
  unit_price: string
  quantity: number
  line_total: string
}

export interface StatusHistory {
  old_status?: string | null
  new_status: string
  changed_at: string
  note?: string | null
}

export interface Order {
  id: string
  user_id: string
  restaurant_id: string
  address_id: string
  status: string
  subtotal: string
  delivery_fee: string
  total: string
  estimated_delivery_minutes?: number | null
  placed_at: string
  updated_at: string
  items: OrderItem[]
  status_history: StatusHistory[]
}

export interface GenieEvent {
  type:
    | 'conversation'
    | 'tool_start'
    | 'tool_result'
    | 'token'
    | 'error'
    | 'done'
  conversation_id?: string
  name?: string
  arguments?: Record<string, unknown>
  success?: boolean
  result?: unknown
  text?: string
  message?: string
}

export interface ChatMessage {
  id: string
  role: 'user' | 'assistant'
  content: string
  status: 'streaming' | 'complete' | 'error'
  error?: string
  toolCalls: Array<{
    name: string
    status: 'running' | 'complete' | 'failed'
  }>
}
