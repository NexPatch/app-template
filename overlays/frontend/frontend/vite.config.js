// Built into the image (the Dockerfile's node stage): the files land in
// app/ui/, which FastAPI serves at /ui/. No Node at run time.
import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

export default defineConfig({
  plugins: [react()],
  base: "/ui/",
  build: { outDir: "../app/ui", emptyOutDir: true },
  // npm run dev: the app's own routes from uvicorn on :8000.
  server: { proxy: { "/api": "http://127.0.0.1:8000", "/_kit": "http://127.0.0.1:8000", "/_brand": "http://127.0.0.1:8000" } },
});
