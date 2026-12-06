import { configureStore } from "@reduxjs/toolkit";
import productsReducer from "./productsSlice";
import dashboardReducer from "./dashboardSlice";
export default configureStore({ reducer: { dashboard: dashboardReducer, products: productsReducer } });
