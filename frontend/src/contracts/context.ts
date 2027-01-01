import type { ExecutionState, IRDefinition } from './ir';
export interface ActiveSimulationContext { id: string; definition: IRDefinition; initial_state: ExecutionState; current_state: ExecutionState }
export interface ContextConsumer { onContextChange(context: ActiveSimulationContext): void }
