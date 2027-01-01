import definitionSchema from '../../../docs/wp-b/schemas/IRDefinition.json';
import stateSchema from '../../../docs/wp-b/schemas/ExecutionState.json';
import type { IRDefinition, ExecutionState } from './ir';
import type { SimulationConfig, StateResult } from './simulation';

interface Schema {
  $ref?: string;
  $defs?: Record<string, Schema>;
  type?: string;
  properties?: Record<string, Schema>;
  required?: string[];
  additionalProperties?: boolean | Schema;
  items?: Schema;
  anyOf?: Schema[];
  oneOf?: Schema[];
  discriminator?: { propertyName: string };
  enum?: unknown[];
  const?: unknown;
  minimum?: number;
  maximum?: number;
  exclusiveMinimum?: number;
  minItems?: number;
  maxItems?: number;
  minLength?: number;
  maxLength?: number;
}

export function record(value: unknown): value is Record<string, unknown> {
  return value !== null && typeof value === 'object' && !Array.isArray(value);
}

/** Evaluate the subset of JSON Schema emitted by the checked-in Pydantic contracts. */
function conforms(value: unknown, schema: Schema, defs: Record<string, Schema>, depth = 0): boolean {
  if (depth > 100) return false;
  const check = (v: unknown, s: Schema) => conforms(v, s, defs, depth + 1);
  if (schema.$ref) {
    const target = defs[schema.$ref.replace('#/$defs/', '')];
    return target !== undefined && check(value, target);
  }
  if (schema.anyOf && !schema.anyOf.some(s => check(value, s))) return false;
  if (schema.discriminator && (!record(value) || typeof value[schema.discriminator.propertyName] !== 'string')) return false;
  if (schema.oneOf && schema.oneOf.filter(s => check(value, s)).length !== 1) return false;
  if ('const' in schema && value !== schema.const) return false;
  if (schema.enum && !schema.enum.includes(value)) return false;
  if (schema.type === 'null') return value === null;
  if (schema.type === 'boolean') return typeof value === 'boolean';
  if (schema.type === 'string') {
    return typeof value === 'string' && value.length >= (schema.minLength ?? 0)
      && value.length <= (schema.maxLength ?? Infinity);
  }
  if (schema.type === 'integer' || schema.type === 'number') {
    return typeof value === 'number' && Number.isFinite(value)
      && (schema.type !== 'integer' || Number.isInteger(value))
      && value >= (schema.minimum ?? -Infinity) && value <= (schema.maximum ?? Infinity)
      && value > (schema.exclusiveMinimum ?? -Infinity);
  }
  if (schema.type === 'array') {
    const items = schema.items;
    return Array.isArray(value) && value.length >= (schema.minItems ?? 0)
      && value.length <= (schema.maxItems ?? Infinity)
      && (!items || value.every(item => check(item, items)));
  }
  if (schema.type === 'object') {
    if (!record(value) || schema.required?.some(key => !(key in value))) return false;
    return Object.entries(value).every(([key, item]) => {
      const property = schema.properties?.[key];
      if (property) return check(item, property);
      if (schema.additionalProperties === false) return false;
      return typeof schema.additionalProperties !== 'object' || check(item, schema.additionalProperties);
    });
  }
  return true;
}

export function isDefinition(value: unknown): value is IRDefinition {
  return conforms(value, definitionSchema, definitionSchema.$defs);
}

export function isState(value: unknown): value is ExecutionState {
  return conforms(value, stateSchema, stateSchema.$defs);
}

export function parseConfig(value: unknown): SimulationConfig {
  if (!record(value) || !record(value.automaton)) throw new Error('Invalid simulation configuration.');
  const rawRules = value.automaton.rules;
  const rules = Array.isArray(rawRules) ? rawRules.map(rule => {
    if (record(rule) && ((Array.isArray(rule.when) && rule.when.length === 0)
      || (record(rule.when) && Object.keys(rule.when).length === 0))) return { ...rule, when: null };
    return rule;
  }) : rawRules;
  const definition = { ...value.automaton, ...(rules === undefined ? {} : { rules }) };
  if (!isDefinition(definition) || !Array.isArray(value.initial_state)
      || !isState({ grid: value.initial_state })) throw new Error('Invalid simulation configuration.');
  const state = { grid: value.initial_state };
  if (!isState(state)) throw new Error('Invalid initial grid.');
  if (state.grid.length !== definition.height || state.grid.some(row => row.length !== definition.width)
    || (definition.topology === 'line1d' && definition.height !== 1)) throw new Error('Grid dimensions do not match the definition.');
  if (definition.numeric_domain) {
    const domain = definition.numeric_domain;
    if (state.grid.some(row => row.some(cell => typeof cell !== 'number'
      || (domain.type === 'integer' && !Number.isInteger(cell))
      || (domain.minimum != null && cell < domain.minimum)
      || (domain.maximum != null && cell > domain.maximum)))) throw new Error('Initial values must satisfy the numeric domain.');
  } else if (definition.states.length < 2 || new Set(definition.states).size !== definition.states.length
    || state.grid.some(row => row.some(cell => typeof cell !== 'string' || !definition.states.includes(cell)))) {
    throw new Error('Initial grid contains undeclared states.');
  }
  return { automaton: definition, initial_state: state.grid };
}

export function parseResult(value: unknown): StateResult {
  if (!record(value) || !isState(value.final_state)
      || (value.history !== null && (!Array.isArray(value.history) || !value.history.every(isState)))) {
    throw new Error('Invalid simulation response.');
  }
  return { final_state: value.final_state, history: value.history };
}
