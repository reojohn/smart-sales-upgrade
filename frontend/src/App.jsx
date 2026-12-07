import React, {Suspense, lazy, useEffect, useState} from "react";
import {BrowserRouter, Routes, Route, NavLink, Link, useLocation, Navigate} from "react-router-dom";
import {HomeIcon, ChartBarIcon, CubeIcon, ReceiptPercentIcon, ArrowsRightLeftIcon, CpuChipIcon, Cog6ToothIcon, PlusIcon, Bars3Icon, XMarkIcon, SunIcon, MoonIcon, ChevronDoubleLeftIcon, ChevronDoubleRightIcon, PresentationChartLineIcon, ChartPieIcon, DocumentChartBarIcon, ArrowLeftIcon} from "@heroicons/react/24/outline";
import "./index.css";
import "./workspace-navbar.css";
import LandingPage from "./pages/LandingPage";
const Entry=lazy(()=>import("./components/HomePage"));
const Dashboard=lazy(()=>import("./pages/Dashboard"));
const Products=lazy(()=>import("./pages/ProductPredictions"));
const Chat=lazy(()=>import("./pages/Chatbot"));
const Business=lazy(()=>import("./components/BusinessPanel"));
const Overview=lazy(()=>import("./pages/Overview"));
const Insights=lazy(()=>import("./pages/Insights"));
const links=[["Workspace",[
 ["/overview","Overview",HomeIcon],["/dashboard","Sales forecasting",ChartBarIcon],["/inventory","Inventory",CubeIcon],["/transactions","Transactions",ReceiptPercentIcon],["/movements","Stock movements",ArrowsRightLeftIcon]
]],["Intelligence",[
 ["/analytics","Business analytics",ChartPieIcon],["/product_predictions","Product forecasts",PresentationChartLineIcon],["/chatbot","AI assistant",CpuChipIcon],["/reports","Reports",DocumentChartBarIcon]
]],["Preferences",[["/settings","Settings",Cog6ToothIcon]]]];
function stored(key,fallback){try{return localStorage.getItem(key)||fallback}catch{return fallback}}
function Shell(){
 const loc=useLocation();
 const [workspace,setWorkspace]=useState(null),[workspaceError,setWorkspaceError]=useState(""),[attempt,setAttempt]=useState(0);
 useEffect(()=>{const ctrl=new AbortController();let active=true;
  const timer=setTimeout(()=>ctrl.abort(),12000);
  setWorkspace(null);setWorkspaceError("");
  fetch("/api/workspace",{cache:"no-store",signal:ctrl.signal,headers:{Accept:"application/json"}})
   .then(async r=>{if(!r.ok)throw Error(`Workspace HTTP ${r.status}`);const d=await r.json();if(d.phase_version!=="8.0"||!["local","local-demo","demo","owner"].includes(d.mode))throw Error("Phase 8 backend version mismatch.");return d})
   .then(d=>{if(active)setWorkspace(d)}).catch(e=>{if(active)setWorkspaceError(e.name==="AbortError"?"Workspace check timed out.":e.message)}).finally(()=>clearTimeout(timer));
  return()=>{active=false;clearTimeout(timer);ctrl.abort()};
 },[attempt]);
 const readOnly=workspace?.read_only===true;
 const [theme,setTheme]=useState(()=>stored("ss-theme","dark")==="light"?"light":"dark");
 const [compact,setCompact]=useState(()=>stored("ss-sidebar","expanded")==="compact");
 const [menu,setMenu]=useState(false);
 useEffect(()=>{document.documentElement.dataset.theme=theme;try{localStorage.setItem("ss-theme",theme)}catch{}},[theme]);
 useEffect(()=>{try{localStorage.setItem("ss-sidebar",compact?"compact":"expanded")}catch{}},[compact]);
 useEffect(()=>{setMenu(false);window.scrollTo(0,0)},[loc.pathname]);
 useEffect(()=>{const key=e=>{if(e.key==="Escape")setMenu(false)};window.addEventListener("keydown",key);return()=>window.removeEventListener("keydown",key)},[]);
 const current=links.flatMap(x=>x[1]).find(x=>x[0]===loc.pathname)?.[1]||"Data entry";
 const toggle=()=>setTheme(v=>v==="dark"?"light":"dark");
 const ThemeIcon=theme==="dark"?SunIcon:MoonIcon;
 return <div className={`ss-shell ${readOnly?"ss-readonly":""} ${compact?"ss-compact":""} ${menu?"ss-menu-open":""}`}>
  <a href="#main-content" className="ss-skip" onClick={e=>{e.preventDefault();document.getElementById("main-content")?.focus()}}>Skip to content</a>
  {menu&&<button className="ss-scrim" aria-label="Close navigation" onClick={()=>setMenu(false)}/>}
  <aside className="ss-sidebar" aria-label="Main navigation">
    <Link to="/" className="ss-brand" aria-label="SmartSales landing page"><img className="ss-brand-icon" src="/smartsales-brand.png" alt="" width={42} height={42} style={{display:"block",objectFit:"contain",background:"transparent",border:0}}/><span className="ss-brand-copy"><strong>Smart<span>Sales</span></strong><small>SALES INTELLIGENCE</small></span></Link>
    <div className="ss-nav-scroll">{links.map(([group,items])=><div className="ss-nav-group" key={group}><p>{group}</p>{items.map(([path,name,Icon])=><NavLink key={path} to={path} end={path==="/overview"} title={name} className={({isActive})=>`ss-nav-link ${isActive?"active":""}`}><Icon/><span>{name}</span></NavLink>)}</div>)}</div>
    <div className="ss-sidebar-bottom"><div className="ss-workspace"><span className="ss-dot"/><span>SmartSales workspace<small>{workspace?.synthetic?"Synthetic demo":"JSON storage"}</small></span></div><button className="ss-nav-link ss-collapse" title="Toggle sidebar" onClick={()=>setCompact(v=>!v)} aria-label="Toggle sidebar" aria-expanded={!compact}>{compact?<ChevronDoubleRightIcon/>:<ChevronDoubleLeftIcon/>}<span>Collapse sidebar</span></button></div>
  </aside>
  <div className="ss-main">
   <header className="ss-topbar"><div className="ss-top-left"><button className="ss-icon ss-mobile-menu" onClick={()=>setMenu(v=>!v)} aria-label={menu?"Close navigation":"Open navigation"} aria-expanded={menu}>{menu?<XMarkIcon/>:<Bars3Icon/>}</button><span className="ss-breadcrumb">Workspace <span>/</span> <strong>{current}</strong></span></div><div className="ss-actions"><Link to="/" className="ss-secondary ss-back-link" title="Back to landing page" aria-label="Back to landing page"><ArrowLeftIcon aria-hidden="true"/><span>Back to landing page</span></Link><button className="ss-icon" title={`Switch to ${theme==="dark"?"light":"dark"} mode`} aria-label="Toggle color theme" onClick={toggle}><ThemeIcon/></button>{!readOnly&&workspace&&<Link to="/entry" className="ss-primary"><PlusIcon/> <span>New entry</span></Link>}</div></header>
   <main id="main-content" className="ss-main-content" tabIndex={-1}>
    {workspace?.synthetic&&<div className="ss-demo-banner" role="status"><strong>{readOnly?"Public demo · Read-only":"Local demo · Editable"}</strong><span>Synthetic sample records — not your actual store data. {readOnly?"Explore forecasts, analytics and reports.":"Changes stay in the separate demo workspace."}</span></div>}
    {!workspace?<section className="ss-panel" role="status"><h2>{workspaceError?"Workspace unavailable":"Connecting to workspace…"}</h2><p>{workspaceError||"Verifying the correct backend and data mode."}</p>{workspaceError&&<button className="ss-secondary" onClick={()=>setAttempt(v=>v+1)}>Retry</button>}</section>:<Suspense fallback={<div className="ss-empty" role="status">Loading SmartSales…</div>}><Routes>
     <Route path="/overview" element={<Overview/>}/>
     <Route path="/entry" element={readOnly?<Navigate to="/overview" replace/>:<Entry key={loc.key}/>}/>
     <Route path="/dashboard" element={<><PageHead title="Sales forecasting" subtitle="Review historical revenue and plan ahead with sales forecasts."/><Dashboard readOnly={readOnly}/></>}/>
     <Route path="/inventory" element={<><PageHead title="Inventory" subtitle="Manage catalog details, prices and stock thresholds."/>{!readOnly&&<div className="ss-actions ss-page-actions"><Link className="ss-primary" to="/entry" state={{mode:"product-sales"}}>Add product</Link><Link className="ss-secondary" to="/entry" state={{mode:"restock"}}>Restock inventory</Link></div>}<Business key="inventory" view="inventory" readOnly={readOnly}/></>}/>
     <Route path="/transactions" element={<><PageHead title="Transactions" subtitle="Recorded sales, revenue and known-cost gross profit."/>{!readOnly&&<div className="ss-actions ss-page-actions"><Link className="ss-primary" to="/entry" state={{mode:"sale"}}>Record sale</Link></div>}<Business key="transactions" view="transactions"/></>}/>
     <Route path="/movements" element={<><PageHead title="Stock movements" subtitle="Audit recorded stock changes over time."/><Business key="movements" view="movements"/></>}/>
     <Route path="/product_predictions" element={<><PageHead title="Product forecasts" subtitle="Compare completed monthly units with projected demand."/><Products readOnly={readOnly}/></>}/>
     <Route path="/chatbot" element={<><PageHead title="AI assistant" subtitle="Ask questions about your sales and inventory."/><Chat key={workspace.mode} workspaceMode={workspace.mode}/></>}/>
     <Route path="/analytics" element={<Insights key="analytics" view="analytics"/>}/>
     <Route path="/model-performance" element={<Navigate to="/dashboard" replace/>}/>
     <Route path="/reports" element={<Insights key="reports" view="reports"/>}/>
     <Route path="/settings" element={<><PageHead title="Settings" subtitle="Personalize this browser’s workspace."/><div className="ss-settings-grid"><section className="ss-panel"><h2>Appearance</h2><p>Choose how your workspace looks on this device.</p><div className="ss-theme-grid">{["dark","light"].map(mode=><button key={mode} className={`ss-theme-option ${theme===mode?"selected":""}`} onClick={()=>setTheme(mode)} aria-pressed={theme===mode}><span className={`ss-theme-preview ${mode}`} aria-hidden="true"><i/><b><em/><em/><em/></b></span><strong>{mode==="dark"? "Midnight":"Daylight"}</strong><small>{theme===mode?"Active theme":"Select theme"}</small></button>)}</div></section><section className="ss-panel"><h2>Workspace preferences</h2><p>Manage navigation and local appearance.</p><div className="ss-list-row"><div><strong>Compact navigation</strong><small>Use an icon-only sidebar on desktop.</small></div><button className="ss-secondary" aria-pressed={compact} onClick={()=>setCompact(v=>!v)}>{compact?"On":"Off"}</button></div><div className="ss-list-row"><div><strong>Storage engine</strong><small>JSON · existing records remain unchanged.</small></div><span className="ss-tag">JSON</span></div></section></div></>}/>
     <Route path="*" element={<Navigate to="/overview" replace/>}/>
    </Routes></Suspense>}
    <footer className="ss-footer">SmartSales · Sales intelligence & forecasting <span>Workspace</span></footer>
   </main>
  </div>
 </div>
}
export function PageHead({title,subtitle}){return <div className="ss-page-head"><div className="ss-kicker">SMARTSALES / WORKSPACE</div><h1>{title}</h1><p>{subtitle}</p></div>}
function AppRoutes(){
 const {pathname}=useLocation();
 return pathname==="/" ? <LandingPage/> : <Shell/>;
}
export default function App(){return <BrowserRouter><AppRoutes/></BrowserRouter>}
