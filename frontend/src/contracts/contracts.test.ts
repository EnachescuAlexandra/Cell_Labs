import { describe, expect, it } from 'vitest';
import { fixtureCatalog, legacyFixture, mockCatalog, mockContext, mockSimulation, sharedMocks, simulationMocks } from './mocks';
import { isDefinition, isState, parseConfig, parseResult } from './validate';

describe('shared CP0 contract harness', () => {
  it('validates common Python fixtures against generated schemas', () => {
    for (const config of Object.values(fixtureCatalog)) {
      expect(isDefinition(config.automaton)).toBe(true);
      expect(isState({ grid: config.initial_state, agents: config.automaton.agents ?? [] })).toBe(true);
      expect(parseConfig(config)).toEqual(config);
    }
    expect(legacyFixture.automaton.name).toBeTruthy();
  });
  it('rejects invalid unions, booleans, enums and unknown fields', () => {
    expect(isState({ grid: [[true]] })).toBe(false);
    expect(isState({ grid: [[Infinity]] })).toBe(false);
    expect(isDefinition({ ...fixtureCatalog.rule_30.automaton, boundary: 'unknown' })).toBe(false);
    expect(isDefinition({ ...fixtureCatalog.rule_30.automaton, hidden: true })).toBe(false);
    expect(isDefinition({ ...fixtureCatalog.rule_30.automaton, rules: [{ do: [{ to: '1' }] }] })).toBe(false);
    expect(() => parseResult({ final_state: { grid: [] }, history: 'wrong' })).toThrow();
  });
  it('runs static mocks and rejects unsupported mock scenarios', async () => {
    const config = await mockCatalog.load('rule_30', new AbortController().signal);
    const result = await mockSimulation.run({ automaton: config.automaton, state: mockContext.initial_state, generations: 1, retain_history: true }, new AbortController().signal);
    expect(result.final_state.grid[0].slice(9, 12)).toEqual(['1', '1', '1']);
    expect(parseResult(result)).toEqual(result);
    await expect(mockSimulation.run({ automaton: config.automaton, state: mockContext.initial_state, generations: 2, retain_history: true }, new AbortController().signal)).rejects.toThrow();
  });
  it('provides typed A/C/D happy and error transports', async () => {
    expect((await sharedMocks.parse()).status).toBe('parsed');
    expect((await sharedMocks.clarify()).questions).toHaveLength(1);
    expect((await sharedMocks.analyze()).status).toBe('UNKNOWN');
    expect((await sharedMocks.context()).id).toBe('mock-context');
    expect((await sharedMocks.save()).id).toBe('mock-record');
    expect((await sharedMocks.load()).version).toBe(1);
    expect((await simulationMocks.capabilities()).agents).toBe(true);
    expect((await simulationMocks.init()).grid).toEqual(mockContext.initial_state.grid);
    expect((await simulationMocks.validate()).automaton.name).toBe('Rule 30');
    await expect(sharedMocks.fail()).rejects.toThrow('Mock validation failed.');
  });
});
