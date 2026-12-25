/* oxlint-disable react/set-state-in-effect, react-hooks/exhaustive-deps */
import { useEffect, useRef, useState, type FormEvent } from 'react'
import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'
import { useAuth } from '../context/AuthContext'
import { apiRequest, apiUrl } from '../lib/api'
import type { Cart, ChatMessage, GenieEvent } from '../types'

function parseSseChunk(chunk: string): GenieEvent | null {
  const lines = chunk.split('\n')
  let data = ''
  for (const line of lines) {
    if (line.startsWith('data:')) data += line.slice(5).trimStart()
  }
  if (!data) return null
  return JSON.parse(data) as GenieEvent
}

function appendSseBuffer(
  buffer: string,
  chunk: string,
): { events: GenieEvent[]; remainder: string } {
  const combined = (buffer + chunk).replace(/\r\n/g, '\n')
  const parts = combined.split('\n\n')
  const remainder = parts.pop() ?? ''
  const events = parts
    .map(parseSseChunk)
    .filter((event): event is GenieEvent => event !== null)
  return { events, remainder }
}

export function ChatPage() {
  const { token } = useAuth()
  const [message, setMessage] = useState('')
  const [conversationId, setConversationId] = useState<string>()
  const [messages, setMessages] = useState<ChatMessage[]>([])
  const [cart, setCart] = useState<Cart | null>(null)
  const [streaming, setStreaming] = useState(false)
  const [error, setError] = useState('')
  const bottomRef = useRef<HTMLDivElement>(null)

  const refreshCart = async () => {
    if (!token) return
    try {
      setCart(await apiRequest<Cart>('/api/cart', {}, token))
    } catch {
      setCart(null)
    }
  }

  useEffect(() => {
    void refreshCart()
  }, [token])

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])

  const updateAssistant = (
    assistantId: string,
    update: (message: ChatMessage) => ChatMessage,
  ) => {
    setMessages((current) =>
      current.map((message) =>
        message.id === assistantId ? update(message) : message,
      ),
    )
  }

  const send = async (event: FormEvent) => {
    event.preventDefault()
    if (!message.trim() || !token) return
    const requestMessage = message
    const userId = crypto.randomUUID()
    const assistantId = crypto.randomUUID()
    setMessage('')
    setStreaming(true)
    setError('')
    setMessages((current) => [
      ...current,
      {
        id: userId,
        role: 'user',
        content: requestMessage,
        status: 'complete',
        toolCalls: [],
      },
      {
        id: assistantId,
        role: 'assistant',
        content: '',
        status: 'streaming',
        toolCalls: [],
      },
    ])

    try {
      const response = await fetch(apiUrl('/api/genie/chat'), {
        method: 'POST',
        headers: {
          Authorization: `Bearer ${token}`,
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          message: requestMessage,
          conversation_id: conversationId,
        }),
      })
      if (!response.ok || !response.body) {
        throw new Error(`Chat request failed (${response.status})`)
      }

      const reader = response.body.getReader()
      const decoder = new TextDecoder()
      let buffer = ''
      while (true) {
        const { done, value } = await reader.read()
        buffer += decoder.decode(value, { stream: !done })
        const parsedBuffer = appendSseBuffer(buffer, '')
        buffer = parsedBuffer.remainder
        const parsedEvents = parsedBuffer.events
        if (done && buffer.trim()) {
          const finalEvent = parseSseChunk(buffer)
          if (finalEvent) parsedEvents.push(finalEvent)
          buffer = ''
        }
        for (const parsed of parsedEvents) {
          if (parsed.type === 'conversation' && parsed.conversation_id) {
            setConversationId(parsed.conversation_id)
          }
          if (parsed.type === 'token' && parsed.text) {
            updateAssistant(assistantId, (assistant) => ({
              ...assistant,
              content: assistant.content + parsed.text,
            }))
          }
          if (parsed.type === 'tool_start' && parsed.name) {
            updateAssistant(assistantId, (assistant) => ({
              ...assistant,
              toolCalls: [
                ...assistant.toolCalls,
                { name: parsed.name!, status: 'running' },
              ],
            }))
          }
          if (parsed.type === 'tool_result') {
            void refreshCart()
            updateAssistant(assistantId, (assistant) => {
              const index = [...assistant.toolCalls]
                .map((tool) => tool.name)
                .lastIndexOf(parsed.name ?? '')
              if (index < 0) return assistant
              const toolCalls = [...assistant.toolCalls]
              toolCalls[index] = {
                name: parsed.name ?? '',
                status: parsed.success ? 'complete' : 'failed',
              }
              return { ...assistant, toolCalls }
            })
          }
          if (parsed.type === 'error') {
            updateAssistant(assistantId, (assistant) => ({
              ...assistant,
              status: 'error',
              error: parsed.message ?? 'Gemini request failed',
            }))
          }
          if (parsed.type === 'done') {
            updateAssistant(assistantId, (assistant) => ({
              ...assistant,
              status:
                assistant.status === 'error' ? 'error' : 'complete',
            }))
          }
        }
        if (done) break
      }
    } catch (err) {
      const messageText =
        err instanceof Error ? err.message : 'Chat failed'
      setError(messageText)
      updateAssistant(assistantId, (assistant) => ({
        ...assistant,
        status: 'error',
        error: messageText,
      }))
    } finally {
      setStreaming(false)
    }
  }

  return (
    <div className="chat-page">
      <section className="chat-panel">
        <div className="chat-heading">
          <div>
            <span className="eyebrow">Twiggy Genie</span>
            <h1>Ask for your meal</h1>
          </div>
          {conversationId && <small>Conversation {conversationId.slice(0, 8)}</small>}
        </div>
        <div className="chat-stream">
          {!messages.length && (
            <div className="chat-empty">
              Try: “Spicy vegetarian food under ₹300 with no peanuts.”
            </div>
          )}
          {messages.map((chatMessage) => (
            <div
              key={chatMessage.id}
              className={`chat-message-row ${chatMessage.role}`}
            >
              <div className={`chat-bubble ${chatMessage.role}`}>
                {chatMessage.role === 'user' ? (
                  <p>{chatMessage.content}</p>
                ) : (
                  <>
                    {chatMessage.toolCalls.length > 0 && (
                      <details className="tool-trace">
                        <summary>
                          {chatMessage.toolCalls.some(
                            (tool) => tool.status === 'running',
                          )
                            ? 'Running tools'
                            : 'Tool activity'}
                        </summary>
                        {chatMessage.toolCalls.map((tool, index) => (
                          <span key={`${tool.name}-${index}`}>
                            {tool.status === 'running'
                              ? 'Running'
                              : tool.status === 'complete'
                                ? 'Completed'
                                : 'Failed'}{' '}
                            {tool.name}
                          </span>
                        ))}
                      </details>
                    )}
                    {chatMessage.content && (
                      <ReactMarkdown remarkPlugins={[remarkGfm]}>
                        {chatMessage.content}
                      </ReactMarkdown>
                    )}
                    {chatMessage.status === 'streaming' &&
                      !chatMessage.content && (
                        <span className="typing-indicator">
                          <i />
                          <i />
                          <i />
                        </span>
                      )}
                    {chatMessage.error && (
                      <p className="error-text">{chatMessage.error}</p>
                    )}
                  </>
                )}
              </div>
            </div>
          ))}
          <div ref={bottomRef} />
        </div>
        {error && <div className="error-box">{error}</div>}
        <form className="chat-input" onSubmit={send}>
          <input value={message} onChange={(event) => setMessage(event.target.value)} placeholder="Tell Genie what you want..." disabled={streaming} />
          <button className="button primary" disabled={streaming}>Send</button>
        </form>
      </section>
      <aside className="cart-panel">
        <div className="cart-heading"><h2>Live cart</h2><strong>₹{cart?.subtotal ?? '0.00'}</strong></div>
        {!cart?.items.length && <div className="empty-state">Your cart is empty.</div>}
        {cart?.items.map((item) => (
          <div className="cart-item" key={item.id}>
            <div><strong>{item.dish_name}</strong><span>× {item.quantity}</span></div>
            <strong>₹{item.line_total}</strong>
          </div>
        ))}
        {cart?.items.length ? <p className="cart-note">The agent will preview this cart before ordering.</p> : null}
      </aside>
    </div>
  )
}
