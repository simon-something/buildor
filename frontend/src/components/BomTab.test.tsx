import { render, screen } from '@testing-library/react'
import BomTab from './BomTab'
import type { BOM } from '../types'

const mockBom: BOM = {
  board: { part_mpn: 'ESP32', name: 'ESP32 DevKit', quantity: 1, unit_price: 10, category: 'board', supplier_url: 'https://example.com', notes: '' },
  components: [
    { part_mpn: 'BME280', name: 'BME280 Sensor', quantity: 1, unit_price: 5.50, category: 'sensor', supplier_url: '', notes: '' },
  ],
  power: [],
  mechanical: [],
  total_cost: 15.50,
  all_entries: [
    { part_mpn: 'ESP32', name: 'ESP32 DevKit', quantity: 1, unit_price: 10, category: 'board', supplier_url: 'https://example.com', notes: '' },
    { part_mpn: 'BME280', name: 'BME280 Sensor', quantity: 1, unit_price: 5.50, category: 'sensor', supplier_url: '', notes: '' },
  ],
}

test('shows waiting message when no BOM', () => {
  render(<BomTab />)
  expect(screen.getByText(/waiting/i)).toBeInTheDocument()
})

test('renders parts table', () => {
  render(<BomTab bom={mockBom} />)
  expect(screen.getByText('ESP32 DevKit')).toBeInTheDocument()
  expect(screen.getByText('BME280 Sensor')).toBeInTheDocument()
})

test('shows total cost', () => {
  render(<BomTab bom={mockBom} />)
  expect(screen.getByText('$15.50')).toBeInTheDocument()
})

test('renders supplier link', () => {
  render(<BomTab bom={mockBom} />)
  const link = screen.getByText('Buy →')
  expect(link).toHaveAttribute('href', 'https://example.com')
  expect(link).toHaveAttribute('target', '_blank')
})
