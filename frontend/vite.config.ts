import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

// Local and Kubernetes builds keep the same-origin proxy.
const api = process.env.VITE_API_ORIGIN || "";
if (api && (!api.startsWith("https://") || new URL(api).origin !== api)) {
  throw new Error("VITE_API_ORIGIN must be an HTTPS origin without a path or credentials");
}
const target = process.env.SMARTRECRUIT_API_URL || "http://127.0.0.1:18080";
const proxy = { "/api": { target, changeOrigin: true } };
export default defineConfig({
  define: {
    "import.meta.env.PUBLIC_DEMO": JSON.stringify(process.env.VERCEL === "1" && !api),
  },
  plugins: [react()],
  server: { host: "127.0.0.1", port: 5173, strictPort: true, proxy },
  preview: { host: "127.0.0.1", port: 5173, strictPort: true, proxy },
});
