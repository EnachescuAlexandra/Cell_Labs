import { useEffect, useRef, useState } from 'react';
import { liveCatalog, type CatalogClient, type CatalogEntry, type SimulationClient, type SimulationConfig } from '../contracts/simulation';
import { parseConfig } from '../contracts/validate';
import { SimulationPanel } from './SimulationPanel';

interface Props {
  catalog?: CatalogClient;
  client?: SimulationClient;
  initialConfig?: SimulationConfig;
  mock?: boolean;
}

export function SimulationWorkspace({ catalog = liveCatalog, client, initialConfig, mock = false }: Props) {
  const [entries, setEntries] = useState<CatalogEntry[]>([]);
  const [config, setConfig] = useState(initialConfig);
  const [text, setText] = useState(initialConfig ? JSON.stringify(initialConfig, null, 2) : '');
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const active = useRef<AbortController | null>(null);
  useEffect(() => {
    const controller = new AbortController();
    catalog.list(controller.signal).then(setEntries).catch(failure => {
      if (!controller.signal.aborted) setError(String(failure));
    });
    return () => { controller.abort(); active.current?.abort(); };
  }, [catalog]);

  function apply(next: SimulationConfig) {
    setConfig(next);
    setText(JSON.stringify(next, null, 2));
    setError('');
  }

  async function load(id: string) {
    active.current?.abort();
    const controller = new AbortController();
    active.current = controller;
    setBusy(true);
    try {
      const next = await catalog.load(id, controller.signal);
      if (!controller.signal.aborted) apply(next);
    } catch (failure) {
      if (!controller.signal.aborted) setError(String(failure));
    } finally {
      if (active.current === controller) setBusy(false);
    }
  }

  function update(key: 'width' | 'height' | 'neighborhood' | 'boundary' | 'update_policy' | 'seed', value: string) {
    if (!config) return;
    const next = structuredClone(config);
    const definition = next.automaton;
    if (key === 'width' || key === 'height') {
      const size = Number(value);
      if (!Number.isInteger(size) || size < 1 || size > 100) { setError('Dimensions must be integers from 1 to 100.'); return; }
      definition[key] = size;
      if (definition.topology === 'line1d') definition.height = 1;
      next.initial_state = Array.from({ length: definition.height }, (_, r) =>
        Array.from({ length: definition.width }, (_, c) => config.initial_state[r]?.[c] ?? (definition.numeric_domain ? 0 : definition.states[0])));
      if (definition.agents?.some(a => a.row >= definition.height || a.col >= definition.width)) {
        setError('Resize would put an agent outside the grid. Edit agent positions first.'); return;
      }
    } else if (key === 'seed') {
      const seed = Number(value);
      if (!Number.isSafeInteger(seed)) { setError('Seed must be a safe integer.'); return; }
      definition.rng = { seed };
    } else if (key === 'boundary' && (value === 'fixed' || value === 'toroidal')) definition.boundary = value;
    else if (key === 'neighborhood' && (value === 'moore' || value === 'von_neumann')) { definition.neighborhood = value; definition.offsets = []; }
    else if (key === 'update_policy' && (value === 'synchronous' || value === 'async_scan' || value === 'async_random' || value === 'stable_iterate')) {
      definition.update_policy = value;
      if (value === 'async_random' && !definition.rng) definition.rng = { seed: 0 };
    }
    apply(next);
  }

  return <main className="wp-b-workspace">
    <label>Automaton <select disabled={busy} defaultValue="" onChange={event => void load(event.target.value)}>
      <option value="" disabled>Select an automaton</option>
      {entries.map(entry => <option key={entry.id} value={entry.id}>{entry.name}</option>)}
    </select></label>
    {busy && <p role="status">Loading configuration</p>}
    {config && <fieldset disabled={busy}>
      <legend>Simulation configuration</legend>
      <label>Width <input type="number" min="1" max="100" value={config.automaton.width} onChange={event => update('width', event.target.value)} /></label>
      <label>Height <input type="number" min="1" max="100" disabled={config.automaton.topology === 'line1d'} value={config.automaton.height} onChange={event => update('height', event.target.value)} /></label>
      <label>Boundary <select value={config.automaton.boundary ?? 'fixed'} onChange={event => update('boundary', event.target.value)}><option>fixed</option><option>toroidal</option></select></label>
      <label>Neighborhood <select value={config.automaton.neighborhood ?? 'moore'} onChange={event => update('neighborhood', event.target.value)}><option>moore</option><option>von_neumann</option>{config.automaton.neighborhood === 'custom' && <option>custom</option>}</select></label>
      <label>Update policy <select value={config.automaton.update_policy ?? 'synchronous'} onChange={event => update('update_policy', event.target.value)}>
        <option>synchronous</option>
        {config.automaton.numeric_domain ? (config.automaton.rules.every(rule => rule.do.every(action => action.kind === 'numeric' && action.op === 'redistribute')) && <option>stable_iterate</option>) : <><option>async_scan</option><option>async_random</option></>}
      </select></label>
      <label>Seed <input type="number" value={config.automaton.rng?.seed ?? 0} onChange={event => update('seed', event.target.value)} /></label>
    </fieldset>}
    <label>Configuration JSON <textarea rows={12} value={text} disabled={busy} onChange={event => setText(event.target.value)} /></label>
    <button disabled={busy || !text} onClick={() => {
      try { apply(parseConfig(JSON.parse(text))); } catch (failure) { setError(String(failure)); }
    }}>Apply JSON</button>
    {error && <p role="alert">{error}</p>}
    {config ? <SimulationPanel config={config} client={client} mock={mock} /> : <p>Select an automaton or apply a configuration.</p>}
  </main>;
}
