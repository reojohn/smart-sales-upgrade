// src/redux/dashboardSlice.js
import { createSlice, createAsyncThunk } from "@reduxjs/toolkit";

// -----------------------------
// Async thunk to fetch dashboard sales data
// -----------------------------
export const fetchDashboardData = createAsyncThunk(
  "dashboard/fetchData",
  async () => {
    const response = await fetch("/api/dashboard");
    if (!response.ok) throw new Error("Dashboard request failed");
    return await response.json();
  }
);

// -----------------------------
// Create dashboard slice
// -----------------------------
const dashboardSlice = createSlice({
  name: "dashboard",
  initialState: {
    months: [],           // Array of month labels
    sales: [],            // Array of sales numbers
    prediction: null,        // Predicted sales for next month
    recommendation: "",   // Recommendation based on prediction
    status: "idle",       // Status of async fetch: idle | loading | succeeded | failed
    error: null,          // Stores any error message from fetch
  },
  reducers: {}, // No regular reducers, only using async thunks here
  extraReducers: (builder) => {
    builder
      // -----------------------------
      // Pending state: set loading
      // -----------------------------
      .addCase(fetchDashboardData.pending, (state) => {
        state.status = "loading";
      })

      // -----------------------------
      // Fulfilled state: store fetched data
      // -----------------------------
      .addCase(fetchDashboardData.fulfilled, (state, action) => {
        state.status = "succeeded";
        state.months = action.payload.months;
        state.sales = action.payload.sales;
        state.prediction = action.payload.prediction;
        state.recommendation = action.payload.recommendation;
      })

      // -----------------------------
      // Rejected state: store error
      // -----------------------------
      .addCase(fetchDashboardData.rejected, (state, action) => {
        state.status = "failed";
        state.error = action.error.message;
      });
  },
});

// Export the reducer for store configuration
export default dashboardSlice.reducer;
