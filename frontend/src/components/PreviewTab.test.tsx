import { render, screen } from '@testing-library/react'
import PreviewTab from './PreviewTab'
import type { EnclosureDesign } from '../types'

const mockEnclosure: EnclosureDesign = {
  stl_path: 'enclosure.stl',
  step_path: 'enclosure.step',
  gltf_path: 'enclosure.gltf',
  dimensions_mm: [80, 50, 30],
  component_positions: [],
  features: ['ventilation_slots', 'mounting_tabs'],
}

test('shows waiting when no enclosure', () => {
  render(<PreviewTab />)
  expect(screen.getByText(/waiting/i)).toBeInTheDocument()
})

test('shows dimensions', () => {
  render(<PreviewTab enclosure={mockEnclosure} projectId="test" />)
  expect(screen.getByText(/80 × 50 × 30 mm/)).toBeInTheDocument()
})

test('shows features', () => {
  render(<PreviewTab enclosure={mockEnclosure} projectId="test" />)
  expect(screen.getByText('ventilation_slots')).toBeInTheDocument()
})

test('shows download buttons', () => {
  render(<PreviewTab enclosure={mockEnclosure} projectId="test" />)
  expect(screen.getByText('Download STL')).toBeInTheDocument()
  expect(screen.getByText('Download STEP')).toBeInTheDocument()
})
