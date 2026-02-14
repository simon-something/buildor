import { render, screen } from '@testing-library/react'
import App from './App'

test('renders app title', () => {
  render(<App />)
  expect(screen.getByText('Buildor')).toBeInTheDocument()
})

test('renders prompt input', () => {
  render(<App />)
  expect(screen.getByPlaceholderText(/describe what you want/i)).toBeInTheDocument()
})
