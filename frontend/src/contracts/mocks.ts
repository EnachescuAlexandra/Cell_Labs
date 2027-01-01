/** Fixed fixtures only. Transition calculation belongs exclusively to Python. */
import rule30 from '../../../backend/automata/ir/rule_30.json';
import fire from '../../../backend/automata/ir/forest_fire_stochastic.json';
import sandpile from '../../../backend/automata/ir/sandpile.json';
import diffusion from '../../../backend/automata/ir/diffusion.json';
import ant from '../../../backend/automata/ir/langtons_ant.json';
import life from '../../../backend/automata/game_of_life.json';
import { parseConfig } from './validate';
import type { ActiveSimulationContext } from './context';
import type { ParseResult } from './parse';
import type { ClarificationResult } from './clarification';
import type { AnalysisResult } from './analysis';
import type { APIError, FullStateRecord } from './storage';
import type { Capabilities, CatalogClient, SimulationClient, StateRequest } from './simulation';

export const fixtureCatalog = {
  rule_30: parseConfig(rule30), forest_fire_stochastic: parseConfig(fire),
  sandpile: parseConfig(sandpile), diffusion: parseConfig(diffusion), langtons_ant: parseConfig(ant),
};
export const legacyFixture = life;
export const mockCatalog: CatalogClient = {
  async list() { return Object.entries(fixtureCatalog).map(([id, config]) => ({ id, name: config.automaton.name })); },
  async load(id) {
    const entry = Object.entries(fixtureCatalog).find(([key]) => key === id);
    if (!entry) throw new Error('Mock catalog item not found.');
    return structuredClone(entry[1]);
  },
};

// Static expected Rule 30 frame. Requests outside this one-step scenario fail explicitly.
export const mockSimulation: SimulationClient = {
  async run(request, signal) {
    if (signal.aborted) throw new Error('Mock request aborted.');
    if (request.automaton.name !== 'Rule 30' || request.generations !== 1
      || (request.state.schedule_position ?? 0) !== 0
      || JSON.stringify(request.state.grid) !== JSON.stringify(rule30.initial_state)) {
      throw new Error('Mock supports the supplied initial Rule 30 fixture for one step.');
    }
    const final_state = { ...structuredClone(request.state), grid: [['0','0','0','0','0','0','0','0','0','1','1','1','0','0','0','0','0','0','0','0','0']], schedule_position: 1 };
    return { final_state, history: request.retain_history ? [structuredClone(request.state), structuredClone(final_state)] : null };
  },
};

export const mockError: APIError = { error: { message: 'Mock validation failed.', details: [{ field: 'automaton', message: 'Unsupported combination.' }] } };
export const mockParse: ParseResult = { status: 'parsed', definition: fixtureCatalog.rule_30.automaton, diagnostics: [], provenance: [{ source: 'Rule 30', start: 0, end: 7 }] };
export const mockClarification: ClarificationResult = { context_id: 'mock-context', valid: false, diagnostics: [], questions: [{ id: 'boundary', message: 'Choose a boundary.', options: ['fixed', 'toroidal'] }] };
export const mockAnalysis: AnalysisResult = { status: 'UNKNOWN', generation: null, state: null, count: null, cycle_length: null, explanation: 'Mock analysis has no proof within its bound.' };
export const mockContext: ActiveSimulationContext = { id: 'mock-context', definition: fixtureCatalog.rule_30.automaton, initial_state: { grid: rule30.initial_state }, current_state: { grid: rule30.initial_state } };
export const mockStoredRecord: FullStateRecord = { format: 'cellab-full-state', version: 1, automaton: mockContext.definition, initial_state: mockContext.initial_state, final_state: mockContext.current_state, history: null };

/** Proposed A/C/D route mocks. They implement transport examples, without those owners' backend logic. */
export const sharedMocks = {
  async parse(): Promise<ParseResult> { return structuredClone(mockParse); },
  async clarify(): Promise<ClarificationResult> { return structuredClone(mockClarification); },
  async analyze(): Promise<AnalysisResult> { return structuredClone(mockAnalysis); },
  async context(): Promise<ActiveSimulationContext> { return structuredClone(mockContext); },
  async save(): Promise<{ id: string; message: string }> { return { id: 'mock-record', message: 'Mock record saved.' }; },
  async load(): Promise<FullStateRecord> { return structuredClone(mockStoredRecord); },
  async fail(): Promise<never> { throw new Error(mockError.error.message); },
};

export const mockCapabilities: Capabilities = {
  topologies: ['grid2d', 'line1d'], policies: ['synchronous', 'async_scan', 'async_random', 'stable_iterate'],
  actions: ['set_state', 'numeric', 'move'], seeded: true, numeric: true, agents: true,
  unsupported: ['interact', 'mixed numeric/agent layers'], validation_available: false,
};

/** Route-equivalent adapters for consumers that need init/next/run/catalog/capabilities. */
export const simulationMocks = {
  catalog: mockCatalog,
  async capabilities(): Promise<Capabilities> { return structuredClone(mockCapabilities); },
  async init() { return structuredClone(mockContext.initial_state); },
  async validate() { return structuredClone(fixtureCatalog.rule_30); },
  async next(request: StateRequest, signal: AbortSignal) {
    return mockSimulation.run({ ...request, generations: 1 }, signal);
  },
  run: mockSimulation.run,
};
