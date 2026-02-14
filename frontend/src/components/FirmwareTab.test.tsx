import { render, screen, fireEvent } from '@testing-library/react'
import FirmwareTab from './FirmwareTab'
import type { FirmwareProject } from '../types'

const mockFirmware: FirmwareProject = {
  platform: 'esp32_arduino',
  files: [
    { path: 'src/main.cpp', content: 'void setup() {}\nvoid loop() {}' },
    { path: 'platformio.ini', content: '[env:esp32]' },
  ],
  dependencies: [{ name: 'Wire', version: '1.0' }],
  build_instructions: 'Upload via PlatformIO',
}

test('shows waiting when no firmware', () => {
  render(<FirmwareTab />)
  expect(screen.getByText(/waiting/i)).toBeInTheDocument()
})

test('renders file list', () => {
  render(<FirmwareTab firmware={mockFirmware} />)
  expect(screen.getAllByText('src/main.cpp').length).toBeGreaterThanOrEqual(1)
  expect(screen.getByText('platformio.ini')).toBeInTheDocument()
})

test('shows code content', () => {
  render(<FirmwareTab firmware={mockFirmware} />)
  expect(screen.getByText(/void setup/)).toBeInTheDocument()
})

test('switches files on click', () => {
  render(<FirmwareTab firmware={mockFirmware} />)
  fireEvent.click(screen.getByText('platformio.ini'))
  expect(screen.getByText('[env:esp32]')).toBeInTheDocument()
})

test('shows platform and dependencies', () => {
  render(<FirmwareTab firmware={mockFirmware} />)
  expect(screen.getByText(/esp32_arduino/)).toBeInTheDocument()
  expect(screen.getByText(/Wire/)).toBeInTheDocument()
})
