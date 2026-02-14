// Pipeline stages
export type PipelineStage = 'interpreter' | 'parts_selector' | 'validator' | 'cad_generator' | 'wiring_generator' | 'firmware_generator' | 'assembly_generator'
export type StageStatus = 'pending' | 'running' | 'completed' | 'error'

export interface StageProgress {
  stage: PipelineStage
  status: StageStatus
  data?: unknown
  error?: string
}

// Device Spec
export interface SensorReq { type: string; range?: string; accuracy?: string }
export interface ActuatorReq { type: string; specs?: string }
export interface DisplayReq { type: string; size?: string }
export interface Requirements {
  sensors: SensorReq[]
  actuators: ActuatorReq[]
  display?: DisplayReq
  connectivity: string[]
  power: 'usb' | 'battery' | 'both'
  ui_elements: string[]
}
export interface Constraints {
  max_size_mm?: number[]
  budget_usd?: number
  indoor_outdoor: 'indoor' | 'outdoor' | 'both'
}
export interface DeviceSpec {
  name: string
  description: string
  category: 'handheld' | 'desk' | 'wall_mount' | 'wearable'
  platform_preference: 'esp32' | 'pico' | 'auto'
  requirements: Requirements
  constraints: Constraints
}

// BOM
export interface BOMEntry {
  part_mpn: string
  name: string
  quantity: number
  unit_price: number
  category: string
  supplier_url: string
  notes: string
}
export interface BOM {
  board: BOMEntry
  components: BOMEntry[]
  power: BOMEntry[]
  mechanical: BOMEntry[]
  total_cost: number
  all_entries: BOMEntry[]
}

// Validation
export interface ValidationCheck { name: string; passed: boolean; details: string; severity: string }
export interface ValidationReport { checks: ValidationCheck[]; suggestions: string[]; passed: boolean }

// Enclosure
export interface ComponentPosition { part_mpn: string; x_mm: number; y_mm: number; z_mm: number; rotation_deg: number }
export interface EnclosureDesign { stl_path: string; step_path: string; gltf_path: string; dimensions_mm: number[]; component_positions: ComponentPosition[]; features: string[] }

// Wiring
export interface Connection { from_part: string; from_pin: string; to_part: string; to_pin: string; wire_color: string; signal_type: string }
export interface PinAssignment { board_pin: string; connected_to: string; function: string }
export interface WiringDiagram { svg_content: string; connections: Connection[]; pin_assignments: PinAssignment[]; buses: Record<string, unknown>[] }

// Firmware
export interface FirmwareFile { path: string; content: string }
export interface FirmwareDependency { name: string; version: string }
export interface FirmwareProject { platform: 'esp32_arduino' | 'pico_micropython'; files: FirmwareFile[]; dependencies: FirmwareDependency[]; build_instructions: string }

// Assembly
export interface AssemblyStep { order: number; title: string; description: string; parts_needed: string[]; tip: string }
export interface AssemblyGuide { steps: AssemblyStep[]; tools_needed: string[]; estimated_time_minutes: number; difficulty: 'beginner' | 'intermediate' | 'advanced' }

// Build state
export interface BuildResult {
  project_id: string
  device_spec?: DeviceSpec
  bom?: BOM
  validation?: ValidationReport
  enclosure?: EnclosureDesign
  wiring?: WiringDiagram
  firmware?: FirmwareProject
  assembly?: AssemblyGuide
}
