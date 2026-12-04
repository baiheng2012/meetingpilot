/** 提问页:只是给 AskPanel 加一个标题。 */
import { AskPanel } from "../components/AskPanel";

export function AskPage() {
  return (
    <div>
      <h2 className="mb-4 text-xl font-semibold text-slate-800">Ask your meetings</h2>
      <AskPanel />
    </div>
  );
}
