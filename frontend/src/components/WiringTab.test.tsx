import { render, screen } from '@testing-library/react'
import WiringTab from './WiringTab'

test('shows waiting when no wiring', () => {
  render(<WiringTab />)
  expect(screen.getByText(/waiting/i)).toBeInTheDocument()
})

test('renders SVG content', () => {
  const wiring = { svg_content: '<svg data-testid="wiring-svg"><text>Test</text></svg>', connections: [], pin_assignments: [], buses: [] }
  const { container } = render(<WiringTab wiring={wiring} />)
  expect(container.querySelector('svg')).toBeInTheDocument()
})

test('renders pin assignment table', () => {
  const wiring = {
    svg_content: '', connections: [], buses: [],
    pin_assignments: [{ board_pin: 'GPIO21', connected_to: 'BME280', function: 'I2C SDA' }],
  }
  render(<WiringTab wiring={wiring} />)
  expect(screen.getByText('GPIO21')).toBeInTheDocument()
  expect(screen.getByText('I2C SDA')).toBeInTheDocument()
})
