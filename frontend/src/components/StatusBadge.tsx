/** 会议状态徽章：不同状态用不同颜色，PROCESSING 带脉冲动画。 */

// 与后端 Meeting.Status 对应；"%future added value" 是 Relay 为枚举预留的未知值
type Status = "CREATED" | "PROCESSING" | "READY" | "FAILED" | "%future added value";

const STYLES: Record<string, string> = {
  CREATED: "bg-slate-100 text-slate-600",
  PROCESSING: "bg-amber-100 text-amber-700 animate-pulse",
  READY: "bg-emerald-100 text-emerald-700",
  FAILED: "bg-red-100 text-red-700",
};

export function StatusBadge({ status }: { status: Status }) {
  return (
    <span
      className={`rounded-full px-2.5 py-0.5 text-xs font-medium ${
        STYLES[status] ?? "bg-slate-100 text-slate-600"
      }`}
    >
      {status.toLowerCase()}
    </span>
  );
}
