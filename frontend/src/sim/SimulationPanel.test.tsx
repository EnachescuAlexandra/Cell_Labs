// @vitest-environment jsdom
import { fireEvent, render, screen, waitFor, cleanup } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import type { SimulationClient, SimulationConfig } from '../contracts/simulation';
import { SimulationPanel } from './SimulationPanel';

afterEach(cleanup);
const config: SimulationConfig = {
  automaton: { ir_version: 1, name: 'Test fixture', width: 1, height: 1,
    states: ['0', '1'], topology: 'line1d', rules: [] },
  initial_state: [['0']],
};

describe('SimulationPanel', () => {
  it('paints and resets the initial grid', () => {
    render(<SimulationPanel config={config} mock />);
    fireEvent.change(screen.getByLabelText('Paint state'), { target: { value: '1' } });
    fireEvent.click(screen.getByLabelText('Row 1 column 1, 0'));
    expect(screen.getByLabelText('Row 1 column 1, 1')).toBeTruthy();
    fireEvent.click(screen.getByText('Reset'));
    expect(screen.getByLabelText('Row 1 column 1, 0')).toBeTruthy();
  });

  it('preserves server state and branches history', async () => {
    const run = vi.fn<SimulationClient['run']>(async request => ({
      final_state: { grid: [['1']], schedule_position: 1 },
      history: [request.state, { grid: [['1']], schedule_position: 1 }],
    }));
    render(<SimulationPanel config={config} client={{ run }} mock />);
    fireEvent.click(screen.getByText('Step'));
    await waitFor(() => expect(screen.getByText('Generation 1')).toBeTruthy());
    fireEvent.click(screen.getByText('Previous'));
    fireEvent.click(screen.getByText('Step'));
    await waitFor(() => expect(run).toHaveBeenCalledTimes(2));
    expect(run.mock.calls[1][0].state.grid).toEqual([['0']]);
  });

  it('shows API failure and clears it on reset', async () => {
    const run = vi.fn<SimulationClient['run']>().mockRejectedValueOnce(new Error('Offline'));
    render(<SimulationPanel config={config} client={{ run }} />);
    fireEvent.click(screen.getByText('Step'));
    await waitFor(() => expect(screen.getByRole('alert').textContent).toBe('Offline'));
    fireEvent.click(screen.getByText('Reset'));
    expect(screen.queryByRole('alert')).toBeNull();
  });
});
