import React, { useEffect } from "react";
import { Link } from "react-router-dom";
import {
  ArrowUpRightIcon, ArrowRightIcon, ChartBarIcon, CubeIcon,
  ChartPieIcon, PresentationChartLineIcon, CpuChipIcon,
  DocumentChartBarIcon, CheckCircleIcon, ShieldCheckIcon,
  HomeIcon, ReceiptPercentIcon
} from "@heroicons/react/24/outline";
import "./landing.css";

const features = [
  {number:"01", title:"Sales forecasting", text:"Turn historical revenue into forward-looking estimates and compare upcoming periods.", icon:ChartBarIcon, path:"/dashboard"},
  {number:"02", title:"Inventory intelligence", text:"See available stock, track low-stock items and review product costs and prices.", icon:CubeIcon, path:"/inventory"},
  {number:"03", title:"Business analytics", text:"Understand recorded revenue, known-cost gross profit and category performance.", icon:ChartPieIcon, path:"/analytics"},
  {number:"04", title:"Product demand forecasts", text:"Compare monthly product demand with available inventory to support replenishment plans.", icon:PresentationChartLineIcon, path:"/product_predictions"},
  {number:"05", title:"Intelligent assistance", text:"Ask business questions and explore planning guidance grounded in available records.", icon:CpuChipIcon, path:"/chatbot"},
  {number:"06", title:"Reports & exports", text:"Turn sales, inventory and forecast information into useful PDF and CSV reports.", icon:DocumentChartBarIcon, path:"/reports"}
];

function Brand(){
  return <span className="sl-brand"><img src="/smartsales-brand.png" alt="" width="44" height="44"/><span><strong>Smart<span>Sales</span></strong><small>SALES INTELLIGENCE</small></span></span>;
}

function WorkspaceButton({children="Launch SmartSales", className=""}){
  return <Link className={`sl-button sl-primary ${className}`} to="/overview">{children}<ArrowUpRightIcon aria-hidden="true"/></Link>;
}

function DashboardPreview(){
  return <div className="sl-preview-wrap">
    <div className="sl-preview-glow" aria-hidden="true"/>
    <div className="sl-preview" role="img" aria-label="Illustrative SmartSales workspace preview with sample revenue, inventory, a rising line chart and planning guidance. Not live records.">
      <div className="sl-window"><span className="sl-window-dots"><i/><i/><i/></span><span>SMARTSALES / WORKSPACE</span><span className="sl-window-tag">PREVIEW</span></div>
      <div className="sl-preview-layout">
        <div className="sl-preview-rail" aria-hidden="true">
          <img src="/smartsales-brand.png" width="30" height="30" alt=""/>
          {[HomeIcon,ChartBarIcon,CubeIcon,ReceiptPercentIcon,ChartPieIcon,CpuChipIcon].map((Icon,i)=><span className={i===0?"active":""} key={i}><Icon/></span>)}
        </div>
        <div className="sl-preview-content">
          <div className="sl-preview-heading"><div><small>BUSINESS INTELLIGENCE</small><strong>Business snapshot</strong></div><span className="sl-preview-live"><i/> Sample</span></div>
          <div className="sl-preview-metrics">
            {[["Recorded revenue","₱520,846"],["Next forecast","₱15,984"],["Low stock","2 items"]].map(([label,value])=><div key={label}><small>{label}</small><strong>{value}</strong></div>)}
          </div>
          <div className="sl-preview-chart">
            <div className="sl-chart-head"><div><strong>Revenue outlook</strong><small>Illustrative trend</small></div><span>FORECAST <i/></span></div>
            <svg viewBox="0 0 480 175" aria-hidden="true">
              <defs><linearGradient id="sl-chart-fill" x1="0" x2="0" y1="0" y2="1"><stop stopColor="#38d5e9" stopOpacity=".23"/><stop offset="1" stopColor="#38d5e9" stopOpacity="0"/></linearGradient></defs>
              {[30,65,100,135,165].map(y=><path key={y} d={`M0 ${y} H480`} stroke="#a1afc3" opacity=".13"/>)}
              <path d="M0 146 L47 118 L91 129 L134 91 L178 105 L223 64 L268 84 L312 51 L355 66 L355 175 H0 Z" fill="url(#sl-chart-fill)"/>
              <path d="M0 146 L47 118 L91 129 L134 91 L178 105 L223 64 L268 84 L312 51 L355 66" stroke="#38d5e9" strokeWidth="3" fill="none" strokeLinejoin="round" strokeLinecap="round"/>
              <path d="M355 66 L397 36 L438 48 L480 13" stroke="#5dd6ae" strokeWidth="3" strokeDasharray="7 6" fill="none" strokeLinecap="round"/>
              <path d="M355 0 V175" stroke="#a1afc3" strokeDasharray="3 5" opacity=".3"/><circle cx="355" cy="66" r="4" fill="#38d5e9"/><circle cx="480" cy="13" r="4" fill="#5dd6ae"/>
            </svg>
            <div className="sl-chart-labels"><span>Historical</span><span>Projected</span></div>
          </div>
          <div className="sl-preview-insight"><span><CpuChipIcon/></span><div><strong>Planning insight</strong><small>Review demand and stock levels before ordering.</small></div><CheckCircleIcon/></div>
        </div>
      </div>
    </div>
    <p className="sl-preview-caption">Illustrative dashboard preview · Sample figures, not live records</p>
  </div>;
}

export default function LandingPage(){
  useEffect(()=>{if(!window.location.hash)window.scrollTo(0,0)},[]);
  return <div className="sl-page">
    <a className="sl-skip" href="#sl-main">Skip to content</a>
    <header className="sl-header">
      <div className="sl-container sl-nav">
        <Link to="/" aria-label="SmartSales home"><Brand/></Link>
        <nav aria-label="Landing page navigation"><a href="#sl-features">Features</a><a href="#sl-workflow">How it works</a><a href="#sl-demo">Demo</a></nav>
        <WorkspaceButton className="sl-nav-launch">Open workspace</WorkspaceButton>
      </div>
    </header>
    <main id="sl-main" tabIndex={-1}>
      <section className="sl-hero sl-container" aria-labelledby="sl-hero-title">
        <div className="sl-hero-copy">
          <div className="sl-eyebrow"><span className="sl-status-dot"/> SALES &amp; BUSINESS INTELLIGENCE</div>
          <h1 id="sl-hero-title">See further.<br/><span>Sell smarter.</span></h1>
          <p>Make better business decisions with sales forecasting, inventory intelligence and practical planning insights — all in one workspace.</p>
          <div className="sl-hero-actions"><WorkspaceButton/><a className="sl-button sl-secondary" href="#sl-features">Explore features <ArrowRightIcon aria-hidden="true"/></a></div>
          <div className="sl-hero-note"><ShieldCheckIcon aria-hidden="true"/><span>Explore a synthetic, read-only demo on the public site.</span></div>
        </div>
        <DashboardPreview/>
      </section>
      <section className="sl-strip" aria-label="SmartSales capabilities"><div className="sl-container sl-strip-grid">
        {[["Sales","Forecasting",ChartBarIcon],["Inventory","Intelligence",CubeIcon],["Business","Analytics",ChartPieIcon],["Decision","Support",CpuChipIcon]].map(([a,b,Icon])=><div key={a}><Icon aria-hidden="true"/><span>{a}<strong>{b}</strong></span></div>)}
      </div></section>
      <section id="sl-features" className="sl-section sl-container">
        <div className="sl-section-head"><div><span className="sl-kicker">THE SMARTSALES WORKSPACE</span><h2>Everything you need to<br className="sl-desktop-break"/> plan your next move.</h2></div><p>From recorded sales to forward-looking estimates, bring business information together in one place.</p></div>
        <div className="sl-feature-grid">
          {features.map(({number,title,text,icon:Icon,path})=><Link to={path} className="sl-feature" key={path}><div className="sl-feature-top"><span className="sl-feature-icon"><Icon aria-hidden="true"/></span><span className="sl-feature-number">/{number}</span></div><h3>{title}</h3><p>{text}</p><span className="sl-feature-link">Explore <ArrowUpRightIcon aria-hidden="true"/></span></Link>)}
        </div>
      </section>
      <section id="sl-workflow" className="sl-workflow sl-container sl-section">
        <div className="sl-workflow-panel">
          <div className="sl-workflow-intro"><span className="sl-kicker">FROM DATA TO DECISIONS</span><h2>Clarity at every step.</h2><p>SmartSales connects historical records with forecasting and guidance to support your next business decision.</p><WorkspaceButton>Explore workspace</WorkspaceButton></div>
          <div className="sl-steps">
            {[["01","Record & organize","Keep track of sales, stock and business activity.",ReceiptPercentIcon],["02","Analyze & forecast","Review revenue trends and estimated future demand.",ChartBarIcon],["03","Plan with confidence","Use stock alerts, reports and guidance to inform decisions.",CheckCircleIcon]].map(([n,title,text,Icon])=><div className="sl-step" key={n}><span className="sl-step-icon"><Icon aria-hidden="true"/></span><div><small>STEP {n}</small><h3>{title}</h3><p>{text}</p></div></div>)}
          </div>
        </div>
      </section>
      <section id="sl-demo" className="sl-demo sl-container sl-section">
        <div className="sl-demo-panel"><span className="sl-kicker">EXPLORE THE LIVE SYSTEM</span><h2>Your next decision<br/>starts with insight.</h2><p>Try SmartSales with synthetic business records on the public portfolio deployment. Forecasts are estimates, and external AI availability depends on workspace configuration.</p><WorkspaceButton/><small><ShieldCheckIcon aria-hidden="true"/> Public demo data is synthetic and read-only.</small></div>
      </section>
    </main>
    <footer className="sl-footer"><div className="sl-container sl-footer-inner"><Link to="/" aria-label="SmartSales home"><Brand/></Link><span>Sales intelligence &amp; forecasting</span><a href="https://github.com/reojohn/smart-sales-upgrade" target="_blank" rel="noreferrer">Source code <ArrowUpRightIcon aria-hidden="true"/></a></div></footer>
  </div>;
}
