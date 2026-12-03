/** 应用外壳：顶部导航 + 路由。 */
import { Suspense } from "react";
import { Link, Route, Routes } from "react-router-dom";
import { ErrorBoundary } from "./components/ErrorBoundary";
import { MeetingListPage } from "./pages/MeetingListPage";
import { MeetingDetailPage } from "./pages/MeetingDetailPage";

export default function App() {
  return (
    <div className="min-h-screen bg-slate-50">
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-3xl items-center px-4 py-3">
          <Link to="/" className="text-lg font-bold text-indigo-600">
            MeetingPilot
          </Link>
        </div>
      </header>

      <main className="mx-auto max-w-3xl px-4 py-6">
        {/* ErrorBoundary 接住报错；Suspense 在数据加载期间显示占位 */}
        <ErrorBoundary>
          <Suspense fallback={<p className="text-slate-500">Loading...</p>}>
            <Routes>
              <Route path="/" element={<MeetingListPage />} />
              <Route path="/meetings/:id" element={<MeetingDetailPage />} />
            </Routes>
          </Suspense>
        </ErrorBoundary>
      </main>
    </div>
  );
}
