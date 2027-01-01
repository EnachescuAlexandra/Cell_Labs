import type { IRDefinition } from './ir';
/** Provisional CP0 transport for A until A publishes its schema. */
export interface Diagnostic { code: string; message: string; severity: 'error' | 'warning'; field?: string }
export interface Provenance { source: string; start: number; end: number }
export interface ParseRequest { description: string }
export type ParseResult =
  | { status: 'parsed'; definition: IRDefinition; diagnostics: Diagnostic[]; provenance: Provenance[] }
  | { status: 'clarification_required'; diagnostics: Diagnostic[]; provenance: Provenance[] };
