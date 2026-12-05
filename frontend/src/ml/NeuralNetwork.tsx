import {useEffect,useRef,useState} from 'react';
import {api,type Config} from '../api';
import {Grid,color} from '../Grid';
import {ResultsDashboard} from './ResultsDashboard';
import type {Capabilities,Example,Identity,Prediction,Verification} from './types';
import './ml.css';

const empty=()=>Array.from({length:20},()=>Array<number>(20).fill(0));
export function NeuralNetwork({simulationConfig}:{simulationConfig:Config|null}){
 const [caps,setCaps]=useState<Capabilities|null>(null),[examples,setExamples]=useState<Example[]>([]),[identity,setIdentity]=useState<Identity>('life');
 const [grid,setGrid]=useState(empty),[paint,setPaint]=useState(1),[seed,setSeed]=useState(2026),[activity,setActivity]=useState(.05);
 const [prediction,setPrediction]=useState<Prediction|null>(null),[verification,setVerification]=useState<Verification|null>(null);
 const [busy,setBusy]=useState(''),[error,setError]=useState(''),[source,setSource]=useState('Empty initial configuration'),[results,setResults]=useState(false);
 const revision=useRef(0);
 useEffect(()=>{let active=true;api<Capabilities>('/ml/capabilities').then(d=>{if(active)setCaps(d);}).catch(e=>{if(active)setError(e.message);});api<{examples:Example[]}>('/ml/examples').then(d=>{if(active)setExamples(d.examples);}).catch(e=>{if(active)setError(e.message);});return()=>{active=false;revision.current++;};},[]);
 function change(next:number[][],name:Identity=identity,description='Edited initial configuration'){revision.current++;setGrid(next);setIdentity(name);setPaint(1);setPrediction(null);setVerification(null);setBusy('');setError('');setSource(description);}
 async function request<T>(operation:string,work:()=>Promise<T>,apply:(result:T)=>void){const version=revision.current;setBusy(operation);setError('');try{const value=await work();if(version===revision.current)apply(value);}catch(e){if(version===revision.current)setError(e instanceof Error?e.message:'Operation failed.');}finally{if(version===revision.current)setBusy('');}}
 const definition=caps?.definitions?.[identity],states=definition?.states??[],symbols=grid.map(row=>row.map(v=>states[v]??String(v)));
 const body={grid,automaton:identity,horizon:20,definition};
 function reuse(){
  if(!caps||!simulationConfig)return;
  // Compare full definitions server-side, including custom rules; no name-only trust.
  const found=(Object.keys(caps.definitions) as Identity[]).find(k=>caps.definitions[k].name===simulationConfig.automaton.name);
  const c=simulationConfig;
  if(!found||c.automaton.width!==20||c.automaton.height!==20){setError('Simulator input is unsupported: use Life or Brian’s Brain, 20×20, with the trained rules. Other systems remain available in Simulation.');return;}
  const mapped=c.initial_state.map(r=>r.map(s=>caps.definitions[found].states.indexOf(s)));
  void request('Checking simulator input',()=>api('/ml/compatibility',{grid:mapped,automaton:found,definition:c.automaton,horizon:20}),()=>change(mapped,found,'Simulator G0 (original initial grid)'));
 }
 return <section className="ml"><div className="section-nav"><button className={!results?'primary':''} onClick={()=>setResults(false)}>Prediction laboratory</button><button className={results?'primary':''} onClick={()=>setResults(true)}>Experimental results</button></div>
 {results?<ResultsDashboard/>:<><div className="notice">Predict fixed-point stabilization directly from G0 and automaton identity. N=20 is fixed. Exact verification is a separate, optional simulation through G21.</div>
 {error&&<p role="alert" className="notice error">{error}</p>}
 {!caps||!caps.definitions?<p role="status">{caps?.unavailable_reason??'Loading model capabilities…'}</p>:<>{!caps.model_available&&<p className="notice error" role="status">Model unavailable: {caps.unavailable_reason} The normal simulator and exact verification remain available.</p>}
 <div className="ml-workspace"><aside className="panel"><p className="eyebrow">01 / INITIAL CONDITIONS</p><h2>Initial configuration G0</h2>
 <label>ML automaton<select value={identity} onChange={e=>change(empty(),e.target.value as Identity)}><option value="life">Game of Life</option><option value="brain">Brian’s Brain</option></select></label>
 <p className="hint">Supported: 20×20, fixed boundaries, trained rules only. N=20. Other grids and automata remain available in Simulation.</p>
 <label>Paint state<select value={paint} onChange={e=>setPaint(Number(e.target.value))}>{states.map((s,i)=><option key={s} value={i}>{s}</option>)}</select></label>
 <p className="hint">Click a cell to paint the selected state. Editing invalidates both results.</p>
 {states.map((s,i)=><div className="state" key={s}><span className="swatch" style={{background:color(s,i)}}/>{i}: {s}<strong>{grid.flat().filter(x=>x===i).length}</strong></div>)}
 <label>Random seed<input type="number" min="0" max="4294967295" value={seed} onChange={e=>setSeed(Number(e.target.value))}/></label>
 <label>Initial activity<select value={activity} onChange={e=>setActivity(Number(e.target.value))}><option value={.05}>0.05</option><option value={.1}>0.10</option></select></label>
 <button disabled={!!busy||!definition||!Number.isInteger(seed)||seed<0||seed>4294967295} onClick={()=>void request('Generating G0',()=>api<{grid:number[][]}>('/ml/initial',{automaton:identity,seed,activity}),d=>change(d.grid,identity,`P1 random seed ${seed}, activity ${activity}`))}>Generate seeded initial grid</button>
 <p className="hint">P1 generator only; no simulation. Brain activity is split equally between FIRING and DYING.</p>
 <label>Curated demonstration<select aria-label="Curated demonstration" value="" onChange={e=>{const selected=examples.find(x=>x.id===e.target.value);if(selected)change(selected.grid,selected.automaton,selected.name);}}><option value="">Load an example…</option>{examples.map(e=><option key={e.id} value={e.id}>{e.name}</option>)}</select></label>
 <p className="hint">Curated for successes and errors; not an unbiased evaluation set. Predictions are computed on demand.</p>
 <button disabled={!simulationConfig||!!busy} onClick={reuse}>Reuse simulator initial grid</button>
 </aside><section className="panel"><div className="sim-heading"><h2>{definition?.name??identity}</h2><span className="badge">20×20 / G0 / N=20</span></div><p className="hint">{source}</p><div className="grid-stage"><Grid cells={symbols} states={states} label="Editable initial configuration" onPaint={(r,c)=>{const next=grid.map(row=>row.slice());next[r][c]=paint;change(next,identity);setPaint(paint);}}/></div>
 <div className="ml-actions"><button className="primary" disabled={!!busy||!caps.model_available||!definition} onClick={()=>void request('Predicting without simulation',()=>api<Prediction>('/ml/predict',body),setPrediction)}>Predict with Neural Network</button><button disabled={!!busy||!definition} onClick={()=>void request('Verifying with simulator through G21',()=>api<Verification>('/ml/verify',body),setVerification)}>Verify with Simulator</button></div>{busy&&<p role="status">{busy}…</p>}
 <div className="ml-outcomes"><article className="prediction"><h3>Neural network estimate</h3>{prediction?<><p><strong>{prediction.label?'Stabilization expected':'Stabilization not expected'} within 20 generations.</strong></p><p>Estimated probability: {(100*prediction.probability).toFixed(2)}% · threshold {prediction.threshold.toFixed(2)}</p><p className="hint">Generated without executing the simulator. Uncalibrated model estimate, not guaranteed confidence.</p></>:<p className="hint">No current prediction. Load or edit G0, then predict.</p>}<p className="hint">{caps.architecture} · {caps.model_version} · {caps.parameter_count.toLocaleString()} parameters</p></article>
 <article className="exact"><h3>Independent exact verification</h3>{verification?<><p>{verification.message}</p>{prediction&&<p><strong>{prediction.label===verification.label?'NN prediction matches exact result.':'NN prediction is incorrect for this configuration.'}</strong></p>}{verification.stable_grid&&<Grid cells={verification.stable_grid.map(r=>r.map(v=>states[v]))} states={states} label={`Stable configuration at generation ${verification.first_fixed_generation}`}/>}</>:<p className="hint">Not simulated. Use the separate verification button for this same G0.</p>}</article></div>
 </section></div></> }</> }</section>;
}
