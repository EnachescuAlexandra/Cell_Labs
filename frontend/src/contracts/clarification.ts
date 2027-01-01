import type { Diagnostic } from './parse';
export interface ClarificationQuestion { id: string; message: string; options: string[] }
export interface ClarificationRequest { context_id: string; answers: Record<string, string> }
export interface ClarificationResult { context_id: string; valid: boolean; questions: ClarificationQuestion[]; diagnostics: Diagnostic[] }
