import { render, screen, fireEvent } from '@testing-library/react'
import RefineInput from './RefineInput'

test('renders textarea and refine button', () => {
  render(<RefineInput onSubmit={() => {}} isBuilding={false} />)
  expect(screen.getByPlaceholderText(/describe what to change/i)).toBeInTheDocument()
  expect(screen.getByText('Refine')).toBeInTheDocument()
})

test('button is disabled when input is empty', () => {
  render(<RefineInput onSubmit={() => {}} isBuilding={false} />)
  expect(screen.getByText('Refine')).toBeDisabled()
})

test('button calls onSubmit with prompt text', () => {
  const mockSubmit = vi.fn()
  render(<RefineInput onSubmit={mockSubmit} isBuilding={false} />)
  const textarea = screen.getByPlaceholderText(/describe what to change/i)
  fireEvent.change(textarea, { target: { value: 'Use a TFT display' } })
  fireEvent.click(screen.getByText('Refine'))
  expect(mockSubmit).toHaveBeenCalledWith('Use a TFT display')
})

test('clears input after submit', () => {
  const mockSubmit = vi.fn()
  render(<RefineInput onSubmit={mockSubmit} isBuilding={false} />)
  const textarea = screen.getByPlaceholderText(/describe what to change/i) as HTMLTextAreaElement
  fireEvent.change(textarea, { target: { value: 'Add Bluetooth' } })
  fireEvent.click(screen.getByText('Refine'))
  expect(textarea.value).toBe('')
})

test('shows Refining... when isBuilding is true', () => {
  render(<RefineInput onSubmit={() => {}} isBuilding={true} />)
  expect(screen.getByText('Refining...')).toBeInTheDocument()
})

test('textarea is disabled when building', () => {
  render(<RefineInput onSubmit={() => {}} isBuilding={true} />)
  expect(screen.getByPlaceholderText(/describe what to change/i)).toBeDisabled()
})

test('renders label text', () => {
  render(<RefineInput onSubmit={() => {}} isBuilding={false} />)
  expect(screen.getByText('Refine your project')).toBeInTheDocument()
})
