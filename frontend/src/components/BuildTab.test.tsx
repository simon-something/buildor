import { render, screen } from '@testing-library/react'
import BuildTab from './BuildTab'
import type { AssemblyGuide } from '../types'

const mockAssembly: AssemblyGuide = {
  steps: [
    { order: 1, title: 'Mount the board', description: 'Secure ESP32 to standoffs', parts_needed: ['ESP32', 'M3 standoffs'], tip: 'Use nylon standoffs to prevent shorts' },
    { order: 2, title: 'Connect sensor', description: 'Wire BME280 to I2C bus', parts_needed: ['BME280', 'Dupont wires'], tip: '' },
  ],
  tools_needed: ['Screwdriver', 'Soldering iron'],
  estimated_time_minutes: 30,
  difficulty: 'beginner',
}

test('shows waiting when no assembly', () => {
  render(<BuildTab />)
  expect(screen.getByText(/waiting/i)).toBeInTheDocument()
})

test('renders steps in order', () => {
  render(<BuildTab assembly={mockAssembly} />)
  expect(screen.getByText('Mount the board')).toBeInTheDocument()
  expect(screen.getByText('Connect sensor')).toBeInTheDocument()
})

test('shows difficulty and time', () => {
  render(<BuildTab assembly={mockAssembly} />)
  expect(screen.getByText('beginner')).toBeInTheDocument()
  expect(screen.getByText('~30 min')).toBeInTheDocument()
})

test('shows tools needed', () => {
  render(<BuildTab assembly={mockAssembly} />)
  expect(screen.getByText(/Screwdriver/)).toBeInTheDocument()
})

test('shows parts needed per step', () => {
  render(<BuildTab assembly={mockAssembly} />)
  expect(screen.getByText('ESP32')).toBeInTheDocument()
  expect(screen.getByText('M3 standoffs')).toBeInTheDocument()
})
