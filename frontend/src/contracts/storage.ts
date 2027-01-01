import type { Config, Grid, Result } from '../api';
import type { ExecutionState, IRDefinition } from './ir';
export type { Config as LegacyConfig, Grid as LegacyGrid, Result as LegacyResult };
export interface StoredExperiment { id: string; message: string }
export interface FullStateRecord { format: 'cellab-full-state'; version: 1; automaton: IRDefinition; initial_state: ExecutionState; final_state: ExecutionState; history: ExecutionState[] | null }
export interface APIError { error: { message: string; details: { field?: string; message: string }[] } }
