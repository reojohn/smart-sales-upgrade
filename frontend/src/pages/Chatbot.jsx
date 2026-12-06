import React,{useState,useEffect,useRef} from "react";
import {SparklesIcon,PaperAirplaneIcon,TrashIcon,ShieldCheckIcon,ClipboardDocumentIcon} from "@heroicons/react/24/outline";
import "./assistant.css";
const suggestions=["Summarize my sales","Which products are low on stock?","Explain my revenue forecast","Which products should I restock?","Show my gross profit","Show my top selling products"];
const modes={verified:"Verified local calculation",ai:"AI commentary · backend figures",local_only:"Local mode",unavailable:"Service notice"};
const demoPrefix="**Synthetic demo data — not actual store records.**";
function cleanReply(text){const old=demoPrefix+"\\n\\n";return text.startsWith(old)?demoPrefix+"\n\n"+text.slice(old.length):text}
function initial(key){try{const a=JSON.parse(localStorage.getItem(key));return Array.isArray(a)?a.filter(m=>m&&typeof m.text==="string"&&["bot","user"].includes(m.sender)).slice(-60).map(m=>({sender:m.sender,text:(m.sender==="bot"?cleanReply(m.text):m.text).slice(0,16000),mode:m.mode,sources:Array.isArray(m.sources)?m.sources.filter(s=>typeof s==="string").slice(0,6):[],revision:Number.isInteger(m.revision)?m.revision:null})):[]}catch{return []}}
function Inline({text}){return text.replace(/<br\s*\/?\s*>/gi," · ").split(/(\*\*[^*]+\*\*|`[^`]+`)/g).map((p,i)=>p.startsWith("**")&&p.endsWith("**")?<strong key={i}>{p.slice(2,-2)}</strong>:p.startsWith("`")&&p.endsWith("`")?<code key={i}>{p.slice(1,-1)}</code>:p)}
// Render a small safe Markdown subset as React text nodes; never inject HTML.
function Reply({text}){
 const lines=text.split(/\r?\n/), blocks=[];
 for(let i=0;i<lines.length;i++){
  const l=lines[i].trim();if(!l)continue;
  if(/^#{1,4}\s/.test(l)){blocks.push(<h3 key={i}><Inline text={l.replace(/^#{1,4}\s+/,"")}/></h3>);continue}
  if(l.startsWith("|")&&i+1<lines.length&&/^\s*\|?[\s:|-]+\|?\s*$/.test(lines[i+1])){
   const cells=x=>x.trim().replace(/^\||\|$/g,"").split("|").map(v=>v.trim());
   const key=i,heads=cells(l),rows=[];i+=2;
   while(i<lines.length&&lines[i].trim().startsWith("|")){rows.push(cells(lines[i]));i++}i--;
   blocks.push(<div className="ss-ai-table" key={key}><table><thead><tr>{heads.map((v,j)=><th key={j}><Inline text={v}/></th>)}</tr></thead><tbody>{rows.map((r,j)=><tr key={j}>{r.map((v,k)=><td key={k}><Inline text={v}/></td>)}</tr>)}</tbody></table></div>);continue
  }
  if(/^\d+[.)]\s/.test(l)){const key=i,items=[];while(i<lines.length&&/^\d+[.)]\s/.test(lines[i].trim())){items.push(lines[i].trim().replace(/^\d+[.)]\s+/,""));i++}i--;blocks.push(<ol key={key}>{items.map((v,k)=><li key={k}><Inline text={v}/></li>)}</ol>);continue}
  if(/^[-*]\s/.test(l)){const key=i,items=[];while(i<lines.length&&/^[-*]\s/.test(lines[i].trim())){items.push(lines[i].trim().slice(2));i++}i--;blocks.push(<ul key={key}>{items.map((v,j)=><li key={j}><Inline text={v}/></li>)}</ul>);continue}
  blocks.push(<p key={i}><Inline text={l}/></p>)
 }
 return <div className="ss-ai-reply">{blocks}</div>
}
export default function Chatbot({workspaceMode="local"}){
 const storageKey=`chatbotMessages-8.6-${workspaceMode}`;
 const [messages,setMessages]=useState(()=>workspaceMode==="demo"?[]:initial(storageKey)),[input,setInput]=useState(""),[busy,setBusy]=useState(false),[error,setError]=useState(""),[status,setStatus]=useState(null),[statusError,setStatusError]=useState(""),[statusAttempt,setStatusAttempt]=useState(0),[share,setShare]=useState(workspaceMode==="local-demo"),[copied,setCopied]=useState(-1),[draft,setDraft]=useState(""),[progress,setProgress]=useState("");
 const history=useRef(null),request=useRef(null),mounted=useRef(true),last=useRef(null);
 useEffect(()=>{
  mounted.current=true;let active=true;const ctrl=new AbortController();
  setStatus(null);setStatusError("");
  const timer=setTimeout(()=>ctrl.abort(),10000);
  fetch("/api/assistant/status",{signal:ctrl.signal,headers:{"Accept":"application/json"},cache:"no-store"})
   .then(async r=>{if(!r.ok)throw Error(`Assistant status HTTP ${r.status}. Restart both servers and check that the Phase 8.6 backend is installed.`);
    const d=await r.json();if(d.assistant_version!=="8.6")throw Error("Assistant backend version mismatch. Apply the complete Phase 8.6 fix and restart.");return d})
   .then(d=>{if(active&&!ctrl.signal.aborted)setStatus(d)})
   .catch(e=>{if(active)setStatusError(e.name==="AbortError"?"Assistant status timed out. Check the backend terminal.":e.message)})
   .finally(()=>clearTimeout(timer));
  return()=>{active=false;mounted.current=false;clearTimeout(timer);ctrl.abort();request.current?.abort()}
 },[statusAttempt]);
 useEffect(()=>{try{if(workspaceMode!=="demo")localStorage.setItem(storageKey,JSON.stringify(messages.slice(-60)))}catch{};if(history.current)history.current.scrollTop=history.current.scrollHeight},[messages,busy,draft,storageKey,workspaceMode]);
 async function send(text, retry=false){
  text=text.trim();if(!text||request.current||!status)return;
  const ctrl=new AbortController();request.current=ctrl;setBusy(true);setDraft("");setProgress("Preparing your request…");setError("");setCopied(-1);setInput("");
  const prior=retry?messages.slice(0,-1):messages;
  if(!retry)setMessages(v=>[...v,{sender:"user",text}].slice(-60));last.current=text;
  const context=prior.filter(m=>m.sender==="user"||m.mode==="verified"||m.mode==="ai").slice(-8).map(m=>({role:m.sender==="user"?"user":"assistant",content:(m.sender==="bot"?m.text.split("## Verified figures")[0]:m.text).slice(0,4000)})).filter(m=>m.content.trim());
  const timer=setTimeout(()=>ctrl.abort(),90000);
  try{
   const useAI=Boolean(share&&status.configured&&status.external_enabled&&workspaceMode!=="demo");
   const r=await fetch("/api/mistral",{method:"POST",headers:{"Content-Type":"application/json","Accept":"application/x-ndjson"},body:JSON.stringify({message:text,history:useAI?context:[],allow_external:useAI}),signal:ctrl.signal});
   let data;
   if(!r.ok){const e=await r.json().catch(()=>({}));throw Error(e.error||`Assistant request failed (HTTP ${r.status}).`)}
   if(r.headers.get("content-type")?.includes("application/x-ndjson")&&r.body){
    const reader=r.body.getReader(),decoder=new TextDecoder();let buffer="";
    const consume=line=>{if(!line.trim())return;const event=JSON.parse(line);
     if(event.type==="status"&&mounted.current)setProgress(event.text);
     // Unchecked provider deltas are intentionally not displayed.
     if(event.type==="final")data=event.result;
    };
    try{while(true){const {done,value}=await reader.read();if(done)break;buffer+=decoder.decode(value,{stream:true});let n;while((n=buffer.indexOf("\n"))>=0){consume(buffer.slice(0,n));buffer=buffer.slice(n+1)}if(buffer.length>100000)throw Error("Assistant response exceeded its limit.")}
     buffer+=decoder.decode();consume(buffer);
    }finally{reader.releaseLock()}
   }else{data=await r.json()}
   if(typeof data?.reply!=="string")throw Error("Assistant response was interrupted. Retry to get a complete answer.");
   if(mounted.current)setMessages(v=>[...v,{sender:"bot",text:cleanReply(data.reply),mode:data.mode,sources:data.sources,revision:data.revision}].slice(-60))
  }
  catch(e){if(mounted.current)setError(e.name==="AbortError"?"Request stopped or timed out. You can retry.":e.message)}
  finally{clearTimeout(timer);request.current=null;if(mounted.current){setBusy(false);setDraft("");setProgress("")}}
 }
 async function copy(text,i){try{await navigator.clipboard.writeText(text);setCopied(i)}catch{setCopied(-1)}}
 const isDemo=workspaceMode==="demo"||workspaceMode==="local-demo";
 const enabled=workspaceMode!=="demo"&&status?.configured&&status?.external_enabled;
 return <section className="ss-panel ss-chat ss-ai-workspace">
 <div className="ss-section-head"><div className="ss-actions"><div className="ss-brand-icon"><SparklesIcon/></div><div><h2>SmartSales AI</h2><p>Business intelligence · Conversational assistant</p></div></div><button className="ss-secondary" disabled={busy} onClick={()=>{if(window.confirm("Clear local conversation history?")){setMessages([]);setError("");last.current=null}}}><TrashIcon/> Clear chat</button></div>
 <div className="ss-ai-modebar"><div><ShieldCheckIcon/><span><strong>{status?(enabled&&share?"Conversational AI configured":"Local insights ready"):statusError?"Assistant connection unavailable":"Connecting to local assistant"}</strong><small>Read-only insights from saved business records</small></span></div><label><input type="checkbox" checked={Boolean(enabled&&share)} disabled={!enabled||busy} onChange={e=>setShare(e.target.checked)}/> Enable AI conversation</label></div>
 <p className="ss-ai-notice">{statusError?statusError:!status?"Checking assistant configuration…":workspaceMode==="demo"?"Public demo uses local insights to protect API usage.":!enabled?"Conversational AI is not configured or is disabled. Local insights still work.":share?`${isDemo?"Synthetic demo data only. ":""}Questions, recent messages and limited business summaries are sent to an external AI service.`:"Enable AI conversation to allow sending your questions, recent messages and limited business summaries to an external AI service."}</p>
 {statusError&&<button className="ss-secondary" onClick={()=>setStatusAttempt(v=>v+1)}>Reconnect assistant</button>}
 <div className="ss-chat-history" ref={history} aria-live="polite">
 {!messages.length&&<div className="ss-ai-welcome"><div className="ss-empty-icon"><SparklesIcon/></div><h3>What would you like to understand?</h3><p>Explore recorded sales, stock levels, demand forecasts and profit. Start with a verified insight below.</p></div>}
 {messages.map((m,i)=><article key={i} className={`ss-message ${m.sender}`}><div className="ss-ai-message-head"><small>{m.sender==="bot"?"SmartSales AI":"You"}</small>{m.sender==="bot"&&<button type="button" className="ss-ai-copy" onClick={()=>copy(m.text,i)} aria-label="Copy response"><ClipboardDocumentIcon/>{copied===i?"Copied":"Copy"}</button>}</div>{m.mode&&<span className={`ss-ai-badge ${m.mode}`}>{modes[m.mode]||"Assistant"}</span>}{m.sender==="bot"?<Reply text={m.text}/>:<p>{m.text}</p>}{m.sender==="bot"&&m.sources?.length>0&&<div className="ss-ai-sources"><strong>Data sources</strong>{m.sources.map((s,j)=><span key={j}>{s}</span>)}{Number.isInteger(m.revision)&&<small>Data revision {m.revision}</small>}</div>}</article>)}
 {busy&&<div className="ss-message bot" role="status">{draft?<><div className="ss-ai-message-head"><small>SmartSales AI</small></div>{isDemo&&<p><strong>Synthetic demo data — not actual store records.</strong></p>}<Reply text={draft}/><span className="ss-ai-pulse"/> Generating response…</>:<><span className="ss-ai-pulse"/> {progress||"Analyzing your request…"}</>}</div>}</div>
 {error&&<div role="alert" className="ss-alert">{error} {last.current&&<button className="ss-secondary" disabled={busy||!status} onClick={()=>send(last.current,true)}>Retry</button>}</div>}
 <div className="ss-ai-quick"><small>VERIFIED INSIGHTS</small><div className="ss-actions ss-suggestions">{suggestions.map(q=><button disabled={busy||!status} className="ss-secondary" onClick={()=>send(q)} key={q}>{q}</button>)}</div></div>
 <form className="ss-chat-form" onSubmit={e=>{e.preventDefault();send(input)}}><input aria-label="Message" placeholder="Ask SmartSales…" value={input} onChange={e=>setInput(e.target.value)} maxLength={4000}/>{busy?<button type="button" className="ss-secondary" onClick={()=>request.current?.abort()}>Stop</button>:<button disabled={!input.trim()||!status} className="ss-primary"><PaperAirplaneIcon/> Send</button>}</form>
 <p className="ss-muted">History stays in this browser (up to 60 messages). AI conversation uses up to eight recent messages when enabled. Recorded figures are inserted from saved records. AI commentary and recommendations still need your judgment. The assistant cannot modify your records.</p></section>
}
