export type Comparison = '==' | '!=' | '<' | '<=' | '>' | '>=';
export type Expression =
  | { kind: 'count'; state: string; op: Comparison; value: number }
  | { kind: 'self'; op: '==' | '!='; value: string }
  | { kind: 'pattern'; cells: { row: number; col: number; value: string }[] }
  | { kind: 'quantifier'; mode: 'at_least' | 'exactly' | 'at_most' | 'none' | 'all'; state: string; value?: number }
  | { kind: 'and' | 'or' | 'not'; args: Expression[] };

export interface IRRule {
  from?: string | null;
  when?: Expression | null;
  do: { kind: 'set_state'; to: string }[];
  probability?: number;
  priority?: number;
}

export interface IRDefinition {
  ir_version: 1;
  name: string;
  width: number;
  height: number;
  states: string[];
  topology?: 'grid2d' | 'line1d';
  boundary?: 'fixed' | 'toroidal';
  neighborhood?: 'moore' | 'von_neumann';
  radius?: number;
  update_policy?: 'synchronous' | 'async_scan' | 'async_random';
  pattern_padding?: string | null;
  default?: 'keep';
  rng?: { seed: number } | null;
  rules: IRRule[];
}

export interface ExecutionState {
  grid: string[][];
  rng_state?: [number, number[], number | null] | null;
  schedule_position?: number;
}
