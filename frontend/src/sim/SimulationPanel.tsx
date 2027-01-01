import { useEffect, useRef, useState } from 'react';
import type { ExecutionState } from '../contracts/ir';
import { liveClient, type SimulationClient, type SimulationConfig } from '../contracts/simulation';
import './sim.css';

interface Props {
  config: SimulationConfig;
  client?: SimulationClient;
  mock?: boolean;
  onStateChange?: (state: ExecutionState) => void;
}

export function SimulationPanel({ config, client = liveClient, mock = false, onStateChange }: Props) {
  const [frames, setFrames] = useState<ExecutionState[]>([{ grid: structuredClone(config.initial_state) }]);
  const [position, setPosition] = useState(0);
  const [paint, setPaint] = useState(config.automaton.states[0]);
  const [generations, setGenerations] = useState(1);
  const [speed, setSpeed] = useState(500);
  const [playing, setPlaying] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const request = useRef<AbortController | null>(null);
  const frame = frames[position];

  function reset() {
    request.current?.abort();
    request.current = null;
    setFrames([{ grid: structuredClone(config.initial_state) }]);
    setPosition(0);
    setPlaying(false);
    setBusy(false);
    setError('');
  }

  useEffect(() => {
    reset();
    setPaint(config.automaton.states[0]);
    return () => { request.current?.abort(); };
  }, [config]);

  useEffect(() => { onStateChange?.(frame); }, [frame, onStateChange]);

  async function run(count: number) {
    if (busy) return;
    const controller = new AbortController();
    request.current = controller;
    setBusy(true);
    setError('');
    try {
      const result = await client.run({ automaton: config.automaton, state: frame,
        generations: count, retain_history: true }, controller.signal);
      if (request.current !== controller || controller.signal.aborted) return;
      if (!result.history || result.history.length !== count + 1) {
        throw new Error('The server did not return the requested history.');
      }
      setFrames([...frames.slice(0, position + 1), ...result.history.slice(1)]);
      setPosition(position + count);
    } catch (failure) {
      if (!controller.signal.aborted) {
        setError(failure instanceof Error ? failure.message : 'Simulation failed.');
        setPlaying(false);
      }
    } finally {
      if (request.current === controller) {
        request.current = null;
        setBusy(false);
      }
    }
  }

  useEffect(() => {
    if (!playing || busy) return;
    const timer = window.setTimeout(() => { void run(1); }, speed);
    return () => window.clearTimeout(timer);
  }, [playing, busy, speed, frame]);

  function edit(row: number, col: number) {
    const grid = structuredClone(frame.grid);
    grid[row][col] = paint;
    setFrames([{ grid }]);
    setPosition(0);
    setPlaying(false);
  }

  return <section className="wp-b-simulation" aria-label="Simulation workspace">
    <h2>{config.automaton.name}</h2>
    {mock && <p role="status">Mock simulation client</p>}
    <label>Paint state <select value={paint} onChange={event => setPaint(event.target.value)}>
      {config.automaton.states.map(state => <option key={state}>{state}</option>)}
    </select></label>
    <div role="group" aria-label="Grid" className="wp-b-grid">
      {frame.grid.map((row, r) => <div key={r}>{row.map((state, c) =>
        <button key={c} disabled={busy || playing} aria-label={`Row ${r + 1} column ${c + 1}, ${state}`}
          onClick={() => edit(r, c)}>{state}</button>)}</div>)}
    </div>
    <label>Generations <input type="number" min="1" max="10000" value={generations}
      onChange={event => setGenerations(Number(event.target.value))} /></label>
    <button disabled={busy || playing} onClick={() => void run(1)}>Step</button>
    <button disabled={busy || playing || !Number.isInteger(generations) || generations < 1 || generations > 10000}
      onClick={() => void run(generations)}>Run N</button>
    <button disabled={busy && !playing} onClick={() => setPlaying(!playing)}>{playing ? 'Pause' : 'Play'}</button>
    <label>Interval in milliseconds <input type="number" min="50" max="10000" value={speed}
      onChange={event => setSpeed(Math.max(50, Math.min(10000, Number(event.target.value) || 500)))} /></label>
    <button onClick={reset}>Reset</button>
    <button disabled={busy || playing || position === 0} onClick={() => setPosition(position - 1)}>Previous</button>
    <button disabled={busy || playing || position === frames.length - 1} onClick={() => setPosition(position + 1)}>Next</button>
    <label>History <input type="range" min="0" max={frames.length - 1} value={position}
      disabled={busy || playing} onChange={event => setPosition(Number(event.target.value))} /></label>
    <output aria-live="polite">Generation {position}{busy ? ' · Running' : ''}</output>
    {error && <p role="alert">{error}</p>}
  </section>;
}
