import type {Grid as Cells} from './api';

const palette = ['#167c8e','#e3a331','#9c6cd0','#e96949','#4278c1','#699d48'];
export function color(state:string,index:number){return ({DEAD:'#e8edf2',EMPTY:'#e8edf2',OFF:'#e8edf2',ALIVE:'#167c8e',FIRING:'#167c8e',TREE:'#4b916b',FIRE:'#eb7049',CRYSTAL:'#399ed2',DYING:'#e3a331'} as Record<string,string>)[state] ?? palette[index%palette.length];}

/** Shared simulator/ML grid; an optional paint action makes cells accessible buttons. */
export function Grid({cells,states,label,onPaint}:{cells:Cells;states:string[];label:string;onPaint?:(row:number,column:number)=>void}){
 const width=cells[0].length;
 return <div role={onPaint?'group':'img'} aria-label={label} className="grid" style={{gridTemplateColumns:`repeat(${width},1fr)`,aspectRatio:`${width}/${cells.length}`}}>{cells.flat().map((state,i)=>{
  const title=`Row ${Math.floor(i/width)+1}, column ${i%width+1}: ${state}`;
  const style={background:color(state,states.indexOf(state))};
  return onPaint?<button key={i} className="grid-cell" aria-label={title} title={title} style={style} onClick={()=>onPaint(Math.floor(i/width),i%width)}/>:<div key={i} title={title} style={style}/>;
 })}</div>;
}
