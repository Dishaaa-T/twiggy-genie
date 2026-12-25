import { render, screen } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { describe, expect, it } from 'vitest'
import { Landing } from './Landing'

describe('Landing', () => {
  it('shows the main ordering actions', () => {
    render(
      <MemoryRouter>
        <Landing />
      </MemoryRouter>,
    )

    expect(screen.getByRole('heading', { name: 'Cravings, understood.' })).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Explore restaurants' })).toHaveAttribute(
      'href',
      '/restaurants',
    )
    expect(screen.getByRole('link', { name: 'Chat with Genie' })).toHaveAttribute(
      'href',
      '/genie',
    )
  })
})
