import {defineConfig} from "vite";
import react from "@vitejs/plugin-react";
const target="http://127.0.0.1:5000";
export default defineConfig({
 plugins:[react()],
 server:{host:"127.0.0.1",port:3000,strictPort:true,proxy:{"/api":{target,changeOrigin:true},"/add_sales":{target,changeOrigin:true},"/add_product_sales":{target,changeOrigin:true}}},
 build:{outDir:"build",emptyOutDir:true},
});
