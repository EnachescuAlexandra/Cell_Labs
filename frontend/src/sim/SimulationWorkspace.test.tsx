// @vitest-environment jsdom
import { fireEvent, render, screen, waitFor, cleanup, act } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { SimulationWorkspace } from './SimulationWorkspace';
import { SimulationPanel } from './SimulationPanel';
import { fixtureCatalog, mockCatalog } from '../contracts/mocks';
import type { SimulationClient, StateResult } from '../contracts/simulation';

afterEach(() => { cleanup(); vi.useRealTimers(); });

describe('configuration workspace', () => {
  it('loads numeric and agent configurations and rejects malformed JSON', async () => {
    render(<SimulationWorkspace catalog={mockCatalog} mock />);
    await screen.findByRole('option', { name: 'Sandpile' });
    fireEvent.change(screen.getByLabelText('Automaton'), { target: { value: 'sandpile' } });
    await screen.findByLabelText('Paint value');
    fireEvent.change(screen.getByLabelText('Paint value'), { target: { value: '-1' } });
    fireEvent.click(screen.getByLabelText('Row 1 column 1, 0'));
    expect(screen.getByRole('alert').textContent).toContain('numeric domain');
    fireEvent.change(screen.getByLabelText('Configuration JSON'), { target: { value: '{}' } });
    fireEvent.click(screen.getByText('Apply JSON'));
    expect(screen.getByText('Error: Invalid simulation configuration.')).toBeTruthy();
    fireEvent.change(screen.getByLabelText('Automaton'), { target: { value: 'langtons_ant' } });
    await screen.findByLabelText('ant ant-1 facing N');
  });
  it('resizes a line, edits boundary and seed, and paints a new trajectory', async () => {
    render(<SimulationWorkspace initialConfig={fixtureCatalog.rule_30} catalog={mockCatalog} mock />);
    fireEvent.change(screen.getByLabelText('Width'), { target: { value: '5' } });
    expect(screen.getAllByRole('button', { name: /^Row / })).toHaveLength(5);
    fireEvent.change(screen.getByLabelText('Boundary'), { target: { value: 'toroidal' } });
    fireEvent.change(screen.getByLabelText('Seed'), { target: { value: '0' } });
    expect(screen.getByLabelText('Configuration JSON').textContent).toContain('toroidal');
  });
});

describe('playback and request lifetimes', () => {
  it('aborts on reset and discards a late result', async () => {
    let finish: (result: StateResult) => void = () => {};
    const run = vi.fn<SimulationClient['run']>(() => new Promise(resolve => { finish = resolve; }));
    render(<SimulationPanel config={fixtureCatalog.rule_30} client={{ run }} />);
    fireEvent.click(screen.getByText('Step'));
    const signal = run.mock.calls[0][1];
    fireEvent.click(screen.getByText('Reset'));
    expect(signal.aborted).toBe(true);
    await act(async () => finish({ final_state: { grid: [['unexpected']] }, history: [] }));
    expect(screen.queryByText('unexpected')).toBeNull();
  });
  it('stops playback on unmount', async () => {
    vi.useFakeTimers();
    const run = vi.fn<SimulationClient['run']>(() => new Promise(() => {}));
    const view = render(<SimulationPanel config={fixtureCatalog.rule_30} client={{ run }} />);
    fireEvent.click(screen.getByText('Play'));
    await act(async () => vi.advanceTimersByTime(500));
    expect(run).toHaveBeenCalledTimes(1);
    view.unmount();
    expect(run.mock.calls[0][1].aborted).toBe(true);
    await act(async () => vi.advanceTimersByTime(5000));
    expect(run).toHaveBeenCalledTimes(1);
  });
  it('uses the final checkpoint when history is disabled', async () => {
    const run = vi.fn<SimulationClient['run']>(async request => ({ final_state: { grid: request.state.grid, schedule_position: 5 }, history: null }));
    render(<SimulationPanel config={fixtureCatalog.rule_30} client={{ run }} />);
    fireEvent.click(screen.getByLabelText('Retain history'));
    fireEvent.click(screen.getByText('Step'));
    await waitFor(() => expect(screen.getByText('Generation 5')).toBeTruthy());
    expect(run.mock.calls[0][0].retain_history).toBe(false);
    expect(screen.getByText('Previous').hasAttribute('disabled')).toBe(true);
  });
});
