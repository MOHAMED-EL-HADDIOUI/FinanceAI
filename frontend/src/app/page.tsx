"use client";
import {useState} from "react";
const API="http://localhost:8000";
const EXAMPLES=["Quelles sont les étapes de la dépense publique ?","ما هي مهام الخزينة العامة للمملكة؟","What are the stages of public expenditure?"];
export default function Home(){
  const [q,setQ]=useState(""); const [out,setOut]=useState<any>(null); const [token,setToken]=useState(""); const [loading,setLoading]=useState(false); const [error,setError]=useState("");
  const [mode,setMode]=useState("hybrid"); const [llmMode,setLlmMode]=useState("extractive"); const [rerank,setRerank]=useState(false);
  async function login(){try{const r=await fetch(API+"/api/v1/auth/session",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({email:"user@financeai.demo",password:"User123!"})});if(!r.ok)throw new Error("Login failed");setToken((await r.json()).access_token);setError("");}catch(e:any){setError(e.message)}}
  async function ask(question?:string){const query=question||q; if(!query.trim())return; setLoading(true); setError("");
    try{const r=await fetch(API+"/api/v1/chat/completions",{method:"POST",headers:{Authorization:"Bearer "+token,"Content-Type":"application/json"},body:JSON.stringify({question:query,retrieval_mode:mode,llm_mode:llmMode==="llm"?"llm":undefined,rerank})}); if(!r.ok)throw new Error("Request failed "+r.status); setOut(await r.json());}catch(e:any){setError(e.message)}finally{setLoading(false)}}
  return <main dir={out?.language==="ar"?"rtl":"ltr"}>
    <header><h1 style={{margin:0}}>Ask FinanceAI</h1><p style={{color:"var(--muted)"}}>Evidence-grounded answers in FR · العربية · EN — every claim cited to a real page.</p><span className="badge badge-demo">DEMONSTRATION DATA</span></header>
    {!token?<section className="card" style={{marginTop:20}}><button className="btn-primary" onClick={login}>Login (demo user)</button>{error&&<p role="alert">{error}</p>}</section>:
    <section className="card" style={{marginTop:20}}><label>Retrieval <select value={mode} onChange={e=>setMode(e.target.value)}><option value="hybrid">Hybrid</option><option value="semantic">Semantic</option><option value="lexical">Lexical</option></select></label><label style={{marginTop:8}}>Generation <select value={llmMode} onChange={e=>setLlmMode(e.target.value)}><option value="extractive">Extractive (reliable)</option><option value="llm">NVIDIA LLM</option></select></label><label><input type="checkbox" checked={rerank} onChange={e=>setRerank(e.target.checked)} style={{width:"auto"}}/> Rerank</label></section>}
    <form onSubmit={e=>{e.preventDefault();ask()}} style={{marginTop:16}}><label htmlFor="q">Question</label><input id="q" value={q} onChange={e=>setQ(e.target.value)} placeholder="Posez votre question / اسأل سؤالك" autoFocus/><button className="btn-primary" type="submit" disabled={loading||!token} style={{marginTop:10}}>{loading?"Searching…":"Ask"}</button></form>
    <div style={{display:"flex",gap:8,flexWrap:"wrap",marginTop:12}}>{EXAMPLES.map(ex=><button key={ex} className="btn-ghost" onClick={()=>ask(ex)}>{ex}</button>)}</div>
    {error&&<p role="alert" style={{color:"var(--red)"}}>{error}</p>}
    {out&&<section className="card" style={{marginTop:20}}><p style={{whiteSpace:"pre-wrap",lineHeight:1.6}}>{out.answer}</p><p><span className="badge badge-ok">Relevance {out.confidence}</span> {out.abstained&&<span className="badge badge-warn">Abstention — insufficient evidence</span>} {out.limitations?.length?out.limitations.join("; "):""}</p><ol>{out.citations?.map((c:any,i:number)=><li key={i} style={{marginBottom:12}}><a href={API+"/api/v1/documents/"+c.document_id+"/pages/"+c.page_number}>[{i+1}] {c.document_title} — p.{c.page_number}</a><blockquote style={{background:"var(--bg)",padding:10,borderRadius:8}}>{c.quoted_evidence}</blockquote></li>)}</ol></section>}
  </main>;
}
