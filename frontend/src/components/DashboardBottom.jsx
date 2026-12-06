import React, { useEffect, useRef, useState } from "react";
import Chart from "chart.js/auto";


function SalesChart({ months, sales, forecasts, type, large = false }) {
  const ref = useRef(null);
  const [theme,setTheme]=useState(()=>document.documentElement.dataset.theme);
  useEffect(()=>{const observer=new MutationObserver(()=>setTheme(document.documentElement.dataset.theme));observer.observe(document.documentElement,{attributes:true,attributeFilter:["data-theme"]});return()=>observer.disconnect()},[]);
  useEffect(() => {
    const future = type === "line" ? forecasts : [];
    const labels = [...months, ...future.map(p => p.period)];
    const datasets = [{
      label: "Actual sales (₱)", data: [...sales, ...future.map(() => null)],
      borderColor: "#2dbbd4", backgroundColor: type==="line" ? "rgba(45,187,212,.10)" : "rgba(45,187,212,.72)", borderWidth: 2,
      spanGaps: false, tension: .15, borderRadius: 5, pointRadius:3, fill:type==="line", maxBarThickness:42
    }];
    if (future.length) datasets.push({
      label: "Forecast (₱)", data: [...sales.map((v,i) => i === sales.length-1 ? v : null), ...future.map(p => p.value)],
      borderColor: "#e7ae55", backgroundColor: "#e7ae55", borderDash: [6,4], tension: .2, spanGaps: false
    });
    const chart = new Chart(ref.current, {type, data: {labels, datasets}, options:{
      responsive:true, maintainAspectRatio:false,
      plugins:{legend:{labels:{usePointStyle:true,boxWidth:8,boxHeight:8,padding:16,color:theme==="light"?"#334155":"#e2e8f0"}}},
      scales:{x:{border:{display:false},ticks:{color:theme==="light"?"#52657a":"#94a3b8"},grid:{display:false}},y:{beginAtZero:true,border:{display:false},ticks:{color:theme==="light"?"#52657a":"#94a3b8"},grid:{color:theme==="light"?"#dbe5ee":"#26364b"}}}
    }});
    return () => chart.destroy();
  }, [months,sales,forecasts,type,theme]);
  return <div className={large ? "ss-chart-large" : "ss-chart-body"}><canvas ref={ref}/></div>;
}

export default function DashboardBottom({months,sales,forecastInfo}) {
  const [modal,setModal] = useState(null);
  const forecasts = forecastInfo?.forecasts ?? [];
  return <>
    <div className="ss-chart-grid">
      {["line","bar"].map(type => <div key={type} className="ss-chart-card">
        <div className="ss-chart-heading"><div><h2>{type==="line"?"Revenue trend & forecast":"Monthly revenue"}</h2><p>{type==="line"?"Actuals and projected revenue":"Completed historical observations"}</p></div><button className="ss-chart-expand" onClick={()=>setModal(type)} aria-label={`Expand ${type==="line"?"revenue trend":"monthly revenue"}`}>↗</button></div>
        <SalesChart months={months} sales={sales} forecasts={forecasts} type={type}/>
      </div>)}
      <div className="ss-chart-card">
        <div className="ss-chart-heading"><div><h2>Planning readiness</h2><p>How to use your sales forecast</p></div></div>
        <div className="ss-empty ss-eval-empty"><div><span className="ss-empty-icon">◎</span>
          <strong>{forecastInfo?.prediction==null?"More history needed":forecastInfo.status==="provisional"?"Preliminary estimate":"Forecast available"}</strong>
          <p>{forecastInfo?.prediction==null?"Add completed monthly sales to start forecasting.":forecastInfo.status==="provisional"?"Add more consecutive monthly records before relying on this estimate.":"Use the projected sales alongside your recent sales and inventory levels."}</p>
        </div></div>
        <p className="text-xs text-slate-400 mt-4">Forecasts support planning; they are not guaranteed sales. Missing months are not zero sales.</p>
      </div>
    </div>
    {modal && <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70" onClick={()=>setModal(null)}>
      <div className="ss-panel ss-chart-modal w-11/12 md:w-3/4" onClick={e=>e.stopPropagation()}>
        <button className="ss-secondary float-right mb-2" onClick={()=>setModal(null)}>Close ×</button>
        <SalesChart months={months} sales={sales} forecasts={forecasts} type={modal} large/>
        <p className="text-sm text-slate-300">Gaps indicate missing records, not zero sales. Dashed amber points are predictions.</p>
      </div>
    </div>}
  </>;
}
