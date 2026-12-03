import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { RelayEnvironmentProvider } from "react-relay";
import { BrowserRouter } from "react-router-dom";
import App from "./App.tsx";
import "./index.css";
import { environment } from "./relay/environment";

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    {/* 把 Relay 环境注入整个组件树，所有 Relay hooks 都从这里取环境 */}
    <RelayEnvironmentProvider environment={environment}>
      <BrowserRouter>
        <App />
      </BrowserRouter>
    </RelayEnvironmentProvider>
  </StrictMode>,
);
