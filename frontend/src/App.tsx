/** 应用外壳:顶部导航 + 路由。 */
import { Suspense } from "react";
import { Link, Route, Routes } from "react-router-dom";
import { ErrorBoundary } from "./components/ErrorBoundary";
import { AskPage } from "./pages/AskPage";
import { MeetingDetailPage } from "./pages/MeetingDetailPage";
import { MeetingListPage } from "./pages/MeetingListPage";

export default function App() {
  return (
    <div className="min-h-screen bg-slate-50">
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-3xl items-center justify-between px-4 py-3">
          <Link to="/" className="text-lg font-bold text-indigo-600">
            MeetingPilot
          </Link>
          <nav className="flex gap-4 text-sm text-slate-600">
            <Link to="/" className="hover:text-indigo-600">Meetings</Link>
            <Link to="/ask" className="hover:text-indigo-600">Ask</Link>
          </nav>
        </div>
      </header>

      <main className="mx-auto max-w-3xl px-4 py-6">
        <ErrorBoundary>
          <Suspense fallback={<p className="text-slate-500">Loading...</p>}>
            <Routes>
              <Route path="/" element={<MeetingListPage />} />
              <Route path="/meetings/:id" element={<MeetingDetailPage />} />
              <Route path="/ask" element={<AskPage />} />
            </Routes>
          </Suspense>
        </ErrorBoundary>
      </main>
    </div>
  );
}
