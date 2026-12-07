import {useEffect, useRef, useState} from 'react';
import {api, type Config, type Grid} from '../api';
import {Grid as GridView} from '../Grid';
import {QUESTIONS, STATUS_HELP, type Answer, type QuestionId} from './types';
import './questions.css';

type Props = {config: Config | null; currentGrid?: Grid; currentGeneration?: number};

// Q1-Q5 tab. Always starts from G0 of the loaded configuration.
export function Questions({config, currentGrid, currentGeneration}: Props) {
  const [generations, setGenerations] = useState(10);
  const [maxSteps, setMaxSteps] = useState(1000);
  const [state, setState] = useState('');
  const [target, setTarget] = useState<Grid | null>(null);
  const [answers, setAnswers] = useState<Partial<Record<QuestionId, Answer>>>({});
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const revision = useRef(0);
  const states = config?.automaton.states ?? [];

  useEffect(() => {
    revision.current++;
    setAnswers({});
    setError('');
    setBusy(false);
    setTarget(config ? config.initial_state.map(row => [...row]) : null);
    setState(config?.automaton.states[1] ?? config?.automaton.states[0] ?? '');
  }, [config]);

  function invalidate() { revision.current++; setAnswers({}); setBusy(false); }

  function body(id: QuestionId) {
    const base = {automaton: config!.automaton, initial_state: config!.initial_state, max_steps: maxSteps};
    if (id === 'q1') return {...base, generations};
    if (id === 'q3') return {...base, target};
    if (id === 'q4') return {...base, generations, state};
    return base;
  }

  async function ask(ids: QuestionId[]) {
    if (!config || busy) return;
    const version = revision.current;
    setBusy(true); setError('');
    try {
      const results = await Promise.all(ids.map(id => api<Answer>('/questions/' + id, body(id))));
      if (version === revision.current) setAnswers(previous => ({...previous, ...Object.fromEntries(ids.map((id, i) => [id, results[i]]))}));
    } catch (e) {
      if (version === revision.current) setError(e instanceof Error ? e.message : 'Analysis failed.');
    } finally {
      if (version === revision.current) setBusy(false);
    }
  }

  function paint(row: number, column: number) {
    if (!target) return;
    const next = target.map(r => [...r]);
    next[row][column] = states[(states.indexOf(next[row][column]) + 1) % states.length];
    setTarget(next);
    invalidate();
  }

  const validNumbers = Number.isInteger(generations) && generations >= 0 && Number.isInteger(maxSteps) && maxSteps >= 0 && maxSteps <= 5000;
  if (!config) return <section className="panel questions"><p role="status">Load an automaton in Simulation first.</p></section>;

  return <section className="questions">
    <div className="notice">Questions are answered by the Python engine from the initial grid G0 of <strong>{config.automaton.name}</strong>. The search stops at the first repeated state or after the step limit.</div>
    {error && <p role="alert" className="notice error">{error}</p>}
    <div className="questions-workspace">
      <aside className="panel">
        <p className="eyebrow">01 / PARAMETERS</p><h2>Search settings</h2>
        <label>N (iterations for Q1, Q4)<input type="number" min="0" step="1" value={generations} disabled={busy} onChange={e => { setGenerations(Number(e.target.value)); invalidate(); }}/></label>
        <label>Step limit (max_steps, ≤ 5000)<input type="number" min="0" max="5000" step="1" value={maxSteps} disabled={busy} onChange={e => { setMaxSteps(Number(e.target.value)); invalidate(); }}/></label>
        <label>Cell type X (Q4)<select aria-label="Cell type X" value={state} disabled={busy} onChange={e => { setState(e.target.value); invalidate(); }}>{states.map(s => <option key={s}>{s}</option>)}</select></label>
        <div className="divider"/>
        <h3>Target configuration (Q3)</h3>
        <p className="hint">Click a cell to cycle its state.</p>
        {target && <div className="target-grid"><GridView cells={target} states={states} label="Target configuration" onPaint={paint}/></div>}
        <div className="target-actions">
          <button disabled={busy} onClick={() => { setTarget(config.initial_state.map(r => [...r])); invalidate(); }}>Use G0</button>
          <button disabled={busy || !currentGrid} onClick={() => { setTarget(currentGrid!.map(r => [...r])); invalidate(); }}>Use displayed G{currentGeneration ?? ''}</button>
          <button disabled={busy} onClick={() => { setTarget(config.initial_state.map(r => r.map(() => states[0]))); invalidate(); }}>Clear</button>
        </div>
      </aside>
      <div className="panel">
        <div className="sim-heading"><div><p className="eyebrow">02 / QUESTIONS</p><h2>Q1 – Q5</h2></div>
          <button className="primary" disabled={busy || !validNumbers} onClick={() => void ask(QUESTIONS.map(q => q.id))}>{busy ? 'Analyzing…' : 'Ask all'}</button></div>
        <ol className="question-list">{QUESTIONS.map(({id, text}) => {
          const answer = answers[id];
          return <li key={id} className="question">
            <div className="question-head"><span><strong>{id.toUpperCase()}</strong> {text}</span>
              <button disabled={busy || !validNumbers} onClick={() => void ask([id])}>Ask {id.toUpperCase()}</button></div>
            {answer && <div className="answer" data-testid={`answer-${id}`}>
              <span className={'status status-' + answer.status} title={STATUS_HELP[answer.status]}>{answer.status}</span>
              <p>{answer.answer}</p>
              <dl>
                {answer.generation !== null && <><dt>Generation</dt><dd>{answer.generation}</dd></>}
                {answer.cycle_start !== null && <><dt>Cycle</dt><dd>start {answer.cycle_start}, length {answer.cycle_length}</dd></>}
                {answer.details.count !== undefined && <><dt>{answer.details.state}</dt><dd>{answer.details.count}</dd></>}
                <dt>Steps computed</dt><dd>{answer.steps_computed} / {answer.max_steps}{answer.limit_reached ? ' (limit reached)' : ''}</dd>
              </dl>
              {answer.details.grid && <div className="answer-grid"><GridView cells={answer.details.grid} states={states} label={`State after ${answer.generation} iterations`}/></div>}
            </div>}
          </li>;
        })}</ol>
        <p className="hint">FOUND: {STATUS_HELP.FOUND} PROVEN_NO: {STATUS_HELP.PROVEN_NO} UNKNOWN: {STATUS_HELP.UNKNOWN}</p>
      </div>
    </div>
  </section>;
}
