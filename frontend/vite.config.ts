import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";
import relay from "vite-plugin-relay-lite";

export default defineConfig({
  plugins: [
    react(),
    tailwindcss(),
    relay({ codegen: false }),
  ],
  resolve: {
    // 强制把这些包解析到同一份，避免出现多个 React 副本
    dedupe: ["react", "react-dom"],
  },
  server: {
    host: true,
    port: 5173,
  },
});
