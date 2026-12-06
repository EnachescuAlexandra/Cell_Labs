// @vitest-environment jsdom
import {afterEach, beforeEach, describe, expect, it, vi} from 'vitest';
import {cleanup, fireEvent, render, screen, within} from '@testing-library/react';
import {Questions} from './Questions';
import type {Config} from '../api';
import type {Answer} from './types';

const config: Config = {
  automaton: {name: 'Game of Life', width: 2, height: 1, states: ['DEAD', 'ALIVE'], neighborhood: 'moore', default: 'keep', rules: []},
  initial_state: [['DEAD', 'ALIVE']],
  experiment: {generations: 1, retain_history: false, save_result: false},
};

function answer(question: Answer['question'], extra: Partial<Answer> = {}): Answer {
  return {question, status: 'FOUND', generation: 0, answer: `${question} answer text.`, cycle_start: 0, cycle_length: 1,
    steps_computed: 1, max_steps: 1000, limit_reached: false, details: {}, ...extra};
}

const responses: Record<string, Answer> = {
  '/api/questions/q1': answer('Q1', {generation: 10, details: {grid: [['ALIVE', 'DEAD']], via_cycle: true}}),
  '/api/questions/q2': answer('Q2', {status: 'PROVEN_NO', generation: null, cycle_length: 2}),
  '/api/questions/q3': answer('Q3', {status: 'UNKNOWN', generation: null, cycle_start: null, cycle_length: null, limit_reached: true, steps_computed: 1000}),
  '/api/questions/q4': answer('Q4', {generation: 10, details: {state: 'ALIVE', count: 1}}),
  '/api/questions/q5': answer('Q5', {details: {fixed_point: true}}),
};

beforeEach(() => {
  vi.stubGlobal('fetch', vi.fn(async (url: string) => ({ok: true, json: async () => responses[url]})));
});
afterEach(() => { cleanup(); vi.unstubAllGlobals(); });

const sent = (path: string) => {
  const call = vi.mocked(fetch).mock.calls.find(([url]) => url === path)!;
  return JSON.parse(String((call[1] as RequestInit).body));
};

describe('Questions Q1-Q5', () => {
  it('asks for a configuration before anything is loaded', () => {
    render(<Questions config={null}/>);
    expect(screen.getByRole('status').textContent).toContain('Load an automaton');
  });

  it('asks all five questions and shows the three statuses', async () => {
    render(<Questions config={config}/>);
    fireEvent.click(screen.getByText('Ask all'));
    expect((await screen.findByTestId('answer-q5')).textContent).toContain('FOUND');
    expect(screen.getByTestId('answer-q2').textContent).toContain('PROVEN_NO');
    expect(screen.getByTestId('answer-q3').textContent).toContain('(limit reached)');
    expect(screen.getByTestId('answer-q3').textContent).toContain('UNKNOWN');
    expect(screen.getByTestId('answer-q4').textContent).toContain('ALIVE1');
    expect(within(screen.getByTestId('answer-q1')).getByRole('img', {name: 'State after 10 iterations'})).toBeTruthy();
    expect(vi.mocked(fetch)).toHaveBeenCalledTimes(5);
    expect(sent('/api/questions/q1')).toMatchObject({generations: 10, max_steps: 1000, initial_state: config.initial_state});
    expect(sent('/api/questions/q4')).toMatchObject({generations: 10, state: 'ALIVE'});
  });

  it('sends the painted target for Q3 and the chosen parameters', async () => {
    render(<Questions config={config}/>);
    fireEvent.click(screen.getByRole('button', {name: 'Row 1, column 1: DEAD'}));
    fireEvent.change(screen.getByLabelText(/Step limit/), {target: {value: '25'}});
    fireEvent.click(screen.getByText('Ask Q3'));
    await screen.findByTestId('answer-q3');
    expect(sent('/api/questions/q3')).toMatchObject({target: [['ALIVE', 'ALIVE']], max_steps: 25});
  });

  it('copies the displayed generation as target and disables asking with an invalid limit', () => {
    render(<Questions config={config} currentGrid={[['ALIVE', 'DEAD']]} currentGeneration={3}/>);
    fireEvent.click(screen.getByText('Use displayed G3'));
    expect(screen.getByRole('button', {name: 'Row 1, column 1: ALIVE'})).toBeTruthy();
    fireEvent.change(screen.getByLabelText(/Step limit/), {target: {value: '6000'}});
    expect((screen.getByText('Ask all') as HTMLButtonElement).disabled).toBe(true);
  });

  it('shows backend validation errors', async () => {
    vi.mocked(fetch).mockResolvedValueOnce({ok: false, json: async () => ({error: {message: 'Configuration validation failed.', details: [{field: 'state', message: 'Unknown state.'}]}})} as Response);
    render(<Questions config={config}/>);
    fireEvent.click(screen.getByText('Ask Q4'));
    expect((await screen.findByRole('alert')).textContent).toContain('state: Unknown state.');
  });
});
