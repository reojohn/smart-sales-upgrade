import React, {useEffect,useState} from "react";
import {Link} from "react-router-dom";
import {CubeIcon,ReceiptPercentIcon,ArrowsRightLeftIcon,ArrowPathIcon,ArrowUpTrayIcon} from "@heroicons/react/24/outline";
const money = v => v == null ? "Unknown" : (v/100).toLocaleString("en-PH",{style:"currency",currency:"PHP"});
const field="bg-slate-700 border border-slate-600 rounded p-2 text-white min-w-0";
const button="ss-secondary";
async function api(url,options) {
  const res=await fetch(url,options);
  const data=await res.json();
  if(!res.ok) throw new Error(data.error || "Request failed");
  return data;
}
export default function BusinessPanel({onImport,view="all",readOnly=false}) {
  const [data,setData]=useState(null),[error,setError]=useState(""),[busy,setBusy]=useState(false);
  const [start,setStart]=useState(""),[end,setEnd]=useState(""),[search,setSearch]=useState(""),[category,setCategory]=useState("");
  const [onlyLow,setOnlyLow]=useState(false),[sort,setSort]=useState("name"),[edit,setEdit]=useState(null),[csv,setCsv]=useState("");
  const [message,setMessage]=useState("");
  async function load() {
    setBusy(true);setError("");
    try {const q=new URLSearchParams();if(start)q.set("start",start);if(end)q.set("end",end);
      setData(await api("/api/business?"+q.toString()));
    } catch(e){setError(e.message);} finally{setBusy(false);}
  }
  useEffect(()=>{load();},[]); // initially show all recorded transactions
  async function save(e) {
    e.preventDefault();setBusy(true);setError("");setMessage("");
    try {
      await api("/api/product-details",{method:"PUT",headers:{"Content-Type":"application/json"},body:JSON.stringify(edit)});
      setEdit(null);setMessage("Product details saved.");await load();
    } catch(e){setError(e.message);} finally{setBusy(false);}
  }
  async function importData(e) {
    e.preventDefault(); if(!window.confirm("Import these completed monthly revenue records? Existing manual periods will not be overwritten."))return;
    setBusy(true);setError("");setMessage("");
    try{const out=await api("/api/import-monthly",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({csv})});
      setCsv("");setMessage(`Imported ${out.imported} months.`);await load();if(onImport)onImport();
    }catch(e){setError(e.message);}finally{setBusy(false);}
  }
  const products=data?.products||[];
  const filtered=products.filter(r=>`${r.product} ${r.sku}`.toLowerCase().includes(search.toLowerCase())&&(!category||category===r.category)&&(!onlyLow||r.stock<=r.low_stock_threshold)).sort((a,b)=>sort==="stock"?a.stock-b.stock:a.product.localeCompare(b.product));
  const matches=r=>`${r.product} ${r.sku||""}`.toLowerCase().includes(search.toLowerCase())&&(!category||r.category===category);
  const low=products.filter(r=>r.stock<=r.low_stock_threshold).length;
  const empty=(Icon,title,description,action)=> <div className="ss-empty ss-business-empty"><div><span className="ss-empty-icon"><Icon/></span><strong>{title}</strong><p>{description}</p>{action}</div></div>;
  return <section className="ss-panel ss-business space-y-4">
    <div className="flex flex-wrap items-center justify-between gap-2"><div><h2 className="ss-card-title">{({inventory:"Product catalog",transactions:"Sales transactions",movements:"Stock movements",import:"Import historical revenue",all:"Business operations"})[view]}</h2><p className="text-sm text-slate-300">{({inventory:"Manage product pricing, availability and stock thresholds.",transactions:"Dated sales only. Legacy revenue totals are excluded.",movements:"A record of sales, restocks and inventory adjustments.",import:"Upload completed monthly revenue to improve forecast coverage.",all:"Manage recorded business activity."})[view]}</p></div><button disabled={busy} className={button} onClick={load}><ArrowPathIcon/>{busy?"Loading…":"Refresh"}</button></div>
    {["all","transactions","movements"].includes(view)&&<form className="ss-filterbar" onSubmit={e=>{e.preventDefault();load();}}>
      <label className="ss-filter-field">From <input className={field} type="date" value={start} onChange={e=>setStart(e.target.value)}/></label>
      <label className="ss-filter-field">To <input className={field} type="date" value={end} onChange={e=>setEnd(e.target.value)}/></label>
      <button disabled={busy} className={button}>Apply dates</button>
    </form>}
    {error&&<p role="alert" className="text-red-300">{error}</p>}
    {message&&<p role="status" className="text-green-300">{message}</p>}
    {busy&&!data&&<div role="status" className="ss-empty">Loading workspace…</div>}{data&&<>
      {["all","transactions"].includes(view)&&<><div className="ss-metric-grid">
        {[[ "Recorded revenue",money(data.revenue_cents)],["Units sold",data.units],["Known-cost gross profit",money(data.profit_cents)],["Known-cost margin",data.margin_percent==null?"N/A":data.margin_percent+"%"]].map(([label,value])=><div key={label} className="ss-mini-kpi"><p className="text-xs text-slate-400">{label}</p><p className="text-lg font-semibold">{value}</p></div>)}
      </div>
      <p className="text-xs text-slate-300">{data.unknown_cost_transactions} transaction(s) have unknown cost and are excluded from profit/margin. Totals reflect the applied date range, not catalog filters. Historical legacy totals are excluded.</p></>}
      {["all","inventory"].includes(view)&&<><div className="ss-metric-grid ss-catalog-metrics">{[["Active products",products.length],["Units in stock",products.reduce((sum,r)=>sum+Number(r.stock||0),0)],["Low stock",low],["Priced products",products.filter(r=>r.unit_price_cents!=null).length]].map(([label,value])=><div className="ss-mini-kpi" key={label}><p>{label}</p><strong>{value}</strong></div>)}</div>
      <div className="ss-filterbar"><input aria-label="Search products" className={field} placeholder="Search name or SKU" value={search} onChange={e=>setSearch(e.target.value)}/><select aria-label="Product category" className={field} value={category} onChange={e=>setCategory(e.target.value)}><option value="">All categories</option>{[...new Set(products.map(r=>r.category))].sort().map(v=><option key={v}>{v}</option>)}</select><select aria-label="Sort products" className={field} value={sort} onChange={e=>setSort(e.target.value)}><option value="name">Name A–Z</option><option value="stock">Lowest stock</option></select><label className="self-center"><input type="checkbox" checked={onlyLow} onChange={e=>setOnlyLow(e.target.checked)}/> Low stock only</label></div>
      <div className="ss-table-scroll"><table className="w-full text-sm text-left"><thead className="bg-slate-700 sticky top-0"><tr>{["Product / SKU","Category","Stock","Unit cost","Selling price","Action"].map(x=><th key={x} className="p-2">{x}</th>)}</tr></thead><tbody>{filtered.map(r=><tr key={r.id} className="border-b border-slate-700"><td className="p-2"><div className="ss-product-cell"><span className="ss-product-avatar">{r.product.slice(0,2).toUpperCase()}</span><div><strong>{r.product}</strong><small className="ss-sku" title={r.sku}>{r.sku}</small></div></div></td><td>{r.category}</td><td><span className={`ss-tag ${r.stock<=r.low_stock_threshold?"warn":"good"}`}>{r.stock} units</span></td><td>{money(r.unit_cost_cents)}</td><td>{money(r.unit_price_cents)}</td><td><button type="button" className={button} disabled={readOnly} onClick={()=>setEdit({id:r.id,sku:r.sku,category:r.category,unit_cost:r.unit_cost_cents==null?"":String(r.unit_cost_cents/100),unit_price:r.unit_price_cents==null?"":String(r.unit_price_cents/100),low_stock_threshold:r.low_stock_threshold})}>Edit</button></td></tr>)}</tbody></table>{!filtered.length&&empty(CubeIcon,"No matching products","Try changing the filters or add a new product.",<Link className="ss-secondary" to="/entry" state={{mode:"product-sales"}}>Add product</Link>)}</div>
      {edit&&<form className="bg-slate-900 p-3 rounded space-y-2" onSubmit={save}><h4 className="font-semibold">Edit product details</h4><div className="grid grid-cols-1 sm:grid-cols-2 gap-2">{[["sku","SKU","text"],["category","Category","text"],["unit_cost","Unit cost (blank = unknown)","number"],["unit_price","Selling price (blank = unknown)","number"],["low_stock_threshold","Low stock threshold","number"]].map(([key,label,type])=><label key={key} className="text-sm flex flex-col">{label}<input className={field} type={type} min={type==="number"?0:undefined} step={key==="low_stock_threshold"?1:"0.01"} required={["sku","category","low_stock_threshold"].includes(key)} value={edit[key]} onChange={e=>setEdit({...edit,[key]:e.target.value})}/></label>)}</div><div className="flex gap-2"><button className={button} disabled={busy}>Save details</button><button type="button" className="px-3 py-2" onClick={()=>setEdit(null)}>Cancel</button></div></form>}
      </>}
      {["all","transactions"].includes(view)&&<><h3 className="font-semibold">Sales transaction history</h3>
      <div className="ss-table-scroll"><table className="w-full text-sm text-left"><thead className="bg-slate-700 sticky top-0"><tr>{["Date","Product","Units","Revenue","Gross profit"].map(x=><th className="p-2" key={x}>{x}</th>)}</tr></thead><tbody>{data.transactions.filter(matches).map(r=><tr className="border-b border-slate-700" key={r.id}><td className="p-2">{r.date}</td><td>{r.product}</td><td>{r.quantity}</td><td>{money(r.revenue_cents)}</td><td>{money(r.profit_cents)}</td></tr>)}</tbody></table>{!data.transactions.filter(matches).length&&empty(ReceiptPercentIcon,"No transactions in this range","Record a sale or choose another date range.",<Link className="ss-secondary" to="/entry" state={{mode:"sale"}}>Record sale</Link>)}</div>
      </>}
      {["all","movements"].includes(view)&&<><h3 className="font-semibold">Inventory movements</h3>
      <div className="ss-table-scroll"><table className="w-full text-sm text-left"><thead className="bg-slate-700 sticky top-0"><tr>{["Date","Product","Type","Change","Stock before → after"].map(x=><th className="p-2" key={x}>{x}</th>)}</tr></thead><tbody>{data.movements.filter(r=>r.product.toLowerCase().includes(search.toLowerCase())).map(r=><tr className="border-b border-slate-700" key={r.id}><td className="p-2">{r.date}</td><td>{r.product}</td><td>{r.kind}</td><td>{r.quantity>0?"+":""}{r.quantity}</td><td>{r.before} → {r.after}</td></tr>)}</tbody></table>{!data.movements.length&&empty(ArrowsRightLeftIcon,"No stock movements yet","Sales and restocks will appear here as they are recorded.",<Link className="ss-secondary" to="/entry" state={{mode:"restock"}}>Restock inventory</Link>)}</div>
      </>}
      {["all","import"].includes(view)&&<details className="ss-disclosure" open={view==="import"}><summary className="cursor-pointer font-semibold">Import monthly revenue CSV</summary><form className="ss-import-form space-y-2 mt-2" onSubmit={importData}><p className="text-sm">Use headers month,sales with unique completed YYYY-MM periods and nonnegative whole-peso totals. Existing manual months are never overwritten.</p><input type="file" accept=".csv,text/csv" onChange={async e=>{const f=e.target.files?.[0];if(f){if(f.size>500000){setError("File too large.");return;}setCsv(await f.text());}}}/><textarea className={field+" w-full"} rows={5} value={csv} onChange={e=>setCsv(e.target.value)} placeholder={"month,sales\n2025-01,12000"} required/><button disabled={busy} className={button}>Validate and import</button></form></details>}
    </>}
  </section>;
}
