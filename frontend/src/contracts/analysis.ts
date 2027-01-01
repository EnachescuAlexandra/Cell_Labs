import type { ExecutionState } from './ir';
/** Proposed full-state analysis envelope. Existing Q1–Q5 transports stay in their owner module. */
export interface AnalysisRequest { context_id: string; question: 'q1' | 'q2' | 'q3' | 'q4' | 'q5'; max_steps: number; generations?: number; state?: string; target?: ExecutionState }
export interface AnalysisResult { status: 'FOUND' | 'PROVEN_NO' | 'UNKNOWN'; generation: number | null; state: ExecutionState | null; count: number | null; cycle_length: number | null; explanation: string }
