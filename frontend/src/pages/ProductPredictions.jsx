// src/pages/ProductPredictions.jsx
import React, { useEffect, useState } from "react"; // Import React and hooks
import { Link, useLocation, useNavigate } from "react-router-dom"; // Import React Router hooks for navigation and location
import { Line, Bar, Doughnut } from "react-chartjs-2"; // Import chart components from react-chartjs-2
import {
  Chart as ChartJS,
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  BarElement,
  ArcElement,
  Tooltip,
  Legend,
} from "chart.js"; // Import Chart.js modules for rendering different charts

import {
  HomeIcon,
  ChartBarIcon,
  CpuChipIcon,
  CubeIcon,
  ArrowTrendingUpIcon,
  ArrowTrendingDownIcon,
  ChartPieIcon,
  PresentationChartLineIcon,
  TrophyIcon,
  TrashIcon,
  Bars3Icon,
  XMarkIcon,
} from "@heroicons/react/24/outline"; // Import Heroicons for UI icons

import jsPDF from "jspdf"; // Import jsPDF library to generate PDFs
import "jspdf-autotable"; // Import autotable plugin to create tables in PDFs
import { useMemo } from "react";

// Register Chart.js components globally
ChartJS.register(
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  BarElement,
  ArcElement,
  Tooltip,
  Legend
);

function DemandEntry({product,onSaved,readOnly=false}) {
  const [month,setMonth]=useState("");
  const [units,setUnits]=useState("");
  const [message,setMessage]=useState("");
  const [busy,setBusy]=useState(false);
  async function save(e) {
    e.preventDefault();
    const replace=product.demand_history?.some(r=>r.month===month)||false;
    if(replace && !window.confirm(`Replace recorded units for ${month}?`)) return;
    setBusy(true); setMessage("");
    try {
      const res=await fetch("/api/product-demand",{method:"PUT",headers:{"Content-Type":"application/json"},
        body:JSON.stringify({id:product.id,month,units:Number(units),replace})});
      const data=await res.json();
      if(!res.ok) throw new Error(data.error||"Could not save demand.");
      setMonth("");setUnits("");await onSaved();setMessage("Monthly units saved.");
    } catch(e) {setMessage(e.message);} finally {setBusy(false);}
  }
  return <form onSubmit={save} className="p-3 bg-slate-800 rounded-lg space-y-2">
    <h4 className="font-semibold">Monthly demand history</h4><p className="text-xs text-slate-300">SKU: {product.sku} · {product.category}. Edit catalog details in Inventory.</p>
    <p className="text-xs text-slate-300">Enter actual units sold for a completed month, not revenue or stock. Missing months are unknown.</p>
    <div className="flex gap-2 flex-wrap">
      <label>Month <input disabled={readOnly} required type="month" value={month} onChange={e=>setMonth(e.target.value)} className="bg-slate-700 rounded p-1"/></label>
      <label>Units <input disabled={readOnly} required type="number" min="0" step="1" value={units} onChange={e=>setUnits(e.target.value)} className="bg-slate-700 rounded p-1 w-24"/></label>
      <button disabled={busy||readOnly} className="bg-cyan-700 rounded px-3 py-1">{busy?"Saving…":"Save month"}</button>
    </div>
    <p role="status" className="text-sm">{message}</p>
    {product.transaction_demand_history?.length>0 && <details><summary>Transaction-derived months (recorded units only)</summary>{product.transaction_demand_history.map(r=><p key={r.month}>{r.month}: {r.units} units</p>)}</details>}
    <p className="text-xs text-slate-300">Manual totals override overlapping transaction months. Current month is excluded from forecasts.</p>
    {product.demand_history?.length>0 && <details><summary>Recorded months ({product.demand_history.length})</summary><div className="max-h-32 overflow-auto">{product.demand_history.map(r=><div key={r.month}>{r.month}: {r.units} units</div>)}</div></details>}
  </form>;
}

const ProductPredictions = ({readOnly=false}) => {
  const [theme,setTheme]=useState(()=>document.documentElement.dataset.theme);
  useEffect(()=>{const obs=new MutationObserver(()=>setTheme(document.documentElement.dataset.theme));obs.observe(document.documentElement,{attributes:true,attributeFilter:["data-theme"]});return()=>obs.disconnect()},[]);
  const navigate = useNavigate(); // Hook to programmatically navigate to other routes
  const location = useLocation(); // Hook to access current location and state
  const [isOpen, setIsOpen] = useState(false); // State to toggle sidebar or menu
  const [productToDelete, setProductToDelete] = useState(null); // Store product selected for deletion
  const [showDeleteModal, setShowDeleteModal] = useState(false); // Toggle delete confirmation modal visibility
  const [deletedMessage, setDeletedMessage] = useState(""); // Message displayed after a product is deleted
  const [predictions, setPredictions] = useState([]); // Store list of product predictions from API
  const [salesData, setSalesData] = useState({ months: [], sales: [] }); // Chart data: months and sales values
  const [loading, setLoading] = useState(true); // Loading state while fetching data
  const [error, setError] = useState(""); // Store error messages for display
  const [highlightProduct, setHighlightProduct] = useState(""); // Store the product to highlight if passed from navigation
  const [showModal, setShowModal] = useState(false); // Toggle chart modal visibility
  const [modalChartType, setModalChartType] = useState(""); // Store type of chart to show in modal
  const [selectedProduct, setSelectedProduct] = useState(null); // Store selected product for detailed view
  const [searchTerm, setSearchTerm] = useState(""); // Search input value for filtering products
  const [sortConfig, setSortConfig] = useState({ key: "", direction: "" }); // Sort configuration for product table





// Filter by search term and sort by selected key/direction
// Always at the top level of your component
const sortedAndFiltered = useMemo(() => {
  return predictions
    .filter((p) =>
      `${p.product} ${p.sku || ""} ${p.category || ""}`.toLowerCase().includes(searchTerm.toLowerCase())
    )
    .sort((a, b) => {
      if (!sortConfig.key) return 0;
      const dir = sortConfig.direction === "asc" ? 1 : -1;

      if (["forecast", "last_demand", "stock"].includes(sortConfig.key)) {
        const av=a[sortConfig.key], bv=b[sortConfig.key]; if(av==null || bv==null) return av==null?(bv==null?0:1):-1; return (av-bv)*dir;
      }

      if (sortConfig.key === "trend") {
        return a.trend.localeCompare(b.trend) * dir;
      }

      if (sortConfig.key === "product") return a.product.localeCompare(b.product) * dir;
      return 0;
    });
}, [predictions, searchTerm, sortConfig]);

// Then you can safely have early returns




const fetchPredictions = async () => {
  try {
    const resPred = await fetch("/api/products-dashboard");
    if (!resPred.ok) throw new Error("Failed to fetch predictions");

    const prodJson = await resPred.json();
    setPredictions(prodJson.predictions || []); // update state with latest data
  } catch (err) {
    console.error("Failed to fetch predictions:", err);
    setError("Unable to load product predictions.");
  }
};





  // Descriptions for each chart type to show in modal or tooltip
  const chartExplanations = {
    line: "Historical revenue and selected next-period forecast. Missing months are not zero sales.",
    bar: "Compares last recorded monthly units and next-period forecasts. Forecast periods may differ.",
    doughnut: "Top available unit forecasts for the latest forecast period only.",
  };
useEffect(() => {
  // Check if a product should be highlighted based on navigation state
  if (location.state?.highlightProduct) {
    setHighlightProduct(location.state.highlightProduct);
  }

  // Async function to fetch sales and product predictions
  const fetchData = async () => {
    try {
      setLoading(true); // Start loading state
      setError(""); // Reset previous errors

      // Fetch sales data from dashboard API
      const resSales = await fetch("/api/dashboard");
      if (!resSales.ok) {
        // Throw error if API response is not OK
        throw new Error(`Dashboard API failed with status ${resSales.status}`);
      }
      const salesJson = await resSales.json(); // Parse JSON safely
      // Update sales chart data with months and sales, adding next month's prediction
      setSalesData({
        months: salesJson.forecast.history.months,
        sales: salesJson.forecast.history.sales,
        forecasts: salesJson.forecast.forecasts,
      });

      await fetchPredictions();
      

    } catch (err) {
      console.error("Error fetching product predictions:", err); // Log any errors
      setError("Failed to load product predictions. Please check console logs."); // Display error message
    } finally {
      setLoading(false); // Stop loading state
    }
  };

  fetchData(); // Call the async function to fetch data
}, [location.state]); // Re-run effect if the location state changes

// Loading state UI
if (loading)
  return (
    <div className="ss-panel ss-loading-panel" role="status"><span className="ss-spinner"/><strong>Loading workspace</strong><p>Retrieving saved data and forecasts…</p><div className="ss-loading-bars"><i/><i/><i/></div></div>
  );



// Error state UI
if (error)
  return (
    <div className="min-h-screen flex items-center justify-center text-red-400 text-xl bg-gradient-to-br from-slate-900 via-slate-800 to-slate-900 text-center p-4">
      {error}
    </div>
  );

// ---------------------
// Chart Data
// ---------------------

// Line chart data for sales trend over months
const lineData = {
  labels: [...salesData.months, ...(salesData.forecasts || []).map(p=>p.period)], // X-axis labels (months)
  datasets: [
    {
      label: "Actual revenue (₱)",
      data: [...salesData.sales, ...(salesData.forecasts || []).map(()=>null)], // Y-axis data (sales values)
      borderColor: "#2dbbd4", // Line color
      backgroundColor: "rgba(45,187,212,0.12)", // Fill under line
      fill: true,
      tension: 0.18, // Smooth curve tension
      borderWidth: 2, // Line width
      pointRadius: 3, // Data point radius
      pointBackgroundColor: "#2dbbd4", // Data point color
    },
    {label:"Forecast (₱)",data:[...salesData.sales.map((v,i)=>i===salesData.sales.length-1?v:null),...(salesData.forecasts||[]).map(p=>p.value)],borderColor:"#e7ae55",borderDash:[6,4]},
  ],
};

// Line chart options
const lineOptions = {
  plugins: { legend: { labels: { usePointStyle:true, boxWidth:8, boxHeight:8, padding:16, color: theme==="light"?"#334155":"#e2e8f0" } } }, // Legend text color
  scales: {
    x: { border:{display:false}, ticks: { color: theme==="light"?"#52657a":"#94a3b8" }, grid: { color: theme==="light"?"#dbe5ee":"rgba(255,255,255,0.05)" } }, // X-axis ticks and grid
    y: { beginAtZero:true, border:{display:false}, ticks: { color: theme==="light"?"#52657a":"#94a3b8" }, grid: { color: theme==="light"?"#dbe5ee":"rgba(255,255,255,0.05)" } }, // Y-axis ticks and grid
  },
};

// Bar chart data comparing last sales vs forecast
const comparableProducts = predictions.filter(p=>p.forecast!=null || p.last_demand!=null);
const barData = {
  labels: comparableProducts.map((p) => p.product), // X-axis: product names
  datasets: [
    {
      label: "Last monthly units",
      data: comparableProducts.map((p) => p.last_demand),
      backgroundColor: "rgba(100,116,139,0.72)",
      borderColor: "#2dbbd4",
      borderWidth: 2,
      borderRadius: 10,
    },
    {
      label: "Forecast units",
      data: comparableProducts.map((p) => p.forecast),
      backgroundColor: "rgba(45,187,212,0.82)",
      borderColor: "#2dbbd4",
      borderWidth: 2,
      borderRadius: 10,
    },
  ],
};

// Bar chart options
const barOptions = {
  plugins: { legend: { labels: { usePointStyle:true, boxWidth:8, boxHeight:8, padding:16, color: theme==="light"?"#334155":"#e2e8f0" } } }, // Legend color
  scales: {
    x: { border:{display:false}, ticks: { color: theme==="light"?"#52657a":"#94a3b8" }, grid: { color: theme==="light"?"#dbe5ee":"rgba(255,255,255,0.05)" } },
    y: { beginAtZero:true, border:{display:false}, ticks: { color: theme==="light"?"#52657a":"#94a3b8" }, grid: { color: theme==="light"?"#dbe5ee":"rgba(255,255,255,0.05)" } },
  },
};

// Select top 5 products by forecasted sales for doughnut chart
const latestPeriod = predictions.map(p=>p.forecast_period).filter(Boolean).sort().at(-1);
const topProducts = predictions
  .filter(p=>p.forecast!=null && p.forecast_period===latestPeriod) // Copy array to avoid mutation
  .sort((a, b) => b.forecast - a.forecast) // Sort descending
  .slice(0, 5); // Take top 5

// Doughnut chart data
const doughnutData = {
  labels: topProducts.map((p) => p.product), // Product names
  datasets: [
    {
      data: topProducts.map((p) => p.forecast), // Forecasted sales
      backgroundColor: [ // Colors for slices
        "rgba(6,182,212,0.8)",
        "rgba(45,184,150,0.85)",
        "rgba(231,174,85,0.85)",
        "rgba(100,116,139,0.85)",
        "rgba(145,130,220,0.85)",
      ],
      borderColor: theme==="light"?"#ffffff":"#111d2d", // Slice borders
      borderWidth: 2,
      hoverOffset: 12, // Hover effect
    },
  ],
};

// Doughnut chart options
const doughnutOptions = {
  cutout: "72%", // Inner circle size
  plugins: { legend: { position: "bottom", labels: { usePointStyle:true, boxWidth:8, boxHeight:8, padding:16, color: theme==="light"?"#334155":"#e2e8f0" } } }, // Legend position and color
};

// ---------------------
// Modal
// ---------------------

// Open modal with selected chart type and optional product
const openModal = (chartType, product = null) => {
  setModalChartType(chartType); // Set chart type for modal
  setSelectedProduct(product); // Set product details if provided
  setShowModal(true); // Show modal
};

// Close modal and reset states
const closeModal = () => {
  setShowModal(false);
  setModalChartType("");
  setSelectedProduct(null);
};

// Render modal content dynamically
const renderModalContent = () => {
  if (selectedProduct) {
    // If a specific product is selected, show its details
    return (
      <div className="space-y-4 w-full">
        <h3 className="text-xl font-bold text-cyan-400">{selectedProduct.product}</h3>
        <p className="text-gray-300">
          Current Stock: <span className="font-semibold">{selectedProduct.stock}</span>
        </p>
        {selectedProduct.stock < 20 && (
          <p className="text-red-400 font-semibold">
            Low stock! Consider restocking soon.
          </p>
        )}
        <p className="text-sm text-slate-300">{selectedProduct.forecast==null?"Add completed monthly units sold to generate a demand forecast.":"Projected demand is an estimate. Check your current stock and sales before restocking."}</p>
        <DemandEntry readOnly={readOnly} key={selectedProduct.id} product={selectedProduct} onSaved={async () => {
          const res=await fetch("/api/products-dashboard");
          if(!res.ok) throw new Error("Saved, but refresh failed. Reopen this product.");
          const data=await res.json();
          setPredictions(data.predictions);
          setSelectedProduct(data.predictions.find(p=>p.id===selectedProduct.id)||null);
        }}/>
        {/* Bar chart showing last sales vs forecast for selected product */}
        <div className="h-40">
          <Bar
            data={{
              labels: ["Last monthly units", "Forecast units"],
              datasets: [
                {
                  label: selectedProduct.product,
                  data: [selectedProduct.last_demand, selectedProduct.forecast],
                  backgroundColor: ["rgba(100,116,139,0.72)", "rgba(45,187,212,0.82)"],
                  borderColor: "#2dbbd4",
                  borderWidth: 2,
                },
              ],
            }}
            options={{
              plugins: { legend: { display: false } },
              scales: {
                y: { beginAtZero: true, ticks: { color: theme==="light"?"#52657a":"#94a3b8" } },
                x: { border:{display:false}, ticks: { color: theme==="light"?"#52657a":"#94a3b8" } },
              },
            }}
          />
        </div>
        {/* Line chart for sales history if available */}
        {selectedProduct.history && (
          <div className="h-40">
            <Line
              data={{
                labels: selectedProduct.history.months,
                datasets: [
                  {
                    label: "Monthly units sold",
                    data: selectedProduct.history.sales,
                    borderColor: "#2dbbd4",
                    backgroundColor: "rgba(45,187,212,0.12)",
                    fill: true,
                  },
                ],
              }}
              options={{
                plugins: { legend: { labels: { usePointStyle:true, boxWidth:8, boxHeight:8, padding:16, color: theme==="light"?"#334155":"#e2e8f0" } } },
                scales: {
                  y: { beginAtZero:true, border:{display:false}, ticks: { color: theme==="light"?"#52657a":"#94a3b8" } },
                  x: { border:{display:false}, ticks: { color: theme==="light"?"#52657a":"#94a3b8" } },
                },
              }}
            />
          </div>
        )}
      </div>
    );
  }

  // If no product selected, render general chart
  return renderModalChart();
};

// Function to render modal chart based on selected type
const renderModalChart = () => {
  if (modalChartType === "line") 
    return <Line data={lineData} options={lineOptions} />; // Line chart
  if (modalChartType === "bar") 
    return <Bar data={barData} options={barOptions} />; // Bar chart
  if (modalChartType === "doughnut")
    return <Doughnut data={doughnutData} options={{ ...doughnutOptions, cutout: "70%" }} />; // Doughnut chart with smaller cutout
  return null; // Return nothing if no type matches
};

// ---------------------
// Sorting and Filtering
// ---------------------




// Function to request sorting by column
const requestSort = (key) => {
  let direction = "asc";
  if (sortConfig.key === key && sortConfig.direction === "asc") direction = "desc"; // toggle direction
  setSortConfig({ key, direction });
};

// ⭐ Delete product function
const handleDelete = async (productName) => {
  const confirmDelete = window.confirm(
    `Are you sure you want to delete "${productName}"? This action cannot be undone.`
  );
  if (!confirmDelete) return; // abort if user cancels

  try {
    // Call API to delete product
    const res = await fetch("/api/delete-product", {
      method: "DELETE",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ product: productName }),
    });

    const data = await res.json();

    if (!res.ok) {
      alert(data.error || "Failed to delete product."); // show error if API fails
      return;
    }

    // Update local state to remove deleted product
    setPredictions((prev) => prev.filter((p) => p.product !== productName));
    setDeletedMessage(`"${productName}" deleted successfully!`);
    setTimeout(() => setDeletedMessage(""), 3000); // clear message after 3s
  } catch (err) {
    console.error(err);
    alert("Error deleting product. Please try again."); // handle network/other errors
  }
};

// ---------------------
// RETURN UI
// ---------------------

return (
  <div className="min-h-screen bg-gradient-to-br from-slate-900 via-slate-800 to-slate-900 text-slate-200 font-sans">

    {/* SUCCESS DELETE MESSAGE */}
    {deletedMessage && (
      <div className="fixed top-20 right-5 bg-green-600 text-white px-4 py-2 rounded-lg shadow-lg">
        {deletedMessage}
      </div>
    )}

    {/* NAVBAR */}
    




      {/* Main page container */}
<div className="ss-content space-y-5">

  {/* Header section (title + subtitle) */}
  <div className="ss-metric-grid ss-product-metrics">{[["Catalog products",predictions.length],["Forecast available",predictions.filter(p=>p.forecast!=null).length],["Needs demand history",predictions.filter(p=>p.forecast==null).length],["Low stock",predictions.filter(p=>p.stock<=p.low_stock_threshold).length]].map(([label,value])=><div key={label} className="ss-mini-kpi"><p>{label}</p><strong>{value}</strong></div>)}</div>

  {/* Charts Grid Section */}
  {/* 1 column on mobile, 3 columns on larger screens */}
  <div className="ss-product-chart-grid">

    {/* LINE CHART CARD */}
    <div
      className="ss-chart-card ss-product-chart"
    >
      {/* Section heading */}
      <h2 className="text-cyan-400 font-semibold mb-3 drop-shadow-[0_0_6px_#0ff] flex items-center gap-2">
        <PresentationChartLineIcon className="w-5 h-5 sm:w-6 sm:h-6" /> {/* Icon */}
        Historical revenue <button className="ss-chart-expand" onClick={()=>openModal("line")} aria-label="Expand historical revenue">↗</button>
      </h2>

      {/* Line Chart container */}
      <div className="ss-chart-body">
        <Line
          data={lineData} // Line chart dataset
          options={{ ...lineOptions, responsive: true, maintainAspectRatio: false }}
        />
      </div>
    </div>

    {/* BAR CHART CARD */}
    <div
      className="ss-chart-card ss-product-chart"
    >
      {/* Section heading */}
      <h2 className="text-cyan-400 font-semibold mb-3 drop-shadow-[0_0_6px_#0ff] flex items-center gap-2">
        <ChartBarIcon className="w-5 h-5 sm:w-6 sm:h-6" /> {/* Icon */}
        Demand comparison <button className="ss-chart-expand" disabled={!predictions.some(p=>p.forecast!=null||p.last_demand!=null)} onClick={()=>openModal("bar")} aria-label="Expand demand comparison">↗</button>
      </h2>

      {/* Bar Chart container */}
      <div className="ss-chart-body">
        {predictions.some(p=>p.forecast!=null || p.last_demand!=null) ? <Bar
          data={barData} // Bar chart dataset
          options={{ ...barOptions, responsive: true, maintainAspectRatio: false }}
        /> : <div className="ss-empty ss-chart-empty"><div><span className="ss-empty-icon"><ChartBarIcon/></span><strong>Demand history needed</strong><p>Add completed monthly units to a product below.</p></div></div>}
      </div>
    </div>

    {/* DOUGHNUT CHART CARD */}
    <div
      className="ss-chart-card ss-product-chart"
    >
      {/* Section heading */}
      <h2 className="text-cyan-400 font-semibold mb-3 drop-shadow-[0_0_6px_#0ff] flex items-center gap-2">
        <TrophyIcon className="w-5 h-5 sm:w-6 sm:h-6" /> {/* Icon */}
        Top unit forecasts {latestPeriod || ""} <button className="ss-chart-expand" disabled={!topProducts.length} onClick={()=>openModal("doughnut")} aria-label="Expand top forecasts">↗</button>
      </h2>

      {/* Doughnut Chart container */}
      <div className="ss-chart-body">
        {topProducts.length ? <Doughnut
          data={doughnutData} // Doughnut chart dataset
          options={{ ...doughnutOptions, responsive: true, maintainAspectRatio: false }}
        /> : <div className="ss-empty ss-chart-empty"><div><span className="ss-empty-icon"><TrophyIcon/></span><strong>Waiting for forecasts</strong><p>Comparable predictions appear once enough history is available.</p></div></div>}
      </div>
    </div>

  </div>

        {/* Search Input */}
        <div className="mt-5">
          {/* Controlled search input field */}
          <input
            type="text"
            placeholder="Search product, SKU or category..."
            value={searchTerm} // current search text
            onChange={(e) => setSearchTerm(e.target.value)} // updates searchTerm on typing
            className="w-full md:w-1/3 px-3 py-2 rounded-lg bg-slate-700 border border-slate-600 text-slate-200 focus:outline-none focus:ring-2 focus:ring-cyan-400"
          />
        </div>

        {/* Product Table */}
        <div className="ss-panel ss-product-table">
          {/* Table title */}
          <h2 className="text-lg font-bold mb-3">Product Predictions</h2><p className="text-sm text-slate-300 mb-3">Click a product to record actual completed monthly units sold. At least two consecutive months are required for a provisional forecast.</p>

          {/* Scrollable table container */}
          <div className="ss-table-scroll">
            <table className="w-full text-left border-collapse text-sm">

              {/* Table Header */}
              <thead>
                <tr className="bg-slate-700 sticky top-0 z-10">
                  
                  {/* Sortable column headers */}
                  <th 
                    className="px-2 py-1 border-b border-slate-600 cursor-pointer" 
                    onClick={() => requestSort("product")}
                  >
                    Product
                  </th>

                  <th 
                    className="px-2 py-1 border-b border-slate-600 cursor-pointer"
                    onClick={() => requestSort("last_demand")}
                  >
                    Last monthly units
                  </th>

                  <th 
                    className="px-2 py-1 border-b border-slate-600 cursor-pointer"
                    onClick={() => requestSort("forecast")}
                  >
                    Forecast
                  </th>

                  <th 
                    className="px-2 py-1 border-b border-slate-600 cursor-pointer"
                    onClick={() => requestSort("trend")}
                  >
                    Trend
                  </th>

                  <th 
                    className="px-2 py-1 border-b border-slate-600 cursor-pointer"
                    onClick={() => requestSort("stock")}
                  >
                    Stock
                  </th>

                  {/* Action buttons column (Delete) */}
                  <th className="px-2 py-1 border-b border-slate-600">
                    Actions
                  </th>
                </tr>
              </thead>

              {/* Table Body */}
              <tbody>
                {/* Empty state message when filtering returns nothing */}
                {sortedAndFiltered.length === 0 ? (
                  <tr>
                    <td colSpan={6} className="px-2 py-1 text-center text-red-400">
                      No product predictions loaded
                    </td>
                  </tr>
                ) : (
                  /* Display product rows */
                  sortedAndFiltered.map((item, idx) => (
                    <tr
                      key={item.id || item.product}
                      /* Hover effects, highlight pulse for selected row */
                      className={`border-b border-slate-700 ss-product-row ${
                        item.product === highlightProduct ? "ss-highlight-row" : ""
                      }`}
                      onClick={() => openModal("bar", item)} // opens product-specific bar chart modal
                    >
                      
                      {/* PRODUCT NAME */}
                      <td className="px-2 py-1"><button className="ss-product-cell ss-product-open" onClick={e=>{e.stopPropagation();openModal("bar",item)}}><span className="ss-product-avatar">{item.product.slice(0,2).toUpperCase()}</span><span><strong>{item.product}</strong><small>{item.category}</small></span></button></td>

                      {/* LAST SALES */}
                      <td className="px-2 py-1">{item.last_demand ?? "N/A"}</td>

                      {/* FORECAST VALUE */}
                      <td className="px-2 py-1">{item.forecast == null ? "N/A" : <>{item.forecast} <span className="text-xs text-slate-400">({item.forecast_period})</span></>}</td>

                      {/* TREND (Up/Down with icon and color) */}
                      <td
                        className={`px-2 py-1 font-semibold ${
                          item.trend === "Up" ? "text-green-400" : item.trend === "Down" ? "text-red-400" : "text-slate-300"
                        }`}
                      >
                        {item.trend === "Up" ? (
                          <>
                            <span className="ss-tag good"><ArrowTrendingUpIcon className="w-4 h-4" /> Up</span>
                          </>
                        ) : item.trend === "Down" ? (<><span className="ss-tag warn"><ArrowTrendingDownIcon className="w-4 h-4" /> Down</span></>) : <span className="ss-tag">{item.trend}</span>}
                      </td>

                      {/* STOCK */}
                      <td className="px-2 py-1">{item.stock} {item.stock<=item.low_stock_threshold && <span className="text-amber-300">Low</span>}{item.forecast!=null&&<div className="text-xs text-slate-400" title="Forecast minus current stock; excludes lead time and safety stock">Forecast gap: {Math.max(0,Math.ceil(item.forecast)-item.stock)} units</div>}</td>

                      {/* ACTION BUTTONS (Delete) */}
                      <td className="px-2 py-1">
                        <button
                          onClick={(e) => {
                            e.stopPropagation(); // prevent opening modal when clicking delete
                            setProductToDelete(item.product); // store selected product
                            setShowDeleteModal(true); // show confirmation modal
                          }}
                          disabled={readOnly} className="ss-danger-action" aria-label={`Delete ${item.product}`}
                        >
                          <TrashIcon className="w-5 h-5" /> {/* Delete icon */}
                        </button>
                      </td>

                    </tr>
                  ))
                )}
              </tbody>


{showDeleteModal && (
  <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
    {/* ADDED COMMENT: Modal wrapper for the delete confirmation */}
    <div className="bg-slate-800 p-6 rounded-xl shadow-lg w-80 text-center text-white">
      <h2 className="text-lg font-semibold mb-4">Confirm Delete</h2>

      {/* ADDED COMMENT: Warning message showing which product will be deleted */}
      <p className="mb-6">
        Are you sure you want to delete "{productToDelete}"? This action cannot be undone.
      </p>

      <div className="flex justify-center gap-4">

        {/* ADDED COMMENT: Delete button triggers API DELETE request */}
        <button
          className="bg-red-600 px-4 py-2 rounded-lg hover:bg-red-500 transition"
          onClick={async () => {
            try {
              // ADDED COMMENT: Call backend delete endpoint
              const res = await fetch(
                "/api/delete-product",
                {
                  method: "DELETE",
                  headers: { "Content-Type": "application/json" },
                  body: JSON.stringify({ product: productToDelete }), // ADDED COMMENT: Send product name to delete
                }
              );

              const data = await res.json();

              if (!res.ok) {
                // ADDED COMMENT: Backend returned error
                alert(data.error || "Failed to delete product.");
                return;
              }

              // ADDED COMMENT: Update UI by removing the deleted product from the list
              setPredictions((prev) =>
                prev.filter((p) => p.product !== productToDelete)
              );

              // ADDED COMMENT: Show success message temporarily
              setDeletedMessage(`"${productToDelete}" deleted successfully!`);
              setTimeout(() => setDeletedMessage(""), 3000);
            } catch (err) {
              console.error(err);
              alert("Error deleting product. Please try again."); // ADDED COMMENT: Fallback error message
            } finally {
              // ADDED COMMENT: Close modal and reset productToDelete value
              setShowDeleteModal(false);
              setProductToDelete(null);
            }
          }}
        >
          Delete
        </button>

        {/* ADDED COMMENT: Cancel button closes the delete modal */}
        <button
          className="bg-gray-600 px-4 py-2 rounded-lg hover:bg-gray-500 transition"
          onClick={() => setShowDeleteModal(false)}
        >
          Cancel
        </button>
      </div>
    </div>
  </div>
)}



            </table>
          </div>

          {/* ADDED COMMENT: Button actions under product table */}
          <div className="mt-4 flex gap-4 justify-end">
            <button
              disabled={readOnly} onClick={() => navigate("/entry", { state: { mode: "product-sales" } })}
              className="ss-secondary"
            >
              Add More Data
            </button>

            <button
              onClick={() => navigate("/reports", { state: {kind:"product"} })}
              className="ss-primary"
            >
              Generate Report
            </button>
          </div>
        </div>
      </div>

      {/* ADDED COMMENT: Chart modal for product visualizations */}
      {showModal && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 backdrop-blur-sm animate-fadeIn"
          onClick={closeModal} // ADDED COMMENT: Clicking outside closes modal
        >
          <div
            className="bg-slate-900 rounded-xl shadow-xl w-11/12 md:w-3/4 lg:w-2/3 p-6 relative max-h-[90vh] overflow-y-auto"
            onClick={(e) => e.stopPropagation()} // ADDED COMMENT: Prevent closing when clicking inside
          >
            <button
              onClick={closeModal}
              className="absolute top-4 right-4 text-white hover:text-red-500 transition-colors duration-300"
            >
              <XMarkIcon className="w-6 h-6" />
            </button>

            {/* ADDED COMMENT: Chart container */}
            <div className={selectedProduct ? "w-full" : "h-[500px] flex items-center justify-center"}>
              <div className="w-full h-full">
                {renderModalContent()} {/* ADDED COMMENT: Renders chart type (bar/line/etc.) */}
              </div>
            </div>

            {/* ADDED COMMENT: Explanation text under chart */}
            <p className="text-gray-300 mt-6 text-center text-sm md:text-base bg-slate-800 p-4 rounded-lg border border-slate-700">
              {modalChartType === "line"
                ? chartExplanations.line
                : selectedProduct
                ? (selectedProduct.forecast == null ? selectedProduct.forecast_message : `${selectedProduct.product}: ${selectedProduct.forecast} expected units for ${selectedProduct.forecast_period}. Trend: ${selectedProduct.trend}.`)
                : chartExplanations[modalChartType]}
            </p>
          </div>
        </div>
      )}
    </div>
  );
};

export default ProductPredictions;
