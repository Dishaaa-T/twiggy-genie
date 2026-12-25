import {
  cleanup,
  fireEvent,
  render,
  screen,
  waitFor,
} from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { ChatPage } from './Chat'

vi.mock('../context/AuthContext', () => ({
  useAuth: () => ({ token: 'test-token' }),
}))

vi.mock('../lib/api', () => ({
  apiRequest: vi.fn().mockResolvedValue({
    cart_id: 'cart',
    status: 'active',
    items: [],
    subtotal: '0',
  }),
  apiUrl: () => 'http://test/api/genie/chat',
}))

describe('ChatPage', () => {
  afterEach(() => {
    cleanup()
    vi.restoreAllMocks()
  })

  it('renders one user bubble and updates one assistant bubble', async () => {
    const encoder = new TextEncoder()
    const chunks = [
      'event: conversation\ndata: {"type":"conversation","conversation_id":"abc"}\n\n',
      'event: token\ndata: {"type":"token","text":"Hello "}\n\n',
      'event: token\ndata: {"type":"token","text":"world"}\n\n',
      'event: done\ndata: {"type":"done"}\n\n',
    ]
    let index = 0
    const reader = {
      read: vi.fn(async () => {
        if (index >= chunks.length) return { done: true, value: undefined }
        return {
          done: false,
          value: encoder.encode(chunks[index++]),
        }
      }),
    }

    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue({
        ok: true,
        body: { getReader: () => reader },
      }),
    )

    const { container } = render(<ChatPage />)
    const input = screen.getByPlaceholderText(
      'Tell Genie what you want...',
    )
    fireEvent.change(input, { target: { value: 'Find food' } })
    fireEvent.submit(input.closest('form')!)

    await waitFor(() =>
      expect(screen.getByText('Hello world')).toBeInTheDocument(),
    )

    expect(
      container.querySelectorAll('.chat-message-row.user'),
    ).toHaveLength(1)
    expect(
      container.querySelectorAll('.chat-message-row.assistant'),
    ).toHaveLength(1)
    expect(screen.getByText('Find food')).toBeInTheDocument()
  })

  it('keeps a long Markdown response in one assistant bubble', async () => {
    const encoder = new TextEncoder()
    const chunks = [
      'event: token\ndata: {"type":"token","text":"First paragraph.\\n\\n"}\n\n',
      'event: token\ndata: {"type":"token","text":"Second paragraph with ₹300.\\n\\n- Dosa\\n- Vada Pav"}\n\n',
      'event: done\ndata: {"type":"done"}\n\n',
    ]
    let index = 0
    const reader = {
      read: vi.fn(async () => {
        if (index >= chunks.length) return { done: true, value: undefined }
        return {
          done: false,
          value: encoder.encode(chunks[index++]),
        }
      }),
    }

    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue({
        ok: true,
        body: { getReader: () => reader },
      }),
    )

    const { container } = render(<ChatPage />)
    const input = screen.getByPlaceholderText(
      'Tell Genie what you want...',
    )
    fireEvent.change(input, { target: { value: 'Find food' } })
    fireEvent.submit(input.closest('form')!)

    await waitFor(() =>
      expect(
        container.querySelector('.chat-bubble.assistant'),
      ).toHaveTextContent('Second paragraph with ₹300'),
    )

    expect(
      container.querySelectorAll('.chat-message-row.assistant'),
    ).toHaveLength(1)
    expect(
      container.querySelector('.chat-bubble.assistant'),
    ).toHaveTextContent('Dosa')
    expect(
      container.querySelector('.chat-bubble.assistant'),
    ).toHaveTextContent('Vada Pav')
  })
})
