export type Comparison = '==' | '!=' | '<' | '<=' | '>' | '>=';
export type Expression =
  | { kind: 'count'; state: string; op: Comparison; value: number }
  | { kind: 'self'; op: Comparison; value: string | number }
  | { kind: 'pattern'; cells: { row: number; col: number; value: string }[] }
  | { kind: 'quantifier'; mode: 'at_least' | 'exactly' | 'at_most' | 'none' | 'all'; state: string; value?: number }
  | { kind: 'and' | 'or' | 'not'; args: Expression[] };

export interface IRRule {
  from?: string | null;
  when?: Expression | null;
  do: Action[];
  probability?: number;
  priority?: number;
  agent_kind?: string | null;
}

export type Json = null | boolean | number | string | Json[] | { [key: string]: Json };
export type Cell = string | number;
export type Direction = 'N' | 'E' | 'S' | 'W';
export interface Agent { id: string; kind: string; row: number; col: number; direction?: Direction; vars?: Record<string, Json> }
export interface NumericDomain { type: 'integer' | 'float'; minimum?: number | null; maximum?: number | null; clamp?: boolean }
export type Action =
  | { kind: 'set_state'; to: string }
  | { kind: 'numeric'; target?: 'self' | 'each_neighbor' | 'named_dir'; op: 'add' | 'sub' | 'set' | 'avg' | 'redistribute'; value: number; direction?: Direction | null }
  | { kind: 'move'; turn?: 'left' | 'right' | 'back' | 'none'; step?: number; mode?: 'forward' }
  | { kind: 'interact'; with: string; effect: 'eat' | 'convert' | 'spawn' | 'die'; params?: Record<string, Json> };

export interface IRDefinition {
  ir_version?: 1;
  name: string;
  width: number;
  height: number;
  states: string[];
  topology?: 'grid2d' | 'line1d';
  boundary?: 'fixed' | 'toroidal';
  neighborhood?: 'moore' | 'von_neumann' | 'custom';
  offsets?: { row: number; col: number }[];
  radius?: number;
  update_policy?: 'synchronous' | 'async_scan' | 'async_random' | 'stable_iterate';
  pattern_padding?: string | null;
  default?: 'keep';
  rng?: { seed: number } | null;
  numeric_domain?: NumericDomain | null;
  agents?: Agent[];
  move_conflict?: 'forbid' | 'priority' | 'random';
  max_iterations?: number;
  rules: IRRule[];
}

export interface ExecutionState {
  grid: Cell[][];
  agents?: Agent[];
  numeric_fields?: Record<string, number[][]>;
  rng_state?: Json[] | null;
  schedule_position?: number;
}
