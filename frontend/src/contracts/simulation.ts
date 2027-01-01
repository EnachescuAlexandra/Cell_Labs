import type { Cell, ExecutionState, IRDefinition } from './ir';
import { parseConfig, parseResult, record } from './validate';
export interface SimulationConfig { automaton: IRDefinition; initial_state: Cell[][] }
export interface StateRequest {
  automaton: IRDefinition;
  state: ExecutionState;
  generations: number;
  retain_history: boolean;
}
export interface StateResult { final_state: ExecutionState; history: ExecutionState[] | null }
export interface SimulationClient { run(request: StateRequest, signal: AbortSignal): Promise<StateResult> }

export interface CatalogEntry { id: string; name: string }
export interface CatalogClient {
  list(signal: AbortSignal): Promise<CatalogEntry[]>;
  load(id: string, signal: AbortSignal): Promise<SimulationConfig>;
}
export interface Capabilities {
  topologies: string[]; policies: string[]; actions: string[];
  seeded: boolean; numeric: boolean; agents: boolean; unsupported: string[];
  validation_available?: boolean;
  numeric_operations?: Record<string, string[]>;
}

export const liveCatalog: CatalogClient = {
  async list(signal) {
    const response = await fetch('/api/v2/automata', { signal });
    if (!response.ok) throw new Error('Cannot connect to the automaton catalog.');
    const data: unknown = await response.json();
    if (!Array.isArray(data)) throw new Error('Invalid catalog response.');
    return data.map(item => {
      if (!record(item) || typeof item.id !== 'string' || typeof item.name !== 'string') throw new Error('Invalid catalog entry.');
      return { id: item.id, name: item.name };
    });
  },
  async load(id, signal) {
    const response = await fetch(`/api/v2/automata/${encodeURIComponent(id)}`, { signal });
    if (!response.ok) throw new Error('Cannot load the selected automaton.');
    return parseConfig(await response.json());
  },
};

export const liveClient: SimulationClient = {
  async run(request, signal) {
    const response = await fetch('/api/v2/simulations/run', {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(request), signal,
    });
    if (!response.ok) throw new Error(`Simulation failed (${response.status}). Verify backend integration and configuration.`);
    return parseResult(await response.json());
  },
};
