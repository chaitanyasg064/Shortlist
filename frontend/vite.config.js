import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// In development the React app proxies /api to the FastAPI backend, so there
// are no CORS problems and the same relative URLs work everywhere.
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      "/api": process.env.VITE_BACKEND_URL || "http://127.0.0.1:8000",
    },
  },
});
