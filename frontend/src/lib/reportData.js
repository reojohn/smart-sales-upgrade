export const money = n => n == null ? "N/A" : new Intl.NumberFormat("en-PH",{style:"currency",currency:"PHP"}).format(n/100);
export const number = n => n == null ? "N/A" : Number(n).toLocaleString("en-PH",{maximumFractionDigits:4});
const php = n => n == null ? "N/A" : (n/100).toFixed(2);
export const kinds = [
 ["sales","Sales performance","Monthly revenue, quantities and product rankings","business"],
 ["forecast","Revenue forecasting","Historical observations and future predictions","forecast"],
 ["inventory","Inventory management","Current stock, prices and stock thresholds","business"],
 ["transactions","Transaction history","Detailed dated sales and known-cost profit","business"],
 ["summary","Business summary","Financial indicators, product and inventory overview","business"],
 ["product","Product demand forecasts","Projected units and stock planning","product"]
];
export function scopeFor(kind){return kinds.find(k=>k[0]===kind)?.[3]||"business";}
const table=(title,headers,rows)=>({title,headers,rows});
const monthly=d=>table("Monthly recorded sales",["Month","Revenue (PHP)","Units","Transactions","Known-cost profit (PHP)","Unknown-cost sales"],d.monthly.map(r=>[r.month,php(r.revenue_cents),r.units,r.transactions,php(r.profit_cents),r.unknown_cost_transactions]));
const comparisons=d=>table("Recorded monthly comparisons",["Month","Revenue (PHP)","MoM (%)","YoY (%)"],d.comparisons.map(r=>[r.month,php(r.revenue_cents),r.mom_percent??"N/A",r.yoy_percent??"N/A"]));
const annual=d=>table("Recorded annual totals (may be partial)",["Year","Revenue (PHP)","Units","Known-cost profit (PHP)"],d.annual.map(r=>[r.year,php(r.revenue_cents),r.units,php(r.profit_cents)]));
const ranks=d=>table("Product performance by revenue",["Product","Status","Revenue (PHP)","Units","Known-cost profit (PHP)"],d.rankings.map(r=>[r.name,r.archived?"Archived":"Active",php(r.revenue_cents),r.units,php(r.profit_cents)]));
const cats=d=>table("Category performance",["Category","Revenue (PHP)","Units","Known-cost profit (PHP)"],d.categories.map(r=>[r.name,php(r.revenue_cents),r.units,php(r.profit_cents)]));
const inv=d=>table("Current inventory",["Product","SKU","Category","Stock","Threshold","Cost (PHP)","Price (PHP)"],d.products.map(r=>[r.product,r.sku,r.category,r.stock,r.low_stock_threshold,php(r.unit_cost_cents),php(r.unit_price_cents)]));
const tx=d=>table("Dated transactions",["Date","Product","SKU","Units","Unit price (PHP)","Revenue (PHP)","Profit (PHP)"],d.transactions.map(r=>[r.date,r.product,r.sku||"",r.quantity,php(r.unit_price_cents),php(r.revenue_cents),php(r.profit_cents)]));
const moves=d=>table("Recorded stock movements",["Date","Product","Type","Change","Before","After"],d.movements.map(r=>[r.date,r.product,r.kind,r.quantity,r.before,r.after]));
const forecasts=f=>table("Forecast by period",["Period","Projected revenue (PHP)"],f.forecasts.map(r=>[r.period,r.value]));
const history=f=>table("Historical monthly observations",["Period","Revenue (PHP)"],f.history.months.map((m,i)=>[m,f.history.sales[i]??"Missing"]));
export function reportSpec(kind,d){
 const title=kinds.find(k=>k[0]===kind)?.[1]||"Business summary";
 let facts=[],tables=[],notes=[],chart=null;
 if(d.scope==="business"){
   const s=d.summary,i=d.inventory;
   const finances=[["Recorded revenue",`PHP ${php(s.revenue_cents)}`],["Units sold",s.units],["Transactions",d.transaction_count],["Known-cost gross profit",s.profit_cents==null?"N/A":`PHP ${php(s.profit_cents)}`],["Known-cost margin",s.margin_percent==null?"N/A":`${s.margin_percent}%`],["Unknown-cost transactions",s.unknown_cost_transactions]];
   const stock=[["Active products",i.products],["Units in stock",i.units],["Low stock",i.low_stock],["Out of stock",i.out_of_stock],["Known-cost stock value",i.products>0&&i.unknown_cost_products===i.products?"N/A":`PHP ${php(i.known_cost_value_cents)}`],["Products with unknown cost",i.unknown_cost_products]];
   facts=kind==="inventory"?stock:kind==="summary"?[...finances,...stock]:finances;
   notes=d.notes;
   tables=kind==="inventory"?[inv(d),moves(d)]:kind==="transactions"?[tx(d)]:kind==="summary"?[monthly(d),comparisons(d),annual(d),ranks(d),cats(d),inv(d)]:[monthly(d),comparisons(d),annual(d),ranks(d),cats(d)];
   if(kind==="inventory"&&d.products.length)chart={title:"Current stock units (top 8)",values:d.products.slice().sort((a,b)=>b.stock-a.stock).slice(0,8).map(r=>[r.product.slice(0,20),r.stock])};
   if(kind!=="inventory"&&d.monthly.length)chart={title:"Recorded monthly revenue (PHP)",values:d.monthly.slice(-12).map(r=>[r.month,r.revenue_cents/100])};
 }else if(d.scope==="forecast"){
   const f=d.forecast;
   const readiness=f.prediction==null?"Not available":f.status==="provisional"?"Preliminary estimate":"Historical estimate";
   facts=[["Forecast status",readiness],["Next period",f.next_period||"N/A"],["Next forecast",f.prediction==null?"N/A":`PHP ${f.prediction}`],["Recorded months",f.observations],["Missing periods",f.missing_periods]];
   notes=["Forecasts are planning estimates, not guarantees. "+(f.status==="provisional"?"More consecutive monthly records are needed to assess reliability.":f.prediction==null?"Add more completed monthly sales records.":"Review recent sales and business conditions before ordering stock."),"Forecast dates follow the latest recorded period; they need not be the current calendar month. Missing periods are not zero sales. Date filters do not apply to this report."];
   tables=[forecasts(f),history(f)];
   if(f.forecasts.length)chart={title:"Projected revenue (PHP)",values:f.forecasts.map(r=>[r.period,r.value])};
 }else{
   const rows=d.product_forecasts;
   facts=[["Products",rows.length],["Forecasts available",rows.filter(r=>r.forecast!=null).length],["Unavailable",rows.filter(r=>r.forecast==null).length]];
   notes=["Demand is measured in units, not revenue. Forecast periods can differ by product. Missing histories are not zero demand. Date filters do not apply."];
   tables=[table("Product demand",["Product","Last units","Forecast units","Period","Trend","Current stock"],rows.map(r=>[r.product,r.last_demand??"N/A",r.forecast??"N/A",r.forecast_period??"N/A",r.trend,r.stock]))];
 }
 if(d.synthetic){
   notes=["SYNTHETIC DEMO DATA — not actual store records.",...notes];
   tables=tables.map(t=>({...t,synthetic:true}));
 }
 return {title,facts,tables,notes,chart};
}
function csvCell(v){
 let s=String(v??"");
 // Protect spreadsheet users from user-controlled formula text. Preserve actual numeric values.
 // eslint-disable-next-line no-control-regex -- deliberate spreadsheet formula-injection protection
 if(typeof v==="string"&&/^[\s\u0000-\u001f]*[=+@-]/.test(s)&&!/^-\d+(\.\d+)?$/.test(s))s="'"+s;
 if(typeof v==="string"&&/^[\t\r\n]/.test(s))s="'"+s;
 return '"'+s.replace(/"/g,'""')+'"';
}
export function csvText(t){return "\ufeff"+[t.headers,...t.rows].map((r,i)=>(t.synthetic?[i===0?"Data type":"SYNTHETIC DEMO",...r]:r).map(csvCell).join(",")).join("\r\n");}
export function saveCsv(t,name){const u=URL.createObjectURL(new Blob([csvText(t)],{type:"text/csv;charset=utf-8;"}));const a=document.createElement("a");a.href=u;a.download=name;document.body.appendChild(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(u),1000);}
