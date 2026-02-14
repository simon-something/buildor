import { render, screen, fireEvent } from '@testing-library/react'
import PromptInput from './PromptInput'

test('renders textarea and button', () => {
  render(<PromptInput onSubmit={() => {}} isBuilding={false} />)
  expect(screen.getByPlaceholderText(/describe what you want/i)).toBeInTheDocument()
  expect(screen.getByText('Build →')).toBeInTheDocument()
})

test('button is disabled when input is empty', () => {
  render(<PromptInput onSubmit={() => {}} isBuilding={false} />)
  expect(screen.getByText('Build →')).toBeDisabled()
})

test('button calls onSubmit with prompt text', () => {
  const mockSubmit = vi.fn()
  render(<PromptInput onSubmit={mockSubmit} isBuilding={false} />)
  const textarea = screen.getByPlaceholderText(/describe what you want/i)
  fireEvent.change(textarea, { target: { value: 'A CO2 monitor' } })
  fireEvent.click(screen.getByText('Build →'))
  expect(mockSubmit).toHaveBeenCalledWith('A CO2 monitor')
})

test('shows Building... when isBuilding is true', () => {
  render(<PromptInput onSubmit={() => {}} isBuilding={true} />)
  expect(screen.getByText('Building...')).toBeInTheDocument()
})

test('textarea is disabled when building', () => {
  render(<PromptInput onSubmit={() => {}} isBuilding={true} />)
  expect(screen.getByPlaceholderText(/describe what you want/i)).toBeDisabled()
})
