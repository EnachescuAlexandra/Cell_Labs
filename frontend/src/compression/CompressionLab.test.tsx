// @vitest-environment jsdom
import {afterEach, beforeEach, describe, expect, it, vi} from 'vitest';
import {cleanup, fireEvent, render, screen, waitFor} from '@testing-library/react';
import {CompressionLab} from './CompressionLab';
import type {Config} from '../api';

const config: Config = {
  automaton: {name: 'Game of Life', width: 2, height: 2, states: ['DEAD', 'ALIVE'],
    neighborhood: 'moore', default: 'keep', rules: []},
  initial_state: [['DEAD', 'ALIVE'], ['ALIVE', 'DEAD']],
  experiment: {generations: 1, retain_history: false, save_result: false},
};
const sample = {name: 'blinker', automaton: 'Game of Life', frames: 3,
  shape: [2,2],states: ['DEAD','ALIVE'],
  first: [[0,1],[1,0]], last: [[0,1],[1,0]],grid: [[0,1],[1,0]]};
const benchmark = {example: sample, verified: true, results: [
  {codec:'raw',bytes:120,encode_ms:0.1,decode_ms:0.2,ratio_vs_raw:1,saved_percent:0,round_trip:true},
  {codec:'rle',bytes:80,encode_ms:0.2,decode_ms:0.2,ratio_vs_raw:1.5,saved_percent:33.33,round_trip:true},
],p1_representations:[{representation:'P1 packed',bytes:16}]};

beforeEach(()=>{
  vi.stubGlobal('fetch',vi.fn(async (url:string)=>{
    const path=String(url);
    const data=path.endsWith('/examples')?[{name:'blinker',automaton:'Game of Life',frames:3,shape:[2,2],state_count:2}]:
      path.includes('/example/blinker')?sample:
      path.endsWith('/compare')||path.endsWith('/compare-record')?benchmark:{};
    return {ok:true,json:async()=>data};
  }));
});
afterEach(()=>{cleanup();vi.unstubAllGlobals();});

describe('P4 integrated Compression tab',()=>{
  it('uses the active simulation definition, without modifying the source',async()=>{
    const original=JSON.stringify(config);
    render(<CompressionLab config={config}/>);
    fireEvent.click(screen.getByText('Compare 7 compression methods'));
    await screen.findByText('P1 packed');
    const call=vi.mocked(fetch).mock.calls.find(([url])=>String(url).endsWith('/compare-record'));
    expect(call).toBeTruthy();
    const payload=JSON.parse(String((call![1] as RequestInit).body));
    expect(payload.record.automaton).toEqual(config.automaton);
    expect(payload.record.initial_state).toEqual(config.initial_state);
    expect(payload.generations).toBe(10);
    expect(JSON.stringify(config)).toBe(original);
    expect(screen.getByText('33.33%')).toBeTruthy();
  });

  it('can compare P1 fixture histories from the same UI',async()=>{
    render(<CompressionLab config={config}/>);
    fireEvent.click(screen.getByText('P1 benchmark cases'));
    await screen.findByRole('img',{name:/Game of Life, generation 0/});
    fireEvent.click(screen.getByText('Compare 7 compression methods'));
    await waitFor(()=>expect(vi.mocked(fetch).mock.calls.some(([url])=>String(url).endsWith('/compare'))).toBe(true));
    const call=vi.mocked(fetch).mock.calls.find(([url])=>String(url).endsWith('/compare'))!;
    expect(JSON.parse(String((call[1] as RequestInit).body))).toMatchObject({case:'blinker',repeats:1});
  });

  it('shows a message instead of comparing without a loaded simulator',()=>{
    render(<CompressionLab config={null}/>);
    expect((screen.getByText('Compare 7 compression methods') as HTMLButtonElement).disabled).toBe(true);
  });
});
