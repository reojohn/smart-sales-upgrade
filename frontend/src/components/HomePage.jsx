import React, { useState, useEffect } from "react";
import { useNavigate, Link, useLocation } from "react-router-dom"; 
import {
  HomeIcon,
  ChartBarIcon,
  CubeIcon,
  CpuChipIcon,
  SparklesIcon,
  PlusCircleIcon,
  MinusCircleIcon,
  XMarkIcon,
  Bars3Icon,   
} from "@heroicons/react/24/outline";



// MAIN COMPONENT: HomePage
const HomePage = () => {
  // -------------------------------
  // NAVIGATION AND LOCATION SETUP
  // -------------------------------
  const navigate = useNavigate(); // for programmatic navigation
  const location = useLocation(); // to access state from previous routes

  // -------------------------------
  // UI STATE MANAGEMENT
  // -------------------------------
  const [isOpen, setIsOpen] = useState(false); // toggles main menu
  const [showForm, setShowForm] = useState(["product-sales","forecast"].includes(location.state?.mode)); // toggles add product/sales form

  // -------------------------------
  // INITIAL MODE BASED ON ROUTE STATE
  // -------------------------------
  const initialMode = location.state?.mode === "product-sales" ? "product" : "forecast";
  const [mode, setMode] = useState(initialMode);

  // -------------------------------
  // FORM INPUT STATES
  // -------------------------------
  const [product, setProduct] = useState(""); // product name
  const [month, setMonth] = useState(""); // month input
  const [sales, setSales] = useState(""); // sales input
  const [stock, setStock] = useState(""); // stock input
  const [quantity, setQuantity] = useState("");
  const [cost, setCost] = useState("");  // NEW

  // -------------------------------
  // RESTOCK FORM STATES
  // -------------------------------
  const [restockOpen, setRestockOpen] = useState(location.state?.mode==="restock"); // restock modal toggle
  const [restockName, setRestockName] = useState(""); // restock product name
  const [restockQty, setRestockQty] = useState(""); // restock quantity

  // -------------------------------
  // SOLD PRODUCT FORM STATES
  // -------------------------------
  const [soldOpen, setSoldOpen] = useState(location.state?.mode==="sale"); // sold product modal toggle
  const [soldName, setSoldName] = useState(""); // sold product name
  const [soldQty, setSoldQty] = useState(""); // sold quantity
  const [soldCost, setSoldCost] = useState(""); // selling price
  const [soldDate,setSoldDate] = useState("");
  const [historicalCost,setHistoricalCost] = useState("");
  const [selling,setSelling]=useState(false);
  const [predictions, setPredictions] = useState([]);
  const [totalSale, setTotalSale] = useState(0);



  

  // -------------------------------
  // LOADING STATE
  // -------------------------------
  const [loading, setLoading] = useState(false); // controls loading indicator
  const [products, setProducts] = useState([]);
  



  const handleQtyChange = (e) => {
  const value = e.target.value;
  setSoldQty(value);
  const qtyNum = Number(value);
  const costNum = Number(soldCost);
  if (!isNaN(qtyNum) && !isNaN(costNum)) {
    setTotalSale(qtyNum * costNum);
  } else {
    setTotalSale(0);
  }
};

const handleCostChange = (e) => {
  const value = e.target.value;
  setSoldCost(value);
  const qtyNum = Number(soldQty);
  const costNum = Number(value);
  if (!isNaN(qtyNum) && !isNaN(costNum)) {
    setTotalSale(qtyNum * costNum);
  } else {
    setTotalSale(0);
  }
};

  // -------------------------------
  // FORM SUBMISSION HANDLER
  // -------------------------------
  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true); // show loading spinner

    try {
      // -------------------------------
      // FORECAST MODE SUBMISSION
      // -------------------------------
      if (mode === "forecast") {
        const payload = { month, sales: Number(sales) };
        const response = await fetch("/add_sales", {  
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload),
        });

        if (!response.ok) { const result = await response.json(); alert(result.error || "Could not save sales."); return; }
        // reset form fields and navigate to dashboard
        setMonth("");
        setSales("");
        navigate("/dashboard");
      }

      // -------------------------------
      // PRODUCT MODE SUBMISSION
      // -------------------------------
      else if (mode === "product") {
        const payload = {
          product,
          last_sales: Number(sales),
          stock: stock === "" ? null : Number(stock),
        };

        const response = await fetch("/add_product_sales", {  
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload),
        });

        if (!response.ok) { const result=await response.json(); alert(result.error || "Could not save product."); return; }
        // reset form fields after submission
        setProduct("");
        setMonth("");
        setSales("");
        setStock("");

        // navigate to product predictions and highlight new product
        navigate("/product_predictions", {
          state: { highlightProduct: payload.product },
        });
      }

    } catch (err) {
      // -------------------------------
      // ERROR HANDLING
      // -------------------------------
      console.error("Error submitting:", err); alert("Could not save data. Check the local backend.");
    } finally {
      // -------------------------------
      // FINALIZE LOADING STATE
      // -------------------------------
      setLoading(false); // hide loading spinner
    }
  };

  // -------------------------------
  // HANDLE RESTOCK FORM SUBMISSION
  // -------------------------------
  const handleRestock = async (e) => {
    e.preventDefault();

    // prepare payload for API
    const payload = {
      product: restockName,
      added_stock: Number(restockQty),
    };

    try {
      // send POST request to add stock
      const response = await fetch("/api/add_product_stock", {  
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });

      const data = await response.json();

      // handle successful response
      if (response.ok) {
        setRestockName(""); // reset input
        setRestockQty("");  // reset input
        setRestockOpen(false); // close restock modal
        navigate("/product_predictions", { state: { highlightProduct: payload.product } });
      } else {
        // handle API error
        alert(data.error || "Something went wrong while restocking.");
      }
    } catch (err) {
      // handle network or other errors
      console.error("Error restocking:", err);
      alert("Failed to restock. Make sure your backend is running.");
    }
  };


  // Function to fetch all products from backend
const fetchProducts = async () => {
  try {
    const response = await fetch("/api/products");
    const data = await response.json();

    if (!response.ok) {
      console.error("Failed to fetch products:", data.error);
      return;
    }

    // Update products state
    setProducts(data.data); // make sure backend returns an array in `data.data`
    console.log("Products refreshed from backend:", data.data);
  } catch (err) {
    console.error("Error fetching products:", err);
  }
};

useEffect(() => {
  if (soldOpen) fetchProducts();
}, [soldOpen]);

const handleSold = async (e) => {
  e.preventDefault();

  if(selling) return;
  const soldQtyNum = Number(soldQty);
  const soldCostNum = Number(soldCost);

  // Validate input
  if (!soldName || isNaN(soldQtyNum) || isNaN(soldCostNum) || soldQtyNum <= 0 || soldCostNum <= 0) {
    alert("Please enter a valid product name, quantity, and cost.");
    return;
  }

  const payload = {
    product: soldName,
    sold_quantity: soldQtyNum,
    unit_price: soldCost,
    ...(soldDate ? {date:soldDate}:{}),
    ...(historicalCost !== "" ? {unit_cost:historicalCost}:{}),
  };

  setSelling(true);
  try {
    const response = await fetch(
      "/api/sell_product",
      {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      }
    );

    const data = await response.json();

    if (!response.ok) {
      alert(data.error || "Something went wrong while updating sold product.");
      return;
    }

    console.log("Backend returned updated product:", data.data);

    const updatedProduct = {
      ...data.data,
      last_sales: parseFloat(data.data.last_sales), // ensure number
      stock: parseInt(data.data.stock),             // ensure number
    };

    // ✅ Update predictions state so table updates immediately
    setPredictions((prev) =>
      prev.map((p) =>
        p.product.toLowerCase() === updatedProduct.product.toLowerCase()
          ? { ...p, last_sales: updatedProduct.last_sales, stock: updatedProduct.stock }
          : p
      )
    );

    // Reset form
    setSoldName("");
    setSoldQty("");
    setSoldCost("");setSoldDate("");setHistoricalCost("");setTotalSale(0);
    setSoldOpen(false);

    // Optional: navigate to predictions page
    navigate("/product_predictions", {
      state: { highlightProduct: updatedProduct.product },
    });

  } catch (err) {
    console.error("Error updating sold product:", err);
    alert("Failed to update sold product. Make sure your backend is running.");
  } finally {setSelling(false);}
};


  


  // -------------------------------
  // JSX RETURN
  // -------------------------------
  return (
    <div className="relative min-h-screen overflow-hidden text-slate-200 font-sans">

{/* -------------------------------
    HERO CONTENT
------------------------------- */}
<div className="ss-entry flex flex-col items-center text-center">
  <div className="max-w-3xl">
    <h1 className="text-4xl md:text-5xl font-extrabold text-transparent bg-clip-text bg-gradient-to-r from-cyan-400 to-blue-500 drop-shadow-lg mb-4">
        Record business activity
    </h1>

    <p className="text-base md:text-lg text-slate-300 mb-8 md:mb-10 leading-relaxed">
         Add monthly revenue or a product, record a sale, or replenish stock. Changes are saved to the local workspace.
    </p>

  </div>

  <div className="ss-actions mb-6">
    <button className="ss-primary" onClick={()=>{setMode("forecast");setShowForm(true)}}>Add monthly revenue</button>
    <button className="ss-secondary" onClick={()=>{setMode("product");setShowForm(true)}}>Add product</button>
    <button className="ss-secondary" onClick={()=>setRestockOpen(true)}>Restock</button>
    <button className="ss-secondary" onClick={()=>setSoldOpen(true)}>Record sale</button>
  </div>
  {/* -------------------------------
      FORM PANEL
  ------------------------------- */}
  {showForm ? (
    <div className="w-11/12 md:w-full max-w-xl md:max-w-2xl p-3 md:p-6 rounded-3xl ss-entry-wrap mb-8 shadow-2xl animate-fadeIn">
      <div className="bg-slate-900/70 backdrop-blur-xl rounded-3xl p-6 border border-slate-700 shadow-xl">

        {/* Header */}
        <div className="flex items-center justify-center gap-2 text-cyan-300 mb-3">
          <SparklesIcon className="w-6 h-6" />
          <span className="font-semibold text-lg">Data entry</span>
        </div>

        {/* -------------------------------
            MODE SWITCH
        ------------------------------- */}
        <div className="grid grid-cols-2 mb-6 gap-3">
          <button
            onClick={() => setMode("forecast")}
            className={`py-3 rounded-xl font-bold transition-all ${
              mode === "forecast"
                ? "bg-gradient-to-r from-cyan-500 to-blue-500 text-white shadow-lg"
                : "bg-slate-800 border border-slate-700 text-slate-300 hover:bg-slate-700"
            }`}
          >
            Total Sales
          </button>
          <button
            onClick={() => setMode("product")}
            className={`py-3 rounded-xl font-bold transition-all ${
              mode === "product"
                ? "bg-gradient-to-r from-cyan-500 to-blue-500 text-white shadow-lg"
                : "bg-slate-800 border border-slate-700 text-slate-300 hover:bg-slate-700"
            }`}
          >
            Product catalog
          </button>
        </div>

        {/* -------------------------------
            FORM
        ------------------------------- */}
        <form onSubmit={handleSubmit} className="space-y-5">
          {/* Product fields if mode is 'product' */}
          {mode === "product" && (
            <>
              <div>
                <label className="text-slate-300 font-medium">Product</label>
                <input
                  type="text"
                  value={product}
                  onChange={(e) => setProduct(e.target.value)}
                  className="w-full mt-2 p-2 md:p-3 bg-slate-800 border border-slate-700 rounded-lg text-white"
                  required
                />
              </div>
              <div>
                <label className="text-slate-300 font-medium">Stock</label>
                <input
                  type="number"
                  value={stock}
                  onChange={(e) => setStock(e.target.value)}
                  className="w-full mt-2 p-3 bg-slate-800 border border-slate-700 rounded-lg text-white"
                />
              </div>
            </>
          )}

          {/* Month field */}
          {mode === "forecast" && <div>
            <label className="text-slate-300 font-medium">Month</label>
            <input
              type="text"
              value={month}
              placeholder="YYYY-MM or legacy month name"
              onChange={(e) => setMonth(e.target.value)}
              className="w-full mt-2 p-3 bg-slate-800 border border-slate-700 rounded-lg text-white"
              required
            />
          </div>}

          {mode === "forecast" && <p className="text-xs text-slate-300">Use actual YYYY-MM dates. If existing records have month names only, update them in the Dashboard before mixing dated records.</p>}
          {/* Sales field */}
          <div>
            <label className="text-slate-300 font-medium">{mode === "forecast" ? "Monthly revenue (₱)" : "Legacy sales amount (₱)"}</label>
            <input
              type="number"
              value={sales}
              onChange={(e) => setSales(e.target.value)}
              className="w-full mt-2 p-3 bg-slate-800 border border-slate-700 rounded-lg text-white"
              required
            />
          </div>

          {/* Submit Button */}
          <button
            type="submit"
            disabled={loading}
            className="w-full py-3 rounded-xl bg-gradient-to-r from-cyan-500 to-blue-500 font-bold text-white hover:scale-105 transition transform"
          >
            {loading ? "Submitting..." : "Submit Data"}
          </button>

          {/* Cancel Button */}
          <button
            type="button"
            onClick={() => setShowForm(false)}
            className="w-full py-3 mt-2 rounded-xl ss-secondary"
          >
            Cancel
          </button>
        </form>
      </div>
    </div>
  ) : (
    /* Show Open data entry button if form is hidden */
    <button
      onClick={() => setShowForm(true)}
      className="mt-8 px-6 py-3 bg-gradient-to-r from-cyan-500 to-blue-500 text-white font-bold rounded-xl shadow-lg hover:scale-105 transition transform animate-fadeIn"
    >
      Open data entry
    </button>
  )}

</div>

      {/* -------------------------------
          RESTOCK MODAL
      ------------------------------- */}
      {restockOpen && (
        <div className="fixed inset-0 flex items-center justify-center bg-black/70 backdrop-blur-sm z-[999]">
          <div className="bg-slate-900 p-4 md:p-6 rounded-2xl w-11/12 md:w-full max-w-md border border-slate-700 shadow-xl relative">
            {/* Close Button */}
            <button
              className="absolute top-3 right-3 text-slate-400 hover:text-white"
              onClick={() => setRestockOpen(false)}
            >
              <XMarkIcon className="w-6 h-6" />
            </button>

            {/* Modal Header */}
            <h2 className="text-2xl font-bold text-white mb-4 flex items-center gap-2">
              <PlusCircleIcon className="w-6 h-6 text-green-400" />
              Restock Product
            </h2>

            {/* Restock Form */}
            <form onSubmit={handleRestock} className="space-y-4">
              {/* Product Name Input */}
              <div>
                <label className="text-slate-300 font-medium">Product Name</label>
                <input
                  type="text"
                  value={restockName}
                  onChange={(e) => setRestockName(e.target.value)}
                  className="w-full mt-2 p-3 bg-slate-800 border border-slate-700 rounded-lg text-white"
                  required
                />
              </div>

              {/* Quantity Input */}
              <div>
                <label className="text-slate-300 font-medium">Quantity to Add</label>
                <input
                  type="number"
                  value={restockQty}
                  onChange={(e) => setRestockQty(e.target.value)}
                  className="w-full mt-2 p-3 bg-slate-800 border border-slate-700 rounded-lg text-white"
                  required
                />
              </div>

              {/* Submit Button */}
              <button
                type="submit"
                className="w-full py-3 rounded-xl ss-primary"
              >
                Add Stock
              </button>
            </form>
          </div>
        </div>
      )}

      {/* -------------------------------
          SOLD PRODUCT MODAL
      ------------------------------- */}
      {soldOpen && (
        <div className="fixed inset-0 flex items-center justify-center bg-black/70 backdrop-blur-sm z-[999]">
          <div className="bg-slate-900 p-6 rounded-2xl w-full max-w-md border border-slate-700 shadow-xl relative">
            {/* Close Button */}
            <button
              className="absolute top-3 right-3 text-slate-400 hover:text-white"
              onClick={() => setSoldOpen(false)}
            >
              <XMarkIcon className="w-6 h-6" />
            </button>

            {/* Modal Header */}
            <h2 className="text-2xl font-bold text-white mb-4 flex items-center gap-2">
              <MinusCircleIcon className="w-6 h-6 text-red-400" />
              Product Sold
            </h2>

            {/* Sold Product Form */}
            <form onSubmit={handleSold} className="space-y-4">
              {/* Product Name Input */}
              <div>
                <label className="text-slate-300 font-medium">Product Name</label>
                <input
                  type="text"
                  value={soldName} list="phase4-product-options"
                  onChange={(e) => {
                    const name=e.target.value;
                    setSoldName(name);
                    const match=products.find(p=>p.product.toLowerCase()===name.toLowerCase());
                    if(match && match.unit_price_cents!=null) {
                      const price=String(match.unit_price_cents/100);
                      setSoldCost(price);setTotalSale(Number(soldQty)*Number(price));
                    }
                  }}
                  className="w-full mt-2 p-3 bg-slate-800 border border-slate-700 rounded-lg text-white"
                  required
                />
                <datalist id="phase4-product-options">{products.map(p=><option key={p.id} value={p.product}>{p.sku}</option>)}</datalist>

              </div>

             {/* Cost per Unit Input */}
<div>
  <label className="text-slate-300 font-medium">Selling price per unit</label>
  <input
    type="number"
    min="0.01" step="0.01" value={soldCost}
    onChange={handleCostChange} // ADDED: dynamic calculation
    className="w-full mt-2 p-3 bg-slate-800 border border-slate-700 rounded-lg text-white"
    required
  />
</div>

{/* Quantity Sold Input */}
<div>
  <label className="text-slate-300 font-medium">Quantity Sold</label>
  <input
    type="number"
    min="1" step="1" value={soldQty}
    onChange={handleQtyChange} // ADDED: dynamic calculation
    className="w-full mt-2 p-3 bg-slate-800 border border-slate-700 rounded-lg text-white"
    required
  />
</div>

<div><label className="text-slate-300">Sale date (blank = today)</label><input type="date" value={soldDate} onChange={e=>setSoldDate(e.target.value)} className="w-full p-2 bg-slate-800 rounded"/></div>
<div><label className="text-slate-300">Actual unit cost (optional override)</label><input type="number" min="0" step="0.01" value={historicalCost} onChange={e=>setHistoricalCost(e.target.value)} className="w-full p-2 bg-slate-800 rounded"/><p className="text-xs text-slate-400">For today's sale, blank uses catalog cost if known. Backdated sales with blank cost have unknown profit. Backdated sales still reduce current stock.</p></div>
{/* Display Total Sale */}
<div className="text-slate-200 font-medium mt-2">
  Total Sale: <span className="text-green-400 font-bold">₱{totalSale.toFixed(2)}</span>
</div>

{/* Submit Button */}
<button
  type="submit" disabled={selling}
  className="w-full py-3 rounded-xl ss-primary"
>
  Submit
</button>

            </form>
          </div>
        </div>
      )}
    </div>
  );
};

export default HomePage;
