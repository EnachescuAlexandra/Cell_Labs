import type {Grid} from '../api';

export type Status = 'FOUND' | 'PROVEN_NO' | 'UNKNOWN';
export type QuestionId = 'q1' | 'q2' | 'q3' | 'q4' | 'q5';

// Same shape as Answer.to_dict() in the backend.
export type Answer = {
  question: 'Q1' | 'Q2' | 'Q3' | 'Q4' | 'Q5';
  status: Status;
  generation: number | null;
  answer: string;
  cycle_start: number | null;
  cycle_length: number | null;
  steps_computed: number;
  max_steps: number;
  limit_reached: boolean;
  details: {grid?: Grid; counts?: Record<string, number>; via_cycle?: boolean; state?: string; count?: number; fixed_point?: boolean};
};

export const QUESTIONS: {id: QuestionId; text: string}[] = [
  {id: 'q1', text: 'What is the state after N iterations?'},
  {id: 'q2', text: 'When does the system reach a stable state? (no changes will occur in future generations)'},
  {id: 'q3', text: 'Does a particular configuration ever occur?'},
  {id: 'q4', text: 'How many cells of type X exist after N iterations?'},
  {id: 'q5', text: 'Does the simulation enter a cycle? (a repeating sequence of states)'},
];

export const STATUS_HELP: Record<Status, string> = {
  FOUND: 'Observed in the computed trajectory.',
  PROVEN_NO: 'Impossible: a closed cycle proves it never happens.',
  UNKNOWN: 'Search limit reached without a repeated state; not a proof of "never".',
};
