import {useEffect, useMemo, useRef, useState} from 'react';
import type {Config, Grid} from '../api';
import {Grid as GridView, color} from '../Grid';
import './compression.css';

type Source = 'simulation' | 'fixture' | 'json';
type Method = 'raw'|'rle'|'huffman'|'lz77'|'delta'|'delta_ref'|'deflate';
type Fixture = {name:string; automaton:string; frames:number; shape:number[]; state_count:number};
type P4Info = {name:string; automaton:string; frames:number; shape:number[]; states:string[];
  first:number[][]; last:number[][]; grid?:number[][]; generation?:number};
type BenchmarkRow = {codec:Method; bytes:number; encode_ms:number; decode_ms:number;
  ratio_vs_raw:number; saved_percent:number; round_trip:boolean};
type Representation = {representation:string;bytes:number};
type Comparison = {example:P4Info; results:BenchmarkRow[];p1_representations:Representation[];
  verified?:boolean; notes?:string};
type ArchiveInfo = {verified:boolean;codec:Method;automaton:string;states:string[];
  frames:number;shape:number[];first:number[][];last:number[][]};
type Preview = {name:string;states:string[];grid:number[][];generation:number;frames:number};

const methods: {id:Method;name:string;explanation:string}[] = [
  {id:'raw',name:'Raw · baseline',explanation:'Stores every numeric cell directly; includes the same CLP4 container metadata.'},
  {id:'rle',name:'RLE · consecutive runs',explanation:'Replaces consecutive equal cell values with a symbol and a run length.'},
  {id:'huffman',name:'Huffman · frequency coding',explanation:'Uses shorter binary codes for more frequent state IDs, with a reproducible decoding table.'},
  {id:'lz77',name:'LZ77 · repeated sequences',explanation:'Stores the distance and length of previously observed symbol sequences.'},
  {id:'delta',name:'Delta · changed cells only',explanation:'Saves periodic full frames, then only the locations and values that change.'},
  {id:'delta_ref',name:'Delta + history references',explanation:'Also refers to a previous identical generation by specifying how many steps back.'},
  {id:'deflate',name:'DEFLATE · LZ77 + Huffman',explanation:'Uses zlib/DEFLATE for an established combined compression baseline.'},
];

async function p4Request<T>(path:string, init?:RequestInit):Promise<T>{
  const response = await fetch('/api/compression/api'+path, init);
  if(!response.ok){
    const data = await response.json().catch(()=>({detail:response.statusText})) as {detail?:unknown;error?:{message?:string}};
    throw new Error(typeof data.detail==='string'?data.detail:data.error?.message??`HTTP ${response.status}`);
  }
  return response.json() as Promise<T>;
}
function post(value:unknown):RequestInit{
  return {method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(value)};
}
function numbers(grid:Grid,states:string[]):number[][]{
  return grid.map(row=>row.map(state=>states.indexOf(state)));
}
function labels(grid:number[][],states:string[]):Grid{
  return grid.map(row=>row.map(index=>states[index]??String(index)));
}
function PreviewFromInfo(data:P4Info,which:'first'|'last'='first'):Preview{
  return {name:data.automaton,states:data.states,grid:data[which],generation:which==='first'?0:data.frames-1,frames:data.frames};
}
function saveFile(blob:Blob,name:string){
  const url=URL.createObjectURL(blob);
  const link=document.createElement('a');link.href=url;link.download=name;document.body.appendChild(link);
  link.click();link.remove();window.setTimeout(()=>URL.revokeObjectURL(url),4000);
}
const formatBytes=(value:number)=>`${value.toLocaleString('en-US')} B`;

export function CompressionLab({config,currentGrid,currentGeneration=0}:{config:Config|null;currentGrid?:Grid;currentGeneration?:number}){
  const [fixtures,setFixtures]=useState<Fixture[]>([]);
  const [source,setSource]=useState<Source>('simulation');
  const [fixture,setFixture]=useState('blinker');
  const [method,setMethod]=useState<Method>('delta_ref');
  const [interval,setInterval]=useState(20);
  const [generations,setGenerations]=useState(10);
  const [repeats,setRepeats]=useState(1);
  const [useViewed,setUseViewed]=useState(false);
  const [record,setRecord]=useState<Record<string,unknown>|null>(null);
  const [recordFilename,setRecordFilename]=useState('');
  const [comparison,setComparison]=useState<Comparison|null>(null);
  const [preview,setPreview]=useState<Preview|null>(null);
  const [fixtureIndex,setFixtureIndex]=useState(0);
  const [busy,setBusy]=useState(false);
  const [error,setError]=useState('');
  const [message,setMessage]=useState('');
  const [archive,setArchive]=useState<ArchiveInfo|null>(null);
  const uploadRef=useRef<HTMLInputElement>(null);

  const validParams=Number.isInteger(generations)&&generations>=0&&generations<=200&&
    Number.isInteger(interval)&&interval>=1&&interval<=10000&&Number.isInteger(repeats)&&repeats>=1&&repeats<=5;
  const currentRecord=useMemo(()=>{
    if(!config)return null;
    const initial_state=useViewed&&currentGrid?currentGrid:config.initial_state;
    return {automaton:config.automaton,initial_state};
  },[config,useViewed,currentGrid]);
  const effectiveRecord=source==='simulation'?currentRecord:record;
  const selectedMethod=methods.find(item=>item.id===method)!;
  const available=source==='fixture'?fixtures.length>0:effectiveRecord!==null;

  useEffect(()=>{
    let live=true;
    void p4Request<Fixture[]>('/examples').then(items=>{
      if(!live)return;
      setFixtures(items);
      if(items.length&&!items.some(item=>item.name==='blinker'))setFixture(items[0].name);
    }).catch(e=>{if(live)setError(e instanceof Error?e.message:String(e));});
    return()=>{live=false};
  },[]);

  useEffect(()=>{
    setComparison(null);setArchive(null);setMessage('');setError('');
    if(source==='simulation'){
      const start=useViewed&&currentGrid?currentGrid:config?.initial_state;
      setPreview(start&&config?{
        name:config.automaton.name,states:config.automaton.states,
        grid:numbers(start,config.automaton.states),generation:0,frames:1,
      }:null);
    }else if(source==='json')setPreview(null);
  },[source,config,currentGrid,useViewed]);

  useEffect(()=>{
    if(source!=='fixture'||!fixture)return;
    let live=true;
    void p4Request<P4Info>(`/example/${encodeURIComponent(fixture)}?generation=${fixtureIndex}`).then(data=>{
      if(live)setPreview({...PreviewFromInfo(data),grid:data.grid??data.first,generation:fixtureIndex});
    }).catch(e=>{if(live)setError(e instanceof Error?e.message:String(e));});
    return()=>{live=false};
  },[source,fixture,fixtureIndex]);

  async function perform<T>(work:()=>Promise<T>,handle:(value:T)=>void){
    if(busy)return;
    setBusy(true);setError('');setMessage('');
    try{handle(await work())}catch(e){setError(e instanceof Error?e.message:String(e))}
    finally{setBusy(false)}
  }

  function selection(){return {case:fixture,repeats,keyframe_interval:interval}}
  function requestedRecord(){return {record:effectiveRecord,generations,codec:method,keyframe_interval:interval}}
  async function compare(){
    if(!validParams||!available)return;
    await perform(
      ()=>source==='fixture'?p4Request<Comparison>('/compare',post(selection())):
        p4Request<Comparison>('/compare-record',post(requestedRecord())),
      data=>{
        setComparison(data);setArchive(null);
        if(source!=='fixture')setPreview(PreviewFromInfo(data.example));
        setMessage(`Verified ${data.results.filter(r=>r.round_trip).length}/${data.results.length} lossless codecs for ${data.example.frames} generations/frames.`);
      }
    );
  }

  async function exportArchive(){
    if(!validParams||!available)return;
    await perform(async()=>{
      const endpoint=source==='fixture'?`/download/${encodeURIComponent(fixture)}/${method}?keyframe_interval=${interval}`:'/download-record';
      const response=await fetch('/api/compression/api'+endpoint,source==='fixture'?undefined:post(requestedRecord()));
      if(!response.ok){const data=await response.json().catch(()=>({detail:'Export failed.'}));throw Error(data.detail??'Export failed.');}
      return response.blob();
    },blob=>{
      saveFile(blob,`${source==='fixture'?fixture:source==='simulation'?'simulation':'custom'}_${method}.clp4`);
      setMessage('Exported the lossless .clp4 archive; import it to verify the reconstructed history.');
    });
  }

  async function openJson(file:File|undefined){
    if(!file)return;
    setError('');setMessage('');
    if(file.size>2_000_000){setError('JSON input exceeds the 2 MB demo limit.');return;}
    try{
      const parsed:unknown=JSON.parse(await file.text());
      if(!parsed||typeof parsed!=='object'||Array.isArray(parsed))throw Error('JSON must contain an object.');
      setRecord(parsed as Record<string,unknown>);setRecordFilename(file.name);
      setComparison(null);setPreview(null);
      setMessage('JSON loaded. Click Compare methods to validate the automaton and calculate its history.');
    }catch(e){setError(e instanceof Error?e.message:String(e))}
  }

  async function verifyArchive(file:File|undefined){
    if(!file)return;
    if(file.size>8_000_000){setError('Archive exceeds the 8 MB demo limit.');return;}
    await perform(async()=>{
      const response=await fetch('/api/compression/api/import',{
        method:'POST',headers:{'Content-Type':'application/octet-stream'},body:await file.arrayBuffer()});
      if(!response.ok){const data=await response.json().catch(()=>({detail:'Invalid archive.'}));throw Error(data.detail??'Invalid archive.');}
      return response.json() as Promise<ArchiveInfo>;
    },data=>{
      setArchive(data);
      setPreview({name:data.automaton,states:data.states,grid:data.last,generation:data.frames-1,frames:data.frames});
      setMessage(`SHA-256 verified · ${data.codec} · ${data.frames} frames were recovered exactly.`);
    });
  }

  const rows=comparison?[...comparison.results].sort((a,b)=>a.bytes-b.bytes):[];
  const maxBytes=Math.max(1,...rows.map(row=>row.bytes));
  const displayedGrid=preview?labels(preview.grid,preview.states):null;
  const stateCounts=preview?preview.states.map((state,i)=>({state,index:i,count:preview.grid.flat().filter(x=>x===i).length})):[];

  return <section className="p4-lab" aria-label="Compression P4 laboratory">
    <div className="p4-heading"><div><p className="eyebrow">DELIVERABLE 3 · PERSON 4</p><h2>Compression & state history</h2><p className="description">Compare seven lossless codecs on the same history, export it and verify exact decompression. The simulator and P1 representations are reused unchanged.</p></div><span className="badge">CLP4 format · SHA-256 integrity</span></div>
    {error&&<div role="alert" className="notice error">{error}</div>}{message&&<div role="status" className="notice">{message}</div>}
    <div className="p4-source-switch" role="group" aria-label="History source">
      <button className={source==='simulation'?'primary':''} onClick={()=>setSource('simulation')}>Current simulation</button>
      <button className={source==='fixture'?'primary':''} onClick={()=>{setSource('fixture');setFixtureIndex(0)}}>P1 benchmark cases</button>
      <button className={source==='json'?'primary':''} onClick={()=>setSource('json')}>Upload JSON</button>
    </div>
    <div className="p4-workspace">
      <aside className="panel p4-settings"><p className="eyebrow">01 / DATA & SETTINGS</p><h2>Experiment source</h2>
        {source==='simulation'?<>
          <p className="p4-input-note">Using <strong>{config?.automaton.name??'the current automaton'}</strong> from Simulation. No additional JSON import needed.</p>
          <label className="check"><input type="checkbox" checked={useViewed} disabled={!currentGrid} onChange={e=>setUseViewed(e.target.checked)}/> Start from viewed G{currentGeneration}</label>
        </>:source==='fixture'?<label>P1 test history
          <select aria-label="P1 test history" value={fixture} onChange={e=>{setFixture(e.target.value);setFixtureIndex(0);setComparison(null)}}>
            {fixtures.map(item=><option key={item.name} value={item.name}>{item.name} · {item.frames} frames</option>)}
          </select></label>:<>
          <label>Automaton / saved experiment (.json)<input aria-label="Custom experiment JSON" type="file" accept=".json,application/json" onChange={e=>void openJson(e.target.files?.[0])}/></label>
          <p className="p4-input-note">{recordFilename||'The backend validates the JSON and recomputes the exact transitions.'}</p>
        </>}
        {source!=='fixture'&&<label>Generations to simulate (0–200)
          <input type="number" min="0" max="200" value={generations} onChange={e=>{setGenerations(Number(e.target.value));setComparison(null);}}/>
        </label>}
        <label>Codec to export
          <select aria-label="Compression codec" value={method} onChange={e=>setMethod(e.target.value as Method)}>
            {methods.map(item=><option key={item.id} value={item.id}>{item.name}</option>)}
          </select>
        </label>
        <label>Keyframe interval
          <input aria-label="Keyframe interval" type="number" min="1" max="10000" value={interval} onChange={e=>{setInterval(Number(e.target.value));setComparison(null);}}/>
        </label>
        {source==='fixture'&&<label>Benchmark repetitions (1–5)
          <input type="number" min="1" max="5" value={repeats} onChange={e=>{setRepeats(Number(e.target.value));setComparison(null);}}/>
        </label>}
        <button className="primary wide" disabled={busy||!available||!validParams} onClick={()=>void compare()}>{busy?'Working…':'Compare 7 compression methods'}</button>
        <button className="wide" disabled={busy||!available||!validParams} onClick={()=>void exportArchive()}>↓ Export {method}.clp4</button>
        <p className="hint">All compressed results are decompressed and checked before any benchmark is accepted.</p>
      </aside>
      <div className="p4-center">
        <section className="panel"><div className="sim-heading"><div><p className="eyebrow">02 / VISUAL VERIFICATION</p><h2>{preview?.name??'Select an experiment'}</h2></div><span className="badge">G{preview?.generation??0}</span></div>
          <div className="p4-grid-stage">
            {displayedGrid?<GridView cells={displayedGrid} states={preview!.states} label={`${preview!.name}, generation ${preview!.generation}`}/>:<p className="hint">Choose a source and compare to preview its cellular history.</p>}
          </div>
          {source==='fixture'&&preview&&<label className="p4-scrubber">Generation {fixtureIndex} of {preview.frames-1}
            <input aria-label="Select generation" type="range" min="0" max={preview.frames-1} value={fixtureIndex} onChange={e=>setFixtureIndex(Number(e.target.value))}/>
          </label>}
          {source!=='fixture'&&comparison&&<div className="p4-preview-actions"><button onClick={()=>setPreview(PreviewFromInfo(comparison.example,'first'))}>Preview initial frame</button><button onClick={()=>setPreview(PreviewFromInfo(comparison.example,'last'))}>Preview final frame</button></div>}
          {preview&&<><p className="p4-dimensions">{preview.grid.length} × {preview.grid[0]?.length??0} cells · {preview.frames} saved frames</p><div className="p4-counts">{stateCounts.map(({state,index,count})=><span key={state}><i style={{background:color(state,index)}}/>{state}: <strong>{count}</strong></span>)}</div></>}
        </section>
        <section className="panel p4-results"><div className="sim-heading"><div><p className="eyebrow">03 / COMPRESSION COMPARISON</p><h2>Storage and execution cost</h2></div>{rows.length>0&&<span className="badge">{rows.length}/{rows.length} verified</span>}</div>
          {rows.length===0?<p className="hint">Run a comparison to see the compressed byte sizes, saved space and encode/decode times.</p>:<>
            <div className="p4-bars">{rows.map((row,i)=><div className="p4-bar" key={row.codec}><span>{row.codec}{i===0?' ★':''}</span><div><i style={{width:`${Math.max(1,(row.bytes/maxBytes)*100)}%`}}/></div><span>{formatBytes(row.bytes)}</span></div>)}</div>
            <div className="p4-table-wrap"><table><thead><tr><th>Codec</th><th>Bytes</th><th>Saved vs raw</th><th>Encode (ms)</th><th>Decode (ms)</th><th>Exact?</th></tr></thead><tbody>
              {rows.map((row,i)=><tr key={row.codec} className={i===0?'p4-best':''}><td>{row.codec}{i===0&&<em>smallest</em>}</td><td>{formatBytes(row.bytes)}</td><td>{row.saved_percent}%</td><td>{row.encode_ms.toFixed(3)}</td><td>{row.decode_ms.toFixed(3)}</td><td>{row.round_trip?'✓':'✗'}</td></tr>)}
            </tbody></table></div>
          </>}
        </section>
      </div>
      <aside className="p4-right"><section className="panel"><p className="eyebrow">04 / ROUND-TRIP</p><h2>Import an archive</h2><p className="hint">Open a .clp4 archive to validate its checksum and recover the original cellular history.</p>
          <input ref={uploadRef} aria-label="Upload CLP4 archive" type="file" accept=".clp4,application/octet-stream" onChange={e=>{void verifyArchive(e.target.files?.[0]);e.target.value='';}}/>
          <button className="wide" disabled={busy} onClick={()=>uploadRef.current?.click()}>↑ Import & verify .clp4</button>
          {archive&&<div className="p4-archive-result"><strong>✓ SHA-256 verified</strong><p>{archive.codec} · {archive.frames} frames · {archive.shape.join(' × ')}</p></div>}
        </section>
        <section className="panel"><p className="eyebrow">05 / P1 REPRESENTATIONS</p><h2>Dense, sparse, packed</h2><p className="hint">Reuses the original P1 encoders. Sizes include P1 headers and buffers, not the CLP4 container.</p>
          {comparison?.p1_representations.length?<div className="p4-p1-list">{comparison.p1_representations.map(row=><div key={row.representation}><span>{row.representation}</span><strong>{formatBytes(row.bytes)}</strong></div>)}</div>:<p className="hint">Run a comparison to see these baseline sizes.</p>}
        </section>
        <section className="panel"><p className="eyebrow">06 / METHOD</p><h2>{selectedMethod.name}</h2><p className="p4-input-note">{selectedMethod.explanation}</p></section>
      </aside>
    </div>
  </section>;
}
