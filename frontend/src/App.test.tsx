import { render, screen } from '@testing-library/react'
import App from './App'

test('renders app title', () => {
  render(<App />)
  expect(screen.getByText('Buildor')).toBeInTheDocument()
})

test('renders tagline', () => {
  render(<App />)
  expect(screen.getByText('Describe hardware, get a buildable prototype.')).toBeInTheDocument()
})
