import { render, screen } from '@testing-library/react'
import ProgressBar from './ProgressBar'
import type { StageState } from '../hooks/useBuild'

const mockStages: StageState[] = [
  { stage: 'interpreter', label: 'Interpreting prompt', status: 'completed' },
  { stage: 'parts_selector', label: 'Selecting parts', status: 'running' },
  { stage: 'validator', label: 'Validating design', status: 'pending' },
  { stage: 'cad_generator', label: 'Generating enclosure', status: 'pending' },
  { stage: 'wiring_generator', label: 'Creating wiring diagram', status: 'pending' },
  { stage: 'firmware_generator', label: 'Generating firmware', status: 'pending' },
  { stage: 'assembly_generator', label: 'Writing assembly guide', status: 'pending' },
]

test('renders nothing when not visible', () => {
  const { container } = render(<ProgressBar stages={mockStages} isVisible={false} />)
  expect(container.firstChild).toBeNull()
})

test('renders all stages when visible', () => {
  render(<ProgressBar stages={mockStages} isVisible={true} />)
  expect(screen.getByText('Interpreting prompt')).toBeInTheDocument()
  expect(screen.getByText('Selecting parts')).toBeInTheDocument()
  expect(screen.getByText('Validating design')).toBeInTheDocument()
})

test('shows checkmark for completed stages', () => {
  render(<ProgressBar stages={mockStages} isVisible={true} />)
  const completedStage = screen.getByText('✓')
  expect(completedStage).toBeInTheDocument()
})

test('shows running indicator for active stage', () => {
  render(<ProgressBar stages={mockStages} isVisible={true} />)
  const runningStage = screen.getByText('◉')
  expect(runningStage).toBeInTheDocument()
})
