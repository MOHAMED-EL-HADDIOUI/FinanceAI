"use client"; import {useState} from "react"; const API="http://localhost:8000";
export default function MyActivity(){const [data,setData]=useState<any>(null);
async function load(){const r=await fetch(API+"/api/v1/auth/session",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({email:"user@financeai.demo",password:"User123!"})});const t=(await r.json()).access_token;setData(await (await fetch(API+"/api/v1/activity/me",{headers:{Authorization:"Bearer "+t}})).json());}
return <main style={{maxWidth:900,margin:"auto",padding:24}}><h1>My Activity</h1><button onClick={load}>Load</button>{data&&<ul>{data.map((e:any,i:number)=><li key={i}>{e.event_type} {e.occurred_at}</li>)}</ul>}</main>}
