// @vitest-environment jsdom
import {afterEach,beforeEach,expect,it,vi} from 'vitest';
import {cleanup,fireEvent,render,screen,waitFor} from '@testing-library/react';
import {NeuralNetwork} from './NeuralNetwork';
import type {Definition} from '../api';
import report from '../../../backend/experiments/neural_networks/results/phase3/dashboard.json';
import development from '../../../backend/experiments/neural_networks/results/phase3/development.json';
import evaluation from '../../../backend/experiments/neural_networks/results/phase3/evaluation.json';
import old from '../../../backend/experiments/neural_networks/results/nn_seed42/evaluation.json';
const definitions=Object.fromEntries(development.sources.map(s=>[s.automaton,s.definition])) as Record<string,Definition>;
const caps={...report.capabilities,parameter_count:10497,model_available:true,definitions};
const prediction={label:1,probability:.75,threshold:.6,model_version:'celllab.p2.nn.v3',automaton:'life',horizon:20};
const ok=(data:unknown)=>({ok:true,json:async()=>data}) as Response;
beforeEach(()=>vi.stubGlobal('fetch',vi.fn(async(url:string)=>ok(
 url.endsWith('capabilities')?caps:url.endsWith('examples')?{examples:[{id:'brain',name:'brain: curated error',automaton:'brain',grid:Array.from({length:20},()=>Array(20).fill(0))}]}:
 url.endsWith('predict')?prediction:url.endsWith('verify')?{label:0,message:'No fixed point observed within 20 generations. Later stabilization is still possible.',first_fixed_generation:null,stable_grid:null}:
 url.endsWith('results')?{phase3:report,phase2:{dataset_count:1200,test_count:180,parameter_count:56545,metrics:old.metrics},timing:evaluation.timings,uncertainty:evaluation.cohorts.confirmatory.paired_bootstrap_vs_validation_selected_baseline,counts:[]}:{}
))));
afterEach(()=>{cleanup();vi.unstubAllGlobals();});

it('predicts without verification and compares only after the separate action',async()=>{
 render(<NeuralNetwork simulationConfig={null}/>);
 await screen.findByRole('group',{name:'Editable initial configuration'});
 fireEvent.click(screen.getByRole('button',{name:'Predict with Neural Network'}));
 await screen.findByText(/Estimated probability: 75.00%/);
 expect(vi.mocked(fetch).mock.calls.filter(([url])=>String(url).endsWith('/verify'))).toHaveLength(0);
 fireEvent.click(screen.getByRole('button',{name:'Verify with Simulator'}));
 await screen.findByText('NN prediction is incorrect for this configuration.');
 const calls=vi.mocked(fetch).mock.calls.filter(([url])=>/\/(predict|verify)$/.test(String(url)));
 expect(JSON.parse(String(calls[0][1]?.body))).toEqual(JSON.parse(String(calls[1][1]?.body)));
});

it('clears predictions and exact results when G0 changes',async()=>{
 render(<NeuralNetwork simulationConfig={null}/>);await screen.findByRole('group');
 fireEvent.click(screen.getByRole('button',{name:'Predict with Neural Network'}));await screen.findByText(/Estimated probability:/);
 fireEvent.click(screen.getByRole('button',{name:'Row 1, column 1: DEAD'}));
 expect(screen.queryByText(/Estimated probability:/)).toBeNull();
 expect(screen.getByRole('button',{name:'Row 1, column 1: ALIVE'})).toBeTruthy();
});

it('discards late results after editing or changing automaton',async()=>{
 render(<NeuralNetwork simulationConfig={null}/>);await screen.findByRole('group');
 let finish!:(r:Response)=>void;
 vi.mocked(fetch).mockImplementationOnce(()=>new Promise<Response>(resolve=>{finish=resolve;}));
 fireEvent.click(screen.getByRole('button',{name:'Predict with Neural Network'}));
 fireEvent.change(screen.getByLabelText('ML automaton'),{target:{value:'brain'}});
 finish(ok(prediction));
 await waitFor(()=>expect(screen.queryByText(/Predicting without simulation…/)).toBeNull());
 expect(screen.queryByText(/Estimated probability:/)).toBeNull();
 expect(screen.getByRole('button',{name:'Row 1, column 1: OFF'})).toBeTruthy();
});

it('handles unavailable optional model while retaining exact verification',async()=>{
 vi.mocked(fetch).mockImplementationOnce(async()=>ok({...caps,model_available:false,unavailable_reason:'Missing checkpoint'}));
 render(<NeuralNetwork simulationConfig={null}/>);await screen.findByText(/Missing checkpoint/);
 expect((screen.getByRole('button',{name:'Predict with Neural Network'}) as HTMLButtonElement).disabled).toBe(true);
 expect((screen.getByRole('button',{name:'Verify with Simulator'}) as HTMLButtonElement).disabled).toBe(false);
});

it('explains unavailable metadata without crashing the section',async()=>{
 vi.mocked(fetch).mockImplementationOnce(async()=>ok({model_available:false,unavailable_reason:'Saved ML metadata is missing or unreadable.'}));
 render(<NeuralNetwork simulationConfig={null}/>);
 await screen.findByText('Saved ML metadata is missing or unreadable.');
 expect(screen.queryByRole('button',{name:'Predict with Neural Network'})).toBeNull();
});

it('explains unsupported simulator grids without changing ML input',async()=>{
 render(<NeuralNetwork simulationConfig={{automaton:{...definitions.life,width:2,height:1} as Definition,initial_state:[['DEAD','ALIVE']],experiment:{generations:1,retain_history:false,save_result:false}}}/>);
 await screen.findByRole('group');
 fireEvent.click(screen.getByRole('button',{name:'Reuse simulator initial grid'}));
 await screen.findByRole('alert');
 expect(vi.mocked(fetch).mock.calls.filter(([url])=>/\/(predict|verify)$/.test(String(url)))).toHaveLength(0);
});

it('reuses compatible simulator G0 after rule validation without predicting',async()=>{
 render(<NeuralNetwork simulationConfig={{automaton:definitions.life as Definition,initial_state:Array.from({length:20},()=>Array(20).fill('DEAD')),experiment:{generations:1,retain_history:false,save_result:false}}}/>);
 await screen.findByRole('group');
 fireEvent.click(screen.getByRole('button',{name:'Reuse simulator initial grid'}));
 await screen.findByText('Simulator G0 (original initial grid)');
 expect(vi.mocked(fetch).mock.calls.filter(([url])=>String(url).endsWith('/compatibility'))).toHaveLength(1);
 expect(vi.mocked(fetch).mock.calls.filter(([url])=>/\/(predict|verify)$/.test(String(url)))).toHaveLength(0);
});

it('loads curated input without automatically predicting or simulating',async()=>{
 render(<NeuralNetwork simulationConfig={null}/>);await screen.findByRole('group');
 fireEvent.change(screen.getByLabelText('Curated demonstration'),{target:{value:'brain'}});
 expect(screen.getByRole('button',{name:'Row 1, column 1: OFF'})).toBeTruthy();
 expect(vi.mocked(fetch).mock.calls.filter(([url])=>/\/(predict|verify)$/.test(String(url)))).toHaveLength(0);
});

it('renders actual saved metrics with distinct cohorts and limitations',async()=>{
 render(<NeuralNetwork simulationConfig={null}/>);await screen.findByRole('group');
 fireEvent.click(screen.getByRole('button',{name:'Experimental results'}));
 await screen.findByRole('heading',{name:'Experimental results'});
 expect(screen.getAllByText('69.50%').length).toBeGreaterThan(0);
 expect(screen.getByText('4.76%')).toBeTruthy();
 expect(screen.getByText('170')).toBeTruthy();expect(screen.getByText('247')).toBeTruthy();
 expect(screen.getByText(/does not establish a statistically reliable advantage/)).toBeTruthy();
 expect(screen.getByText(/different dataset, original CNN/)).toBeTruthy();
});
