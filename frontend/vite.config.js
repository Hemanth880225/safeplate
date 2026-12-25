import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

export default defineConfig({
  plugins: [react()],
  // While developing with "npm run dev", send API calls to FastAPI.
  server: { proxy: { "/api": "http://127.0.0.1:8000" } },
});
