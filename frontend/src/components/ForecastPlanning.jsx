import React, {useEffect, useRef, useState} from "react";
import {SparklesIcon, ArrowPathIcon, ShieldCheckIcon} from "@heroicons/react/24/outline";
import "./forecastPlanning.css";

const php = new Intl.NumberFormat("en-PH", {style:"currency",currency:"PHP",minimumFractionDigits:2,maximumFractionDigits:2});
export const formatPHP = value => value == null || !Number.isFinite(Number(value)) ? "Not available" : php.format(Number(value));
const percent = value => value == null ? "Not available" : `${value>0?"+":""}${Number(value).toFixed(2)}%`;

export default function ForecastPlanning({initial, available, readOnly, onReload}) {
  const [insight,setInsight]=useState(initial);
  const [busy,setBusy]=useState(false);
  const [notice,setNotice]=useState("");
  const [stale,setStale]=useState(false);
  const request=useRef(null);
  useEffect(()=>()=>request.current?.abort(),[]);
  if (!initial) return <section className="ss-planning"><h3>Planning insight</h3><p>Reload the forecasting page to retrieve planning guidance.</p></section>;
  const generate=async(refresh=false)=>{
    if(busy || stale || !available || readOnly) return;
    const controller=new AbortController();
    request.current=controller;
    setBusy(true);setNotice("");
    try {
      const response=await fetch("/api/forecast-planning",{method:"POST",headers:{"Content-Type":"application/json"},signal:controller.signal,
        body:JSON.stringify({revision:initial.revision,horizon:initial.horizon,allow_external:true,refresh})});
      if(response.status===409){setInsight(initial);setStale(true);setNotice("Saved records changed. Reload the forecast before requesting a new insight.");return;}
      if(!response.ok) throw new Error("Planning request failed");
      const data=await response.json();
      if(data.planning_version!=="8.7"||data.revision!==initial.revision||data.horizon!==initial.horizon||data.as_of_month!==initial.as_of_month||!Array.isArray(data.actions)) {
        setInsight(initial);setStale(true);setNotice("Forecast data changed. Reload to see the current planning insight.");return;
      }
      setInsight(data);
    }catch(e){if(e.name!=="AbortError"){setInsight(initial);setNotice("Could not retrieve AI guidance. Showing local forecast guidance.");}}
    finally{if(!controller.signal.aborted)setBusy(false);}
  };
  const point=initial.projections[0];
  const change=initial.next_change_percent;
  return <section className="ss-planning" aria-label="AI planning insight">
    <header className="ss-planning-header">
      <div className="ss-planning-title"><SparklesIcon aria-hidden="true"/><div><h3>AI planning insight</h3><small>Forecast-based business guidance</small></div></div>
      {available&&!readOnly&&point&&<button type="button" className="ss-secondary" disabled={busy||stale} onClick={()=>generate(insight.source==="ai")}>
        <ArrowPathIcon className={busy?"ss-plan-spin":""} aria-hidden="true"/>{busy?"Analyzing…":insight.source==="ai"?"Refresh insight":"Generate AI insight"}
      </button>}
    </header>
    <div className="ss-planning-metrics">
      <div><small>{point?`Projected revenue · ${point.period}`:"Projected revenue"}</small><strong>{formatPHP(point?.revenue_php)}</strong></div>
      <div><small>Change vs. last forecast-input month</small><strong className={change>0?"ss-plan-up":change<0?"ss-plan-down":""}>{percent(change)}</strong></div>
    </div>
    {initial.last_observed&&<p className="ss-planning-note">Comparison: {initial.last_observed.period} · {formatPHP(initial.last_observed.revenue_php)}. {initial.planning_status}.</p>}
    <h4>Sales outlook</h4><p>{initial.outlook}</p>
    {!!initial.low_stock_count&&<div className="ss-planning-watch"><strong>Inventory watchlist · {initial.low_stock_count} at or below threshold</strong>
      <ul>{initial.low_stock.map((item,i)=><li key={i}>{item.product}: {item.stock} on hand · threshold {item.threshold}</li>)}</ul>
      {initial.low_stock_count>initial.low_stock.length&&<small>Open Inventory for the full watchlist.</small>}
    </div>}
    <div role="status" aria-live="polite">{busy?"Analyzing saved forecasts and checking guidance…":""}</div>
    <h4>{insight.source==="ai"?"Suggested actions (AI guidance)":"Suggested actions (local guidance)"}</h4>
    <ul className="ss-planning-actions">{insight.actions.map((action,i)=><li key={i}>{action}</li>)}</ul>
    {(notice||insight.notice)&&<p role="status" className="ss-planning-note">{notice||insight.notice}</p>}
    {stale&&<button className="ss-secondary" type="button" onClick={onReload}>Reload forecast</button>}
    <div className="ss-planning-footer"><ShieldCheckIcon aria-hidden="true"/><div><strong>{insight.source==="ai"?(insight.cached?"AI guidance · cached":"AI guidance · verified forecast figures"):"Verified local forecast guidance"}</strong><small>Forecasts are estimates, not guaranteed sales or order quantities. Review actual sales, supplier lead times, incoming orders and safety stock.</small></div></div>
    {available&&!readOnly?<p className="ss-planning-note">Generating or refreshing sends selected sales projections and inventory summaries to the external AI service. No requests are sent automatically.</p>:<p className="ss-planning-note">External AI is unavailable in this workspace. Local guidance remains available.</p>}
  </section>;
}
