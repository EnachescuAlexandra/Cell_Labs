import type { ExecutionState, IRDefinition } from './ir';
export interface SimulationConfig { automaton: IRDefinition; initial_state: string[][] }
export interface StateRequest {
  automaton: IRDefinition;
  state: ExecutionState;
  generations: number;
  retain_history: boolean;
}
export interface StateResult { final_state: ExecutionState; history: ExecutionState[] | null }
export interface SimulationClient { run(request: StateRequest, signal: AbortSignal): Promise<StateResult> }

export const liveClient: SimulationClient = {
  async run(request, signal) {
    const response = await fetch('/api/v2/simulations/run', {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(request), signal,
    });
    if (!response.ok) throw new Error(`Simulation failed (${response.status}). Verify backend integration and configuration.`);
    return response.json();
  },
};
