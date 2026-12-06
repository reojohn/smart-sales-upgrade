import React, { useState, useEffect, useRef } from "react";
import {
  HomeIcon,
  ChartBarIcon,
  CpuChipIcon,
  CubeIcon,
} from "@heroicons/react/24/outline";
import { Link, useNavigate, useLocation } from "react-router-dom";
import DashboardBottom from "../components/DashboardBottom";
import ForecastPlanning, {formatPHP} from "../components/ForecastPlanning";
import BusinessPanel from "../components/BusinessPanel";
import { Bars3Icon, XMarkIcon } from "@heroicons/react/24/outline";

const Dashboard = ({readOnly=false}) => {
  const navigate = useNavigate();
  const location = useLocation();
  const [isOpen, setIsOpen] = useState(false);

  // -------------------------------
  // DASHBOARD DATA STATES
  // -------------------------------
  const [months, setMonths] = useState([]);
  const [sales, setSales] = useState([]);
  const [prediction, setPrediction] = useState(null);
  const [forecastInfo, setForecastInfo] = useState(null);
  const [horizon, setHorizon] = useState(1);
  const [recordIds, setRecordIds] = useState([]);
  const [revision, setRevision] = useState(null);
  const [transactionMonths, setTransactionMonths] = useState([]);
  const [planning, setPlanning] = useState(null);
  const [planningAvailable, setPlanningAvailable] = useState(false);
  const loadSequence = useRef(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [saved, setSaved] = useState(false); 

  // -------------------------------
  // DELETE CONFIRMATION MODAL STATE
  // -------------------------------
  const [deleteIndex, setDeleteIndex] = useState(null);
  const [showConfirm, setShowConfirm] = useState(false);

  // -------------------------------
  // FETCH DASHBOARD DATA
  // -------------------------------
  const fetchDashboardData = async () => {
    const sequence=++loadSequence.current;
    try {
      setLoading(true);
      setError(null);

      const response = await fetch(`/api/dashboard?horizon=${horizon}`);
      if (!response.ok) throw new Error(`HTTP error! Status: ${response.status}`);
      const data = await response.json();
      if(sequence!==loadSequence.current)return;
      setMonths(data.months);
      setSales(data.sales);
      setRecordIds(data.records.map(row => row.id));
      setRevision(data.revision);setTransactionMonths(data.transaction_months||[]);
      setPrediction(data.prediction);
      setPlanning(data.planning || null);
      setPlanningAvailable(data.planning_ai_available === true);
      setForecastInfo(data.forecast);
    } catch (err) {
      // -------------------------------
      // ERROR HANDLING
      // -------------------------------
      if(sequence!==loadSequence.current)return;
      console.error("Error fetching dashboard data:", err);
      setError(err.message || "An unknown error occurred.");
      setMonths([]);
      setSales([]);
      setPrediction(null);
      setForecastInfo(null);
      setPlanning(null);setPlanningAvailable(false);
    } finally {
      if(sequence===loadSequence.current)setLoading(false);
    }
  };

  // -------------------------------
  // FETCH DASHBOARD DATA ON COMPONENT MOUNT
  // -------------------------------
  useEffect(() => {
    fetchDashboardData();
  }, [horizon]);

  // -------------------------------
  // SHOW DELETE CONFIRMATION MODAL
  // -------------------------------
  const confirmDelete = (index) => {
    setDeleteIndex(index);
    setShowConfirm(true);
  };

  // -------------------------------
  // HANDLE ACTUAL DELETE AFTER CONFIRMATION
  // -------------------------------
  const handleDelete = () => {
    if (deleteIndex !== null) {
      const updatedMonths = [...months]; // copy months array
      const updatedSales = [...sales];   // copy sales array
      updatedMonths.splice(deleteIndex, 1); // remove selected month
      updatedSales.splice(deleteIndex, 1);  // remove corresponding sales
      setRecordIds(ids => ids.filter((_, i) => i !== deleteIndex));
      setMonths(updatedMonths);             // update state
      setSales(updatedSales);               // update state
      setDeleteIndex(null);                 // reset selected index
      setShowConfirm(false);                // hide modal
    }
  };

 // Loading state UI
if (loading)
  return (
    <div className="ss-panel ss-loading-panel" role="status"><span className="ss-spinner"/><strong>Loading workspace</strong><p>Retrieving saved data and forecasts…</p><div className="ss-loading-bars"><i/><i/><i/></div></div>
  );


  // -------------------------------
  // ERROR STATE DISPLAY
  // -------------------------------
  if (error)
    return (
      <div className="min-h-screen flex flex-col items-center justify-center text-white text-xl bg-gradient-to-br from-slate-900 via-slate-800 to-slate-900">
        <p className="mb-4">⚠️ {error}</p>
        <button
          onClick={fetchDashboardData} // retry fetching data
          className="ss-secondary"
        >
          Retry
        </button>
      </div>
    );

  // -------------------------------
  // FUNCTION TO GET NAV LINK CLASSES BASED ON CURRENT PATH
  // -------------------------------
  const getLinkClasses = (path) =>
    location.pathname === path
      ? "px-5 py-2 rounded-lg bg-gradient-to-r from-cyan-500 to-blue-500 text-white font-medium hover:scale-105 transition-all flex items-center gap-2"
      : "px-5 py-2 rounded-lg bg-slate-800 border border-slate-700 hover:bg-slate-700 text-slate-300 hover:text-white font-medium hover:scale-105 transition-all flex items-center gap-2";

  // -------------------------------
  // MAIN DASHBOARD JSX
  // -------------------------------
  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-900 via-slate-800 to-slate-900 text-slate-200 font-sans">
      
      {/* ---------------- NAVBAR ---------------- */}
      

  {/* ---------------- DASHBOARD CONTENT ---------------- */}
  <div className="ss-content space-y-5">

    {/* ---------------- FLEX CONTAINER FOR LEFT AND RIGHT PANELS ---------------- */}
    <div className="ss-forecast-grid">

      {/* ---------------- LEFT PANEL: PREDICTION + RECOMMENDATION ---------------- */}
      <div className="flex-1 bg-slate-800 border border-slate-700 rounded-xl shadow-lg p-5">
        {/* Panel header */}
        <div className="ss-card-heading">
          <h2 className="text-lg font-semibold flex items-center gap-2">
            <ChartBarIcon className="w-6 h-6" />
            Forecast summary
          </h2>
        </div>

        {/* Predicted sales and recommendation */}
        <div className="grid grid-cols-1 md:grid-cols-1 gap-4">
          {/* Predicted next month sales */}
          <div className="bg-slate-900 p-4 rounded-lg border border-slate-700 shadow-md hover:shadow-xl transition-shadow duration-300">
            <p className="text-sm text-gray-400 flex items-center gap-2">
              Next period forecast
            </p>
            <p className="ss-forecast-value">
              {formatPHP(prediction)}
            </p>
          </div>

          <div className="ss-forecast-details">
            <label>Forecast horizon <select className="bg-slate-700 rounded p-1" value={horizon}
              onChange={e => { if (window.confirm("Changing horizon reloads saved data. Discard unsaved table edits?")) setHorizon(Number(e.target.value)); }}>
              <option value={1}>1 month</option><option value={3}>3 months</option><option value={6}>6 months</option>
            </select></label>
            <p>Forecast status: {prediction==null?"Unavailable":forecastInfo?.status==="provisional"?"Preliminary estimate":"Historical estimate"}</p>
            {forecastInfo&&<details className="ss-disclosure"><summary>About your forecast</summary><p>Forecasts use saved completed monthly sales. Missing months are not zero sales. Use actual years in your revenue records. More consecutive history improves our ability to assess reliability.</p></details>}
            {forecastInfo?.forecasts?.map(point => <div key={point.period}>{point.period}: {formatPHP(point.value)}</div>)}
          </div>
          <ForecastPlanning key={`${revision}:${horizon}:${planning?.as_of_month}`} initial={planning}
            available={planningAvailable} readOnly={readOnly} onReload={fetchDashboardData}/>
        </div>
      </div>

      {/* ---------------- RIGHT PANEL: MONTHLY SALES TABLE ---------------- */}
      <div className="flex-1 bg-slate-800 p-5 rounded-xl border border-slate-700 shadow-lg">
        <h2 className="text-left text-white font-semibold text-lg mb-3">
          Manual monthly revenue records
        </h2>

        <p className="text-xs text-slate-300 mb-2">Use YYYY-MM for completed monthly totals. Manual totals override recorded transactions for matching months. Save edits or deletions with Update.</p>
        <div className="ss-table-scroll ss-month-table">
          <table className="w-full border-collapse">
            <thead className="sticky top-0 bg-slate-700 z-10">
              <tr className="text-slate-100">
                <th className="p-2 border-b border-slate-600 text-left">Month</th>
                <th className="p-2 border-b border-slate-600 text-right">Sales</th>
                <th className="p-2 border-b border-slate-600 text-center">Actions</th>
              </tr>
            </thead>

            <tbody>
              {months.length===0&&<tr><td colSpan={3} className="text-center text-sm text-slate-300">No manual monthly totals. Recorded transaction history is shown below.</td></tr>}
              {months?.map((month, idx) => (
                <tr
                  key={idx}
                  className="text-slate-200 hover:bg-slate-700 transition-colors duration-200"
                >
                  {/* Editable month input */}
                  <td className="p-2 border-b border-slate-600">
                    <input
                      disabled={readOnly}
                      type="text"
                      value={months[idx]}
                      className="w-full bg-slate-700 text-white rounded px-2 py-1"
                      onChange={(e) => {
                        const newMonths = [...months];
                        newMonths[idx] = e.target.value;
                        setMonths(newMonths);
                      }}
                    />
                  </td>

                  {/* Editable sales input */}
                  <td className="p-2 border-b border-slate-600 text-right">
                    <input
                      disabled={readOnly}
                      type="number"
                      value={sales[idx]}
                      className="w-full bg-slate-700 text-white rounded px-2 py-1 text-right"
                      onChange={(e) => {
                        const newSales = [...sales];
                        newSales[idx] = Number(e.target.value);
                        setSales(newSales);
                      }}
                    />
                  </td>

                  {/* Delete button */}
                  <td className="p-2 border-b border-slate-600 text-center">
                    <button
                      className="ss-danger-action"
                      disabled={readOnly} onClick={() => confirmDelete(idx)} // show delete confirmation modal
                    >
                      Delete
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        {/* ---------------- TABLE ACTION BUTTONS ---------------- */}
        <div className="mt-3 flex gap-3 flex-wrap items-center">
          {/* Add more data button */}
          <button
            className="ss-secondary"
            disabled={readOnly} onClick={() => navigate("/entry", { state: {mode:"forecast"} })}
          >
            Add More Data
          </button>

          {/* Generate report button */}
          <button
            className="ss-secondary"
            onClick={() => {if(window.confirm("Reports use saved records only. Unsaved edits will be discarded. Open reports?")) navigate("/reports", { state: {kind:"forecast"} });}}
          >
            Generate Report
          </button>

              {/* ---------------- UPDATE SALES BUTTON ---------------- */}
              <button
                className="ss-primary relative" disabled={readOnly}
                onClick={async () => {
                  try {
                    // Prepare payload to send to backend
                    const payload = months.map((month, idx) => ({
                      id: recordIds[idx],
                      month: month,
                      sales: sales[idx],
                    }));

                    // Send PUT request to update sales
                    const res = await fetch("/api/update-sales", { 
                      method: "PUT",
                      headers: { "Content-Type": "application/json" },
                      body: JSON.stringify({ data: payload, revision }),
                    });

                    // Check for failed response
                    if (!res.ok) {
                      const errData = await res.json();
                      console.error("Update failed:", errData);
                      alert(errData.error || "Failed to update sales.");
                      return;
                    }

                    // Show "Saved" feedback and refresh dashboard
                    setSaved(true);
                    fetchDashboardData();
                    setTimeout(() => setSaved(false), 3000); // remove saved status after 3 seconds
                  } catch (error) {
                    console.error("Error updating sales:", error);
                    alert("Error updating sales. See console for details.");
                  }
                }}
              >
                Update
                {/* Show Saved ✅ message when update is successful */}
                {saved && <span className="text-white bg-green-700 px-2 py-1 rounded ml-2">Saved ✅</span>}
              </button>
            </div>
            <section className="ss-forecast-history">
              <h3>Revenue from recorded transactions</h3>
              <p className="text-xs text-slate-300 mb-3">Read-only completed-month totals used for forecasting where no manual total overrides them. Missing months are not treated as zero.</p>
              <div className="ss-table-scroll ss-month-table">
                <table><thead><tr><th>Month</th><th className="text-right">Recorded revenue</th></tr></thead>
                  <tbody>{[...transactionMonths].reverse().map(row=><tr key={row.month}><td>{row.month}</td><td className="text-right">{formatPHP(row.sales)}</td></tr>)}
                  {!transactionMonths.length&&<tr><td colSpan={2}>No transaction-derived forecast months available.</td></tr>}</tbody>
                </table>
              </div>
            </section>
          </div>
        </div>

        {!readOnly&&<BusinessPanel view="import" onImport={fetchDashboardData}/>}
        {/* ---------------- BOTTOM SECTION: CHARTS ---------------- */}
        <DashboardBottom months={forecastInfo?.history?.months ?? []} sales={forecastInfo?.history?.sales ?? []} prediction={prediction} forecastInfo={forecastInfo} />

        {/* ---------------- DELETE CONFIRMATION MODAL ---------------- */}
        {showConfirm && (
          <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
            <div className="bg-slate-800 p-6 rounded-xl shadow-lg w-80 text-center text-white">
              <h2 className="text-lg font-semibold mb-4">Confirm Delete</h2>
              <p className="mb-6">Are you sure you want to delete this row?</p>

              {/* Buttons for delete or cancel */}
              <div className="flex justify-center gap-4">
                {/* Delete button triggers handleDelete */}
                <button
                  className="bg-red-600 px-4 py-2 rounded-lg hover:bg-red-500 transition"
                  onClick={handleDelete}
                >
                  Delete
                </button>

                {/* Cancel button closes modal */}
                <button
                  className="bg-gray-600 px-4 py-2 rounded-lg hover:bg-gray-500 transition"
                  onClick={() => setShowConfirm(false)}
                >
                  Cancel
                </button>
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};

export default Dashboard;
