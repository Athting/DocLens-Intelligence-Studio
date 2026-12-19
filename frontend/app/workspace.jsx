'use client';
import {useEffect,useRef,useState} from 'react';
import {Icon} from './icons';

const base='/api';
export default function Workspace({doc,back,fail}) {
  const [page,setPage]=useState(1),[info,setInfo]=useState(null),[highlight,setHighlight]=useState(null);
  const [messages,setMessages]=useState([]),[question,setQuestion]=useState(''),[busy,setBusy]=useState(false);
  const [zoom,setZoom]=useState(100);
  const [stage,setStage]=useState('');
  const thread=useRef(null);
  const [failed,setFailed]=useState(null);
  useEffect(()=>{
    if(thread.current) thread.current.scrollTop=thread.current.scrollHeight;
  },[messages,stage,busy,failed]);
  const [outline,setOutline]=useState([]);
  useEffect(()=>{
    fetch(base+'/v1/documents/'+doc.id+'/outline').then(r=>r.json()).then(setOutline).catch(()=>{});
  },[doc.id]);
  useEffect(()=>{
    let live=true;
    fetch(base+'/v1/documents/'+doc.id+'/pages/'+page).then(r=>{if(!r.ok)throw Error('Page unavailable');return r.json();})
      .then(p=>{if(live)setInfo(p);}).catch(e=>{if(live)fail(e.message);});
    return ()=>{live=false;};
  },[doc.id,page,fail]);
  useEffect(()=>{
    function key(e) {
      if(['INPUT','TEXTAREA','SELECT'].includes(e.target.tagName)) return;
      if(e.key==='j')setPage(p=>Math.min(doc.pages,p+1));
      if(e.key==='k')setPage(p=>Math.max(1,p-1));
      if(e.key==='/'){e.preventDefault();document.getElementById('question')?.focus();}
    }
    window.addEventListener('keydown',key);return ()=>window.removeEventListener('keydown',key);
  },[doc.pages]);
  function jump(n,source=null){setPage(n);setHighlight(source);}
  async function ask(q,retry=false) {
    q=q.trim(); if(!q||busy)return;
    setQuestion('');setFailed(null);if(!retry)setMessages(m=>[...m,{question:q}]);setBusy(true);
    try {
      const r=await fetch(base+'/v1/documents/'+doc.id+'/ask/stream',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({question:q})});
      if(!r.ok) {
        let detail;
        try {detail=(await r.json()).detail;} catch {}
        throw Error(typeof detail==='string'?detail:'The assistant could not be reached. Please try again.');
      }
      if(!r.body)throw Error('The assistant returned an empty response.');
      const reader=r.body.getReader(), decoder=new TextDecoder();
      let buffer='', a=null;
      while(true) {
        const {done,value}=await reader.read();
        if(done)break;
        buffer+=decoder.decode(value,{stream:true}).replace(/\r/g,'');
        const events=buffer.split('\n\n');buffer=events.pop();
        for(const event of events) {
          if(event.startsWith(':'))continue;
          const lines=event.split('\n'), kind=lines[0]?.slice(7), data=JSON.parse(lines[1]?.slice(6)||'{}');
          if(kind==='stage')setStage(data.tool+' · '+data.detail);
          if(kind==='result')a=data;
          if(kind==='error')throw Error(data.message);
        }
      }
      if(!a)throw Error('Answer unavailable. Please try again.');
      setMessages(m=>[...m,{answer:a}]);
      if(a.retryable)setFailed({question:q,message:'You can retry the answer.'});
      if(a.sources?.length)jump(a.sources[0].page,a.sources[0]);
    } catch(e){setFailed({question:q,message:e.message||'The assistant could not be reached.'});} finally{setBusy(false);setStage('');}
  }
  const box=highlight?.page===page?highlight.bbox:null;
  const kinds=info?.number===page?info.kinds:[];
  const evidence=info?.number===page?info.elements.find(e=>e.id===highlight?.element_id):null;
  return <div className="workspace">
    <div className="workhead"><button className="textbtn" onClick={back}>← Library</button><span className="divider"/><Icon name="file" size={19}/><b>{doc.filename}</b></div>
    <div className="workgrid">
      <aside className="pages"><div className="panehead"><Icon name="layers" size={17}/> Pages <span>{doc.pages}</span></div>
        <details className="outline"><summary>Outline</summary>{outline.map(o=><button key={o.page} onClick={()=>jump(o.page)}>{o.page}. {o.title}</button>)}</details>
        {Array.from({length:doc.pages},(_,i)=><button className={'thumb '+(page===i+1?'chosen':'')} key={i} onClick={()=>jump(i+1)}>
          <img loading="lazy" src={base+'/v1/documents/'+doc.id+'/pages/'+(i+1)+'/image'} alt={'Page '+(i+1)}/><small>{i+1}</small>
        </button>)}
      </aside>
      <section className="viewer"><div className="viewtools"><div><button onClick={()=>jump(Math.max(1,page-1))} disabled={page===1}>‹</button> <span>{page} / {doc.pages}</span> <button onClick={()=>jump(Math.min(doc.pages,page+1))} disabled={page===doc.pages}>›</button></div>
        <div><button onClick={()=>setZoom(z=>Math.max(60,z-20))}>−</button> <span>{zoom}%</span> <button onClick={()=>setZoom(z=>Math.min(180,z+20))}>+</button></div></div>
        <div className="canvas"><div className="paper" style={{width:zoom+'%'}}>
          <img src={base+'/v1/documents/'+doc.id+'/pages/'+page+'/image'} alt={'Document page '+page}/>
          {box&&<div className="highlight" style={{left:box[0]*100+'%',top:box[1]*100+'%',width:(box[2]-box[0])*100+'%',height:(box[3]-box[1])*100+'%'}}/>}
        </div></div>
        <div className="evidenceinfo"><b>Page {page}</b> {kinds.map(k=><span className="tag" key={k}>{k}</span>)}
          {highlight?.page===page&&<p>{highlight.evidence_text}</p>}
          {evidence?.data?.rows&&<details><summary>Extracted table</summary><table><tbody>{evidence.data.rows.map((row,i)=><tr key={i}>{row.map((c,j)=><td key={j}>{c}</td>)}</tr>)}</tbody></table></details>}
          {evidence?.data?.series&&<details><summary>Extracted chart</summary>{evidence.data.series.map((s,i)=><div key={i}>{s.label}: {s.value} · {s.value_type}</div>)}</details>}
          {evidence?.data?.transcription&&<details><summary>Visual transcription</summary><pre>{JSON.stringify(evidence.data.transcription,null,2)}</pre></details>}
        </div>
      </section>
      <aside className="chatpane"><div className="panehead"><Icon name="spark" size={18}/> Document assistant</div>
        <div className="thread" ref={thread}>{!messages.length&&<div className="chatempty"><span className="emptyicon"><Icon name="spark" size={25}/></span><h3>Ask this document</h3><p>Explore the document and inspect the evidence behind each answer.</p>
          {['Summarise the key findings','What are the main figures?','Explain the main table'].map(q=><button className="suggestion" key={q} onClick={()=>ask(q)}>{q} <Icon name="arrow" size={14}/></button>)}</div>}
          {messages.map((m,i)=>m.question?<div className="userbubble" key={i}>{m.question}</div>:<div className="answercard" key={i}>
            {m.answer.response_type!=='conversation'&&<span className={'badge '+m.answer.evidence_status}><i/>{m.answer.evidence_status}</span>}
            <p>{m.answer.answer||m.answer.abstain_reason}</p>
            {m.answer.assumptions?.map((a,j)=><small key={j}>{a}</small>)}
            {m.answer.needs_clarification&&m.answer.candidates?.map((c,j)=><button className="sourcechip" key={j} onClick={()=>setQuestion(c)}>{c}</button>)}
            {m.answer.sources?.map(s=><button className="sourcechip" key={s.element_id} onClick={()=>jump(s.page,s)}>Page {s.page} · {s.kind} <Icon name="chevron" size={13}/></button>)}
            {m.answer.response_type!=='conversation'&&<><small>Confidence {Math.round(m.answer.confidence*100)}% · {m.answer.metrics.latency_ms} ms</small>
            <details><summary>How I got this</summary>{m.answer.trace.map((t,j)=><div className="tracestep" key={j}><b>{t.tool}</b> · {t.detail}</div>)}</details></>}
          </div>)}
          {busy&&<div className="working"><Icon name="spark" size={16}/> {stage||'Searching evidence…'}</div>}
          {failed&&<div className="chaterror" role="alert"><p>{failed.message}</p><button className="textbtn" onClick={()=>ask(failed.question,true)}>Retry answer</button></div>}
        </div>
        <form className="askform" onSubmit={e=>{e.preventDefault();ask(question);}}>
          <input id="question" value={question} onChange={e=>setQuestion(e.target.value)} placeholder="Ask a question…" maxLength={1500}/>
          <button className="primary" disabled={busy||!question.trim()} aria-label="Send question"><Icon name="send" size={18}/></button>
        </form>
      </aside>
    </div>
  </div>;
}
