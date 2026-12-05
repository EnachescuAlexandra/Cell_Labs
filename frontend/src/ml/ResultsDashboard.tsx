import {useEffect,useState} from 'react';
import {api} from '../api';
import type {Metrics,Results} from './types';

const columns=['accuracy','precision','recall','f1','macro_f1','balanced_accuracy'] as const;
const percent=(value:number|undefined)=>value===undefined?'—':`${(100*value).toFixed(2)}%`;
function MetricTable({rows}:{rows:[string,Metrics][]}){return <div className="table-scroll"><table><caption>Binary positive class: fixed point by N=20. Support is negative / positive.</caption><thead><tr><th>Model / group</th>{['Accuracy','Precision','Recall','Binary F1','Macro F1','Balanced accuracy'].map(c=><th key={c}>{c}</th>)}<th>Support − / +</th></tr></thead><tbody>{rows.map(([name,m])=><tr key={name}><th scope="row">{name}</th>{columns.map(c=><td key={c}>{percent(m[c])}</td>)}<td>{m.support.negative} / {m.support.positive}</td></tr>)}</tbody></table></div>;}

export function ResultsDashboard(){
 const [data,setData]=useState<Results|null>(null),[error,setError]=useState('');
 useEffect(()=>{let active=true;api<Results>('/ml/results').then(d=>{if(active)setData(d);}).catch(e=>{if(active)setError(e.message);});return()=>{active=false;};},[]);
 if(error)return <p role="alert">{error}</p>;
 if(!data)return <p role="status">Loading saved experimental results…</p>;
 const d=data.phase3,confirm=d.cohorts.confirmatory,selected=confirm.models.hybrid.individual.find(r=>r.seed===42)!.metrics;
 const interval=data.uncertainty.macro_f1_difference_percentile_95;
 const splitCount=(split:string)=>data.counts.filter(r=>r.cohort==='development'&&r.native_split===split).reduce((n,r)=>n+r.count,0);
 return <section className="panel ml-results"><p className="eyebrow">SAVED EXPERIMENTS / NO RETRAINING</p><h2>Experimental results</h2>
 <p>Phase 3: {d.data.count.toLocaleString()} independent trajectories; {splitCount('train').toLocaleString()} training, {splitCount('validation')} validation, {splitCount('test')} development test, and {confirm.count} independent confirmatory examples. Life and Brian’s Brain, 20×20, fixed N=20; equality G(t)=G(t+1) for any t=0…20, verified through G21.</p>
 <h3>Architecture comparison — validation selection vs confirmatory evaluation</h3>
 <p className="hint">Thresholds and architecture were frozen using validation. Confirmatory outcomes did not change the selection. Means ± sample standard deviation across seeds 42, 123, 2026.</p>
 <div className="table-scroll"><table><thead><tr><th>Architecture</th><th>Parameters</th><th>Validation macro F1 (mean)</th><th>Confirmatory accuracy (mean ± SD)</th><th>Confirmatory macro F1 (mean ± SD)</th></tr></thead><tbody>{Object.entries(d.selection.architectures).map(([name,a])=>{const s=confirm.models[name].summary.overall.overall;return <tr key={name}><th>{name}{name==='hybrid'?' (selected)':''}</th><td>{a.parameter_count.toLocaleString()}</td><td>{percent(a.mean_macro_f1)}</td><td>{percent(s.accuracy.mean)} ± {percent(s.accuracy.std)}</td><td>{percent(s.macro_f1.mean)} ± {percent(s.macro_f1.std)}</td></tr>;})}</tbody></table></div>
 <h3>Selected checkpoint (hybrid, seed 42, threshold 0.60) — confirmatory test only</h3>
 <MetricTable rows={[["Hybrid seed 42",selected.overall],...Object.entries(confirm.baselines).map(([name,m]):[string,Metrics]=>[`${name} baseline`,m.overall])]}/>
 <p className="notice">The hybrid CNN does not establish a statistically reliable advantage over the initial-state-proportion baseline. Paired bootstrap 95% interval for macro F1 difference: [{interval.map(x=>x.toFixed(4)).join(', ')}]. Probabilities are uncalibrated model estimates.</p>
 <h3>Selected seed-42 checkpoint — per automaton and requested density</h3>
 <MetricTable rows={[...Object.entries(selected.by_automaton),...Object.entries(selected.by_density)]}/>
 <p>Brian’s Brain activity 0.10 has weak positive recall: {percent(selected.by_density['brain:0.1'].recall)}. Many genuine stabilizations are missed.</p>
 <h3>Confusion matrix — selected seed 42, confirmatory n={selected.overall.count}</h3>
 <div className="table-scroll"><table aria-label="Selected confusion matrix"><thead><tr><th>Actual / predicted</th><th>No fixed point by N</th><th>Fixed point by N</th></tr></thead><tbody>{selected.overall.confusion_matrix.map((r,i)=><tr key={i}><th>{i?'Fixed point by N':'No fixed point by N'}</th>{r.map((v,j)=><td key={j}>{v}</td>)}</tr>)}</tbody></table></div>
 <details><summary>Phase 3 development test (720 examples; distinct from confirmatory)</summary><MetricTable rows={[["Hybrid seed 42",d.cohorts.development.models.hybrid.individual.find(r=>r.seed===42)!.metrics.overall]]}/></details>
 <details><summary>Phase 3 class counts by cohort, split, automaton and density</summary><div className="table-scroll"><table><thead><tr>{['Cohort','Split','Automaton','Density','Count','Positive','Negative'].map(c=><th key={c}>{c}</th>)}</tr></thead><tbody>{data.counts.map((r,i)=><tr key={i}>{[r.cohort,r.native_split,r.automaton,r.density,r.count,r.positive,r.negative].map((v,j)=><td key={j}>{v}</td>)}</tr>)}</tbody></table></div></details>
 <h3>Learning curves — four architectures, all three seeds</h3><img className="learning-curves" src="/api/ml/results/curves" alt="Saved training and validation learning curves for four architectures and seeds 42, 123 and 2026"/>
 <h3>CPU inference timing</h3><p>Saved benchmark, hybrid seed 42: batch 1 {data.timing['hybrid:42']['1'].batch_ms.toFixed(3)} ms; batch 128 {data.timing['hybrid:42']['128'].batch_ms.toFixed(3)} ms. Warm local model measurements; excludes HTTP, model loading, rendering and exact simulation. Hardware and batch size affect latency.</p>
 <details><summary>Phase 2 reference — different dataset, original CNN seed 42</summary><p>{data.phase2.dataset_count} trajectories, original {data.phase2.parameter_count.toLocaleString()} parameter CNN; old test n={data.phase2.test_count}. These results are not directly comparable to Phase 3 confirmatory results.</p><MetricTable rows={Object.entries(data.phase2.metrics).map(([name,m])=>[name,m.overall])}/></details>
 <h3>Scientific limitations</h3><ul>{d.limitations.filter(text=>text!=='No GUI/API implemented').map((text,i)=><li key={i}>{text}</li>)}</ul><p className="hint">The saved Phase 3 report predates this GUI integration; its historical “No GUI/API implemented” note is superseded here. Scientific results remain unchanged.</p>
 </section>;
}
