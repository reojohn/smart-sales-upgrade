import {jsPDF} from "jspdf";
import {autoTable} from "jspdf-autotable";
export function makePdf(spec,d){
 const doc=new jsPDF({unit:"mm",format:"a4"});
 const width=210,margin=15;
 const text=v=>String(v??"N/A").replace(/₱/g,"PHP ").replace(/[–—]/g,"-").replace(/[‘’]/g,"'").replace(/[“”]/g,'"').normalize("NFKD").replace(/[\u0300-\u036f]/g,"").replace(/[^\x20-\x7e\n]/g,"?");
 let y=38;
 const ensure=h=>{if(y+h>277){doc.addPage();y=30;}};
 const heading=t=>{ensure(14);doc.setFont("helvetica","bold");doc.setFontSize(13);doc.setTextColor(15,35,52);doc.text(text(t),margin,y);y+=7;};
 const paragraph=t=>{doc.setFont("helvetica","normal");doc.setFontSize(10);doc.setTextColor(65,82,100);const lines=doc.splitTextToSize(text(t),180);for(const line of lines){ensure(5);doc.text(line,margin,y);y+=5;}y+=2;};
 doc.setProperties({title:`SmartSales - ${spec.title}`,author:"SmartSales",subject:"Saved business data and analytical results"});
 doc.setFont("helvetica","bold");doc.setFontSize(25);doc.setTextColor(15,35,52);doc.text(doc.splitTextToSize(text(spec.title),180),margin,y);y+=13;
 if(d.synthetic)paragraph("SYNTHETIC DEMO DATA - Not actual store records.");
 paragraph(`Data revision ${d.revision} | Generated ${d.generated_at.slice(0,19).replace("T"," ")} UTC`);
 paragraph(d.scope==="business"?`Transaction date range: ${d.start||"All earlier dates"} to ${d.end||"All later dates"}; current inventory is unfiltered.`:"Scope: saved forecasting history; no transaction date filter.");
 heading("Executive summary");
 autoTable(doc,{startY:y,head:[["Indicator","Value"]],body:spec.facts.map(r=>r.map(text)),margin:{top:29,bottom:20,left:margin,right:margin},theme:"striped",styles:{fontSize:10,cellPadding:3,overflow:"linebreak"},headStyles:{fillColor:[12,91,112]},columnStyles:{0:{cellWidth:80}}});y=doc.lastAutoTable.finalY+10;
 if(spec.chart?.values?.length){
   ensure(76);heading(spec.chart.title);const vals=spec.chart.values;const max=Math.max(1,...vals.map(v=>v[1]));const base=y+48;const bw=156/vals.length;
   doc.setDrawColor(215,226,235);for(let i=0;i<=4;i++){const py=base-i*12;doc.line(31,py,195,py);doc.setFontSize(7);doc.setTextColor(65,82,100);doc.text(String(Math.round(max*i/4)),29,py+1,{align:"right"});}
   vals.forEach(([label,val],i)=>{const h=48*val/max;doc.setFillColor(8,145,178);doc.rect(34+i*bw,base-h,Math.min(13,bw*.65),h,"F");doc.setFontSize(7);doc.setTextColor(65,82,100);doc.text(text(label),34+i*bw,base+3,{angle:45,align:"right"});});y=base+17;
 }
 heading("Data coverage & interpretation");spec.notes.forEach(paragraph);
 paragraph("PDF uses a standard Latin font; unsupported characters are shown as ?. CSV preserves original Unicode text.");
 for(const t of spec.tables){ensure(25);heading(t.title);if(!t.rows.length){paragraph("No records available for this section.");continue;}
 autoTable(doc,{startY:y,head:[t.headers.map(text)],body:t.rows.map(r=>r.map(text)),margin:{top:29,bottom:20,left:margin,right:margin},theme:"striped",styles:{fontSize:8,cellPadding:2.4,overflow:"linebreak",valign:"middle"},headStyles:{fillColor:[12,91,112],fontStyle:"bold"},alternateRowStyles:{fillColor:[242,247,250]},rowPageBreak:"avoid",showHead:"everyPage"});y=doc.lastAutoTable.finalY+10;}
 const pages=doc.getNumberOfPages();
 for(let i=1;i<=pages;i++){doc.setPage(i);doc.setFillColor(10,24,39);doc.rect(0,0,width,22,"F");doc.setTextColor(255,255,255);doc.setFont("helvetica","bold");doc.setFontSize(14);doc.text("SmartSales",margin,10);doc.setFont("helvetica","normal");doc.setFontSize(8);doc.setTextColor(125,224,239);doc.text(d.synthetic?"SYNTHETIC DEMO / NOT REAL STORE DATA":"BUSINESS INTELLIGENCE / REPORTS",margin,16);doc.setDrawColor(220,230,238);doc.line(margin,282,195,282);doc.setTextColor(65,82,100);doc.setFontSize(8);doc.text(`Saved data revision ${d.revision}`,margin,288);doc.text(`${i} / ${pages}`,195,288,{align:"right"});}
 return doc;
}
