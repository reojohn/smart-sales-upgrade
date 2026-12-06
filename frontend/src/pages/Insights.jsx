import React,{useEffect,useState} from "react";
import {Link,useLocation} from "react-router-dom";
import {Bar} from "react-chartjs-2";
import "chart.js/auto";
import {ArrowPathIcon,DocumentArrowDownIcon,ChartBarIcon,CalendarDaysIcon,ChartPieIcon,DocumentChartBarIcon} from "@heroicons/react/24/outline";
import {money,number,kinds,scopeFor,reportSpec,saveCsv} from "../lib/reportData";
import "./insights.css";

const dateRange=(a,b)=>`${a||"All earlier dates"} — ${b||"All later dates"}`;
function useSnapshot(scope,range,horizon,refresh){
 const [state,setState]=useState({loading:true,data:null,error:""});
 useEffect(()=>{const ctrl=new AbortController();let active=true;
 setState({loading:true,data:null,error:""});
 const query=new URLSearchParams({scope,horizon:String(horizon)});
 if(scope==="business"){if(range.start)query.set("start",range.start);if(range.end)query.set("end",range.end);}
 fetch(`/api/analytics?${query}`,{signal:ctrl.signal,headers:{Accept:"application/json"},cache:"no-store"}).then(async r=>{if(r.status===404)throw Error("Reporting backend is missing. Apply the Phase 7.1 update to backend/app.py, then close both servers and restart Start System.bat.");const data=await r.json();if(!r.ok)throw Error(data.error||`Request failed (${r.status})`);if(data.scope!==scope||data.reporting_version!=="7.1")throw Error("Reporting backend version mismatch. Apply Phase 7.1 and restart both servers.");return data;}).then(data=>{if(active)setState({loading:false,data,error:""});}).catch(e=>{if(active)setState({loading:false,data:null,error:e.message});});
 return()=>{active=false;ctrl.abort()};
 },[scope,range.start,range.end,horizon,refresh]);
 return state;
}
function Empty({title,children}){return <div className="ss-empty p7-empty"><div><span className="ss-empty-icon">◎</span><strong>{title}</strong><p>{children}</p></div></div>}
function Kpis({items}){return <div className="p7-kpis">{items.map(([label,value,note])=><article className="ss-kpi p7-kpi" key={label}><div><span>{label}</span><ChartBarIcon/></div><strong>{value}</strong><small>{note}</small></article>)}</div>}
function Panel({title,subtitle,children}){return <section className="ss-panel p7-panel"><div className="p7-panel-head"><h2>{title}</h2>{subtitle&&<p>{subtitle}</p>}</div>{children}</section>}
function DataTable({headers,rows,empty="No matching records."}){return rows.length?<div className="p7-table"><table><thead><tr>{headers.map((h,i)=><th key={i}>{h}</th>)}</tr></thead><tbody>{rows.map((r,i)=><tr key={i}>{r.map((v,j)=><td key={j}>{v??"N/A"}</td>)}</tr>)}</tbody></table></div>:<Empty title="No records available">{empty}</Empty>}
function useTheme(){const [theme,setTheme]=useState(document.documentElement.dataset.theme);useEffect(()=>{const ob=new MutationObserver(()=>setTheme(document.documentElement.dataset.theme));ob.observe(document.documentElement,{attributes:true,attributeFilter:["data-theme"]});return()=>ob.disconnect()},[]);return theme}
function ChartPanel({labels,datasets,type="bar",currency=true,horizontal=false,description}){
 const theme=useTheme(),dark=theme!=="light",tick=dark?"#a6b5c8":"#52657a",grid=dark?"#26364a":"#d5e0e9";
 const Component=Bar;
 const fmt=v=>currency?money(v*100):number(v);
 const options={responsive:true,maintainAspectRatio:false,indexAxis:horizontal?"y":"x",animation:false,
  plugins:{legend:{display:datasets.length>1,labels:{color:tick,usePointStyle:true}},tooltip:{callbacks:{label:c=>`${c.dataset.label}: ${fmt(horizontal?c.parsed.x:c.parsed.y)}`}}},
  scales:{x:{...(horizontal?{beginAtZero:true}:{}),border:{display:false},grid:{display:horizontal,color:grid},ticks:{color:tick,maxTicksLimit:12,...(horizontal?{callback:fmt}:{})}},y:{...(!horizontal?{beginAtZero:true}:{}),border:{display:false},grid:{display:!horizontal,color:grid},ticks:{color:tick,...(!horizontal?{callback:fmt}:{})}}}};
 return <div className="p7-chart" role="img" aria-label={description}><Component data={{labels,datasets}} options={options}/></div>
}
const dataset=(label,data,color="#2dbbd4")=>({label,data,backgroundColor:color+"aa",borderColor:color,borderWidth:2,borderRadius:5,maxBarThickness:42,spanGaps:false,tension:.15,pointRadius:3});
function Business({d}){
 const s=d.summary,i=d.inventory;
 return <>
 <Kpis items={[["Recorded revenue",money(s.revenue_cents),"Filtered dated sales"],["Known-cost gross profit",money(s.profit_cents),`${s.unknown_cost_transactions} sales with unknown cost`],["Units sold",number(s.units),`${d.transaction_count} recorded transactions`],["Known-cost margin",s.margin_percent==null?"N/A":`${number(s.margin_percent)}%`,"Known-cost revenue only"]]}/>
 <div className="p7-grid">
 <Panel title="Revenue & gross profit" subtitle="Recorded months only; absent months are not zero.">{d.monthly.length?<ChartPanel labels={d.monthly.map(r=>r.month)} datasets={[dataset("Revenue",d.monthly.map(r=>r.revenue_cents/100)),dataset("Known-cost profit",d.monthly.map(r=>r.profit_cents==null?null:r.profit_cents/100),"#5dd6ae")]} description="Monthly revenue and known-cost gross profit"/>:<Empty title="Build your sales history">Record dated sales to unlock revenue and profit trends.</Empty>}</Panel>
 <Panel title="Category performance" subtitle="Top 8 categories by recorded revenue.">{d.categories.length?<ChartPanel horizontal labels={d.categories.slice(0,8).map(r=>r.name)} datasets={[dataset("Revenue",d.categories.slice(0,8).map(r=>r.revenue_cents/100))]} description="Category revenue ranking"/>:<Empty title="No category sales yet">Category rankings appear when transactions are recorded.</Empty>}</Panel>
 </div>
 <Panel title="Period comparisons" subtitle="Recorded revenue only. Missing comparison periods are unavailable; date filters may cover partial months."><DataTable headers={["Month","Revenue","MoM change","YoY change"]} rows={d.comparisons.map(r=>[r.month,money(r.revenue_cents),r.mom_percent==null?"N/A":`${number(r.mom_percent)}%`,r.yoy_percent==null?"N/A":`${number(r.yoy_percent)}%`])}/><h3 className="p7-subheading">Recorded annual totals (may be partial)</h3><DataTable headers={["Year","Revenue","Units","Known-cost profit"]} rows={d.annual.map(r=>[r.year,money(r.revenue_cents),number(r.units),money(r.profit_cents)])}/></Panel>
 <Panel title="Product performance" subtitle="Ranked by revenue in the applied date range, including archived products."><DataTable headers={["Product","Revenue","Units","Known-cost profit","Unknown-cost sales"]} rows={d.rankings.map(r=>[r.name+(r.archived?" (archived)":""),money(r.revenue_cents),number(r.units),money(r.profit_cents),r.unknown_cost_transactions])}/></Panel>
 <Panel title="Current inventory snapshot" subtitle="Current stock; independent of transaction date filters."><Kpis items={[["Active products",i.products,"Catalog"],["Stock units",number(i.units),"On hand"],["Low stock",i.low_stock,`${i.out_of_stock} out of stock`],["Known-cost stock value",i.unknown_cost_products===i.products&&i.products?"N/A":money(i.known_cost_value_cents),`${i.unknown_cost_products} products without costs`]]}/><div className="p7-links"><Link to="/inventory" className="ss-secondary">Manage inventory</Link><Link to="/entry" state={{mode:"sale"}} className="ss-primary">Record sale</Link></div></Panel>
 <Panel title="Data coverage" subtitle="How to interpret the figures">{d.notes.map(n=><p className="p7-note" key={n}>{n}</p>)}</Panel>
 </>;
}
function Reports({d,kind,setKind,busy,setBusy,setExportError}){
 const spec=d?reportSpec(kind,d):null;
 async function pdf(){if(!spec)return;setBusy(true);setExportError("");try{const {makePdf}=await import("../lib/reportPdf");makePdf(spec,d).save(`SmartSales-${d.synthetic?"DEMO-":""}${kind}-r${d.revision}.pdf`)}catch(e){setExportError(`PDF export failed: ${e.message}`)}finally{setBusy(false)}}
 return <>
 <div className="p7-report-grid">{kinds.map(([id,name,desc])=><button key={id} className={`p7-report-choice ${kind===id?"selected":""}`} aria-pressed={kind===id} onClick={()=>setKind(id)}><DocumentChartBarIcon/><strong>{name}</strong><small>{desc}</small><span>{kind===id?"Selected":"View report"}</span></button>)}</div>
 {spec&&<Panel title={spec.title} subtitle={`Report preview · revision ${d.revision} · saved data only`}><div className="p7-export-head"><p>PDF contains the summary, applicable chart, data coverage notes and all detail tables. CSV exports one selected detail table.</p><button className="ss-primary" onClick={pdf} disabled={busy}><DocumentArrowDownIcon/>{busy?"Generating…":"Download PDF"}</button></div><div className="p7-facts">{spec.facts.map(([name,value])=><div key={name}><span>{name}</span><strong>{value}</strong></div>)}</div>{spec.notes.map(n=><p className="p7-note" key={n}>{n}</p>)}{spec.tables.map((t,i)=><div className="p7-preview" key={t.title}><div className="p7-export-head"><h3>{t.title} <small>· {t.rows.length} rows</small></h3><button className="ss-secondary" onClick={()=>{try{setExportError("");saveCsv(t,`SmartSales-${d.synthetic?"DEMO-":""}${kind}-${i+1}-r${d.revision}.csv`)}catch(e){setExportError(`CSV export failed: ${e.message}`)}}}><DocumentArrowDownIcon/> CSV</button></div><DataTable headers={t.headers} rows={t.rows.slice(0,10)}/>{t.rows.length>10&&<p className="p7-note">Preview shows first 10 rows; downloads include all rows.</p>}</div>)}</Panel>}
 </>;
}
export default function Insights({view}){
 const location=useLocation();
 const [kind,setKind]=useState(()=>kinds.some(k=>k[0]===location.state?.kind)?location.state.kind:"summary");
 const scope=view==="reports"?scopeFor(kind):"business";
 const [draft,setDraft]=useState({start:"",end:""}),[range,setRange]=useState({start:"",end:""}),[horizon,setHorizon]=useState(1),[refresh,setRefresh]=useState(0),[busy,setBusy]=useState(false),[exportError,setExportError]=useState("");
 const {data,loading,error}=useSnapshot(scope,range,horizon,refresh);
 const d=data?.scope===scope && (scope!=="business"||((data.start||"")===range.start&&(data.end||"")===range.end)) && (scope!=="forecast"||data.horizon===horizon)?data:null;
 const heading=view==="analytics"?["Business analytics","Understand recorded revenue, product performance and stock health.",ChartPieIcon]:["Reports & exports","Build professional reports from a consistent saved-data snapshot.",DocumentChartBarIcon];
 const Icon=heading[2];
 return <div className="p7-root"><header className="p7-hero"><div><div className="ss-kicker">SMARTSALES / INTELLIGENCE</div><h1>{heading[0]}</h1><p>{heading[1]}</p></div><Icon/></header>
 <section className="ss-panel p7-controls"><div className="p7-filter-title"><CalendarDaysIcon/><div><strong>{scope==="business"?"Transaction date range":"Forecast scope"}</strong><small>{scope==="business"?dateRange(range.start,range.end):"All saved completed monthly history"}</small></div></div>
 {scope==="business"?<form onSubmit={e=>{e.preventDefault();setRange({...draft});setRefresh(r=>r+1)}} className="p7-filters"><label>From<input type="date" value={draft.start} max={draft.end||undefined} onChange={e=>setDraft(v=>({...v,start:e.target.value}))}/></label><label>To<input type="date" value={draft.end} min={draft.start||undefined} onChange={e=>setDraft(v=>({...v,end:e.target.value}))}/></label><button className="ss-primary" type="submit" disabled={loading||busy}>Apply</button><button className="ss-secondary" type="button" disabled={busy} onClick={()=>{setDraft({start:"",end:""});setRange({start:"",end:""});setRefresh(r=>r+1)}}>Reset</button></form>:scope==="forecast"?<label className="p7-horizon">Forecast horizon <select value={horizon} onChange={e=>setHorizon(Number(e.target.value))}>{[1,3,6].map(n=><option key={n} value={n}>{n} month{n>1?"s":""}</option>)}</select></label>:null}
 <button className="ss-secondary" disabled={loading||busy} onClick={()=>setRefresh(v=>v+1)}><ArrowPathIcon/> Refresh</button></section>
 {d&&!loading&&<div className="p7-revision">Saved snapshot · revision {d.revision} · {new Date(d.generated_at).toLocaleString()}</div>}
 {error&&<div className="ss-alert" role="alert">{error} <button className="ss-secondary" onClick={()=>setRefresh(v=>v+1)}>Retry</button></div>}
 {exportError&&<div className="ss-alert" role="alert">{exportError}</div>}
 {view==="reports"&&<Reports d={loading?null:d} kind={kind} setKind={v=>{setKind(v);setExportError("")}} busy={busy} setBusy={setBusy} setExportError={setExportError}/>}
 {loading&&<div className="ss-panel ss-loading-panel" role="status"><span className="ss-spinner"/><strong>Preparing saved data</strong><p>Loading the requested analytical snapshot…</p></div>}
 {!loading&&d&&view==="analytics"&&<Business d={d}/>}
 </div>
}
