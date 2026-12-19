'use client';
import {useCallback, useEffect, useRef, useState} from 'react';
import {Brand, HeroArt, Icon} from './icons';
import Workspace from './workspace';

const api = '/api';
async function request(path, options={}) {
  const r = await fetch(api+path,options);
  if (!r.ok) {
    let message = 'Request failed';
    try { message = (await r.json()).detail || message; } catch {}
    throw new Error(typeof message === 'string' ? message : 'Request failed');
  }
  return r.json();
}
const json = body => ({method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)});
function Badge({status}) {
  return <span className={'badge '+status}><i/>{status[0].toUpperCase()+status.slice(1)}</span>;
}
function dateLabel(date) {
  return new Date(date).toLocaleDateString(undefined,{month:'short',day:'numeric',year:'numeric'});
}
function LatencyChart({history=[]}) {
  const values=history.slice(-40).map(r=>r.latency_ms);
  const max=Math.max(1,...values);
  const points=values.map((v,i)=>(12+i*676/Math.max(1,values.length-1))+','+(100-86*v/max)).join(' ');
  return values.length?<svg className="linechart" viewBox="0 0 700 112" preserveAspectRatio="none" role="img" aria-label="Recent question latency">
    {[20,60,100].map(y=><line key={y} x1="0" x2="700" y1={y} y2={y} stroke="var(--line)"/>)}
    <polyline points={points} fill="none" stroke="#7965e8" strokeWidth="3" vectorEffect="non-scaling-stroke"/>
  </svg>:<p>No questions recorded yet.</p>;
}
export default function Home() {
  const [view,setView]=useState('library'), [docs,setDocs]=useState([]), [selected,setSelected]=useState(null);
  const [dark,setDark]=useState(false), [drag,setDrag]=useState(false), [busy,setBusy]=useState(false);
  const [collapsed,setCollapsed]=useState(false);
  const [error,setError]=useState(''), [filter,setFilter]=useState(''), [metrics,setMetrics]=useState(null);
  const [evaluation,setEvaluation]=useState(null), [evalDoc,setEvalDoc]=useState(''), [evalBusy,setEvalBusy]=useState(false);
  const [category,setCategory]=useState('All');
  const input=useRef(null);
  const refresh=useCallback(async()=>{ try { setDocs(await request('/v1/documents')); } catch {} },[]);
  useEffect(()=>{ refresh(); const t=setInterval(refresh,3500); return ()=>clearInterval(t); },[refresh]);
  useEffect(()=>{ document.documentElement.dataset.theme=dark?'dark':'light'; },[dark]);
  useEffect(()=>{ if(!error) return; const t=setTimeout(()=>setError(''),6000); return ()=>clearTimeout(t); },[error]);
  useEffect(()=>{ if(view==='metrics') request('/v1/metrics').then(setMetrics).catch(e=>setError(e.message)); },[view,evaluation]);
  async function upload(file) {
    if(!file) return;
    setBusy(true);
    try {
      const data=new FormData(); data.append('file',file);
      await request('/v1/documents',{method:'POST',body:data}); await refresh(); setView('library');
    } catch(e) {setError(e.message);} finally {setBusy(false); if(input.current) input.current.value='';}
  }
  async function demo() {
    setBusy(true);
    try {
      const r=await fetch(api+'/v1/demo');
      if(!r.ok) throw new Error('Could not load the sample document');
      await upload(new File([await r.blob()],'DocLens Demo.pdf',{type:'application/pdf'}));
    } catch(e) {setError(e.message);} finally {setBusy(false);}
  }
  function open(doc) {setSelected(doc);setView('workspace');}
  async function removeDocument(doc) {
    if (!window.confirm(`Delete “${doc.filename}”? Its pages and saved answers will be permanently removed.`)) return;
    try {
      await request('/v1/documents/'+doc.id,{method:'DELETE'});
      if (selected?.id===doc.id) {setSelected(null);setView('library');}
      if (evalDoc===doc.id) {setEvalDoc('');setEvaluation(null);}
      await refresh();
    } catch(e) {setError(e.message);}
  }
  async function reprocessDocument(doc) {
    if (!window.confirm(`Reprocess “${doc.filename}”? The PDF is kept. Extracted pages and saved answers will be replaced.`)) return;
    try {
      await request('/v1/documents/'+doc.id+'/reprocess',{method:'POST'});
      await refresh();
    } catch(e) {setError(e.message);}
  }
  async function retry(id) {
    try {await request('/v1/documents/'+id+'/retry',{method:'POST'}); await refresh();} catch(e){setError(e.message);}
  }
  async function runEvaluation() {
    if(!evalDoc) return;
    setEvalBusy(true);
    try {setEvaluation(await request('/v1/eval/run',json({document_id:evalDoc})));} catch(e){setError(e.message);} finally{setEvalBusy(false);}
  }
  const active=docs.find(d=>d.id===selected?.id)||selected;
  const visible=docs.filter(d=>d.filename.toLowerCase().includes(filter.toLowerCase()));
  return <div className={'shell '+(collapsed?'sidebarcollapsed':'')}>
    <aside className="sidebar">
      <div className="brand"><Brand/><div><strong>DocLens</strong><small>Intelligence Studio</small></div></div>
      <div className="navheading"><span className="navlabel">STUDIO</span>
        <button className="collapsebtn" aria-label={collapsed?'Expand sidebar':'Collapse sidebar'} title={collapsed?'Expand sidebar':'Collapse sidebar'} onClick={()=>setCollapsed(!collapsed)}>{collapsed?'›':'‹'}</button></div>
      <nav>
        <button aria-label="Document library" title="Document library" className={view==='library'?'nav active':'nav'} onClick={()=>setView('library')}><Icon name="library"/><span>Document library</span></button>
        <button aria-label="Workspace" title="Workspace" className={view==='workspace'?'nav active':'nav'} onClick={()=>selected?setView('workspace'):setError('Open a ready document from the library first.')}><Icon name="workspace"/><span>Workspace</span></button>
        <button aria-label="Analytics" title="Analytics" className={view==='metrics'?'nav active':'nav'} onClick={()=>setView('metrics')}><Icon name="chart"/><span>Analytics</span></button>
      </nav>
      <div className="sidebottom"><div className="sideicon"><Icon name="spark" size={18}/></div><div><b>DocLens Studio</b><small>Document intelligence</small></div></div>
    </aside>
    <main className="main">
      <header className="topbar"><div className="crumb">Studio <Icon name="chevron" size={14}/> <b>{view==='library'?'Document library':view==='workspace'?'Workspace':'Analytics'}</b></div>
        <button className="iconbtn" title={dark?'Switch to light mode':'Switch to dark mode'} onClick={()=>setDark(!dark)}><Icon name={dark?'sun':'moon'} size={19}/></button>
      </header>
      {view==='library' && <div className="content">
        <div className="heading"><div className="eyebrow"><Icon name="layers" size={15}/> DOCUMENT WORKSPACE</div><h1>Document library</h1><p>Upload, organise, and explore your documents in one place.</p></div>
        <section className={'uploadhero '+(drag?'dragging':'')} onDragOver={e=>{e.preventDefault();setDrag(true);}} onDragLeave={()=>setDrag(false)} onDrop={e=>{e.preventDefault();setDrag(false);upload(e.dataTransfer.files[0]);}}>
          <div className="herocopy"><div className="uploadicon"><Icon name="upload" size={22}/></div><h2>Bring a document to life</h2><p>Drag and drop a PDF here, or browse your files to start analysing.</p>
            <div className="heroactions"><button className="primary" disabled={busy} onClick={()=>input.current?.click()}><Icon name="upload" size={17}/> {busy?'Uploading…':'Upload PDF'}</button>
            <button className="textbtn" disabled={busy} onClick={demo}>Try sample document <Icon name="arrow" size={16}/></button></div>
            <input ref={input} type="file" accept=".pdf,application/pdf" hidden onChange={e=>upload(e.target.files[0])}/>
          </div><HeroArt/>
        </section>
        <section className="librarysection">
          <div className="sectionhead"><div><div className="eyebrow muted">YOUR COLLECTION</div><h2>Documents <span className="count">{docs.length}</span></h2></div>
            <label className="searchbox"><Icon name="search" size={17}/><input placeholder="Search documents" value={filter} onChange={e=>setFilter(e.target.value)}/></label></div>
          <div className="tablewrap"><table><thead><tr><th>Document name</th><th>Pages</th><th>Status</th><th>Added</th><th></th></tr></thead>
            <tbody>{visible.map(d=><tr key={d.id}><td><div className="filecell"><span className="fileicon"><Icon name="file" size={21}/></span><b>{d.filename}</b></div></td><td>{d.pages||'—'}</td>
              <td><Badge status={d.status}/>{['queued','processing'].includes(d.status)&&<small className="progress">{d.progress}%</small>}</td><td>{dateLabel(d.created_at)}</td>
              <td><div className="documentactions">{d.status==='ready'?<button className="openbtn" onClick={()=>open(d)}>Open <Icon name="chevron" size={15}/></button>:d.status==='failed'?<button className="openbtn" onClick={()=>retry(d.id)}>Retry</button>:null}<button className="openbtn" disabled={['queued','processing'].includes(d.status)} onClick={()=>reprocessDocument(d)} aria-label={'Reprocess '+d.filename}>Reprocess</button><button className="deletebtn" disabled={['queued','processing'].includes(d.status)} onClick={()=>removeDocument(d)} aria-label={'Delete '+d.filename}>Delete</button></div></td></tr>)}</tbody>
          </table>{!visible.length&&<div className="empty"><span className="emptyicon"><Icon name="library" size={28}/></span><b>{filter?'No matching documents':'Your library is empty'}</b><p>{filter?'Try another search.':'Upload a PDF or try the sample to get started.'}</p></div>}</div>
        </section>
      </div>}
      {view==='workspace' && active && <Workspace key={active.id} doc={active} back={()=>setView('library')} fail={setError}/>}
      {view==='metrics' && <div className="content">
        <div className="heading"><div className="eyebrow"><Icon name="chart" size={15}/> OBSERVABILITY</div><h1>Analytics & evaluation</h1><p>Monitor answer performance and evaluate the sample document.</p></div>
        <div className="kpis">{[['Evaluation accuracy',evaluation?Math.round(evaluation.accuracy*100)+'%':'—'],['Median latency',(metrics?.p50_ms??0)+' ms'],['Avg cost / question','$'+((metrics?.cost_usd??0)/Math.max(1,metrics?.questions??0)).toFixed(4)],['Abstention',Math.round((metrics?.abstention_rate??0)*100)+'%']].map(([k,v])=><div className="kpi" key={k}><small>{k}</small><strong>{v}</strong></div>)}</div>
        <section className="panel"><h2>Latency history</h2><LatencyChart history={metrics?.history}/></section>
        <section className="panel"><h2>Cost by stage</h2>{Object.entries(metrics?.cost_by_stage||{}).length?Object.entries(metrics.cost_by_stage).map(([stage,cost])=><div className="costrow" key={stage}><span>{stage}</span><div><i style={{width:(100*cost/Math.max(.000001,...Object.values(metrics.cost_by_stage)))+'%'}}/></div><b>${cost.toFixed(4)}</b></div>):<p>No model cost recorded. Local answers have no model cost.</p>}</section>
        <section className="panel"><h2>Evaluation suite</h2><p>26 questions covering text, tables, charts, diagrams and abstention.</p>
          <div className="evalactions"><select value={evalDoc} onChange={e=>{setEvalDoc(e.target.value);setEvaluation(null);}}><option value="">Select sample document</option>{docs.filter(d=>d.status==='ready'&&d.filename==='DocLens Demo.pdf').map(d=><option key={d.id} value={d.id}>{d.filename}</option>)}</select>
          <button className="primary" disabled={!evalDoc||evalBusy} onClick={runEvaluation}>{evalBusy?'Evaluating…':'Run evaluation'}</button><button className="textbtn" onClick={demo} disabled={busy}>Load sample</button></div>
          {evaluation&&<><p>Pass rate: <b>{Math.round(evaluation.accuracy*100)}%</b> · Source accuracy: <b>{Math.round(evaluation.source_accuracy*100)}%</b></p>
          <select value={category} onChange={e=>setCategory(e.target.value)}>{['All',...new Set(evaluation.rows.map(r=>r.category))].map(c=><option key={c}>{c}</option>)}</select>
          <div className="tablewrap"><table><thead><tr><th>Category</th><th>Question / expected</th><th>Actual</th><th>Page</th><th>Status</th><th>Latency</th></tr></thead>
          <tbody>{evaluation.rows.filter(r=>category==='All'||r.category===category).map((r,i)=><tr key={i}><td>{r.category}</td><td>{r.question}<small>{r.terms.join(', ')||'Abstain'}</small></td><td>{r.actual}</td><td>{r.evidence_pages.join(', ')||'—'}</td><td><Badge status={r.pass?'pass':'failed'}/></td><td>{r.latency_ms} ms</td></tr>)}</tbody></table></div></>}
        </section>
      </div>}
    </main>
    {error&&<div className="toast" role="alert">{error}<button onClick={()=>setError('')}>×</button></div>}
  </div>;
}
