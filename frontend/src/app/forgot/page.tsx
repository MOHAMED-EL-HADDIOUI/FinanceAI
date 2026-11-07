"use client"; import {useState} from "react"; const API="http://localhost:8000";
export default function Forgot(){const [email,setEmail]=useState("");const [msg,setMsg]=useState("");
async function submit(e:any){e.preventDefault();const r=await fetch(API+"/api/v1/auth/forgot",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({email})});setMsg(r.ok?"Check your inbox (demo mode)":"Failed")}
return <main><h1>Forgot Password</h1><form onSubmit={submit} className="card"><input value={email} onChange={e=>setEmail(e.target.value)} placeholder="Email" required/><button className="btn-primary" type="submit">Reset</button></form><p>{msg}</p></main>}
