/**
 * 会议详情内容：展示摘要、决策、待办、转写原文。
 * - 状态为 PROCESSING 时，每 2 秒在后台拉取一次最新数据，直到不再处理中。
 * - 非处理中且有转写原文时，显示 Reprocess 按钮，可重新跑一遍 AI 管线。
 */
import { useEffect } from "react";
import {
  fetchQuery,
  graphql,
  useFragment,
  useMutation,
  useRelayEnvironment,
} from "react-relay";
import type { MeetingDetail_meeting$key } from "../__generated__/MeetingDetail_meeting.graphql";
import type { MeetingDetailPollQuery } from "../__generated__/MeetingDetailPollQuery.graphql";
import type { MeetingDetailReprocessMutation } from "../__generated__/MeetingDetailReprocessMutation.graphql";
import { ActionItemRow } from "./ActionItemRow";
import { StatusBadge } from "./StatusBadge";

// 轮询参数
const POLL_INTERVAL_MS = 2000;
const MAX_POLLS = 90; // 最多轮询 90 次（约 3 分钟），避免无限请求

/**
 * 轮询专用查询：fetchQuery 把结果写入 Relay Store，
 * 下面的 useFragment 订阅了同一条记录，界面自动更新，不会触发 Suspense 闪烁。
 * node 返回 Node 接口，所以 Fragment 展开必须加 @alias（新版 Relay 编译器要求）。
 * 命名规则：Query 名以文件名开头 => MeetingDetailPollQuery
 */
const pollQuery = graphql`
  query MeetingDetailPollQuery($id: ID!) {
    node(id: $id) {
      ...MeetingDetail_meeting @alias
    }
  }
`;

/**
 * 重新处理：后端把状态置为 PROCESSING 并重新入队。
 * 返回的 status 写入 Store，下面的轮询 effect 因 status 变化自动启动。
 */
const reprocessMutation = graphql`
  mutation MeetingDetailReprocessMutation($input: ReprocessMeetingInput!) {
    reprocessMeeting(input: $input) {
      meeting {
        id
        status
        errorMessage
      }
    }
  }
`;

export function MeetingDetail({ meeting }: { meeting: MeetingDetail_meeting$key }) {
  const data = useFragment(
    graphql`
      fragment MeetingDetail_meeting on MeetingNode {
        id
        title
        status
        summary
        errorMessage
        transcript
        createdAt
        decisions {
          edges {
            node {
              id
              text
            }
          }
        }
        actionItems {
          edges {
            node {
              id
              ...ActionItemRow_item
            }
          }
        }
      }
    `,
    meeting,
  );

  const environment = useRelayEnvironment();
  const [commitReprocess, isReprocessing] =
    useMutation<MeetingDetailReprocessMutation>(reprocessMutation);

  // 轮询：仅在 PROCESSING 时启动；状态变化后 effect 重新执行，条件不满足就自动停止
  useEffect(() => {
    if (data.status !== "PROCESSING") return;

    let count = 0;
    const timer = setInterval(() => {
      count += 1;
      if (count > MAX_POLLS) {
        clearInterval(timer);
        return;
      }
      fetchQuery<MeetingDetailPollQuery>(environment, pollQuery, { id: data.id }).subscribe({
        error: (err: Error) => console.error("Polling failed:", err),
      });
    }, POLL_INTERVAL_MS);

    // 清理函数：离开页面或状态变化时停掉定时器，避免内存泄漏和重复请求
    return () => clearInterval(timer);
  }, [data.status, data.id, environment]);

  // connection 里的 edges/node 都可能为 null，先过滤
  const decisions = (data.decisions?.edges ?? []).flatMap((e) => (e?.node ? [e.node] : []));
  const actionItems = (data.actionItems?.edges ?? []).flatMap((e) => (e?.node ? [e.node] : []));

  return (
    <div className="space-y-6">
      <div className="flex items-start justify-between">
        <div>
          <h2 className="text-2xl font-semibold text-slate-900">{data.title}</h2>
          <p className="text-sm text-slate-500">{new Date(data.createdAt).toLocaleString()}</p>
        </div>
        <div className="flex items-center gap-3">
          {/* 处理中不显示按钮，避免重复入队；没有转写原文则无可处理 */}
          {data.status !== "PROCESSING" && data.transcript && (
            <button
              onClick={() => commitReprocess({ variables: { input: { id: data.id } } })}
              disabled={isReprocessing}
              className="rounded-lg border border-slate-300 bg-white px-3 py-1 text-sm text-slate-700 hover:bg-slate-50 disabled:opacity-50"
            >
              {isReprocessing ? "Starting..." : "Reprocess"}
            </button>
          )}
          <StatusBadge status={data.status} />
        </div>
      </div>

      {/* 失败：显示原因 */}
      {data.status === "FAILED" && (
        <div className="rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-red-700">
          Processing failed: {data.errorMessage || "Unknown error"}
        </div>
      )}

      {/* 处理中：提示正在自动刷新 */}
      {data.status === "PROCESSING" && (
        <div className="rounded-lg border border-amber-200 bg-amber-50 p-4 text-sm text-amber-700">
          Processing your meeting. This page refreshes automatically.
        </div>
      )}

      {data.summary && (
        <section>
          <h3 className="mb-2 font-semibold text-slate-800">Summary</h3>
          <p className="whitespace-pre-wrap rounded-lg bg-white p-4 text-slate-700 shadow-sm">
            {data.summary}
          </p>
        </section>
      )}

      {decisions.length > 0 && (
        <section>
          <h3 className="mb-2 font-semibold text-slate-800">Decisions</h3>
          <ul className="list-inside list-disc space-y-1 rounded-lg bg-white p-4 text-slate-700 shadow-sm">
            {decisions.map((d) => (
              <li key={d.id}>{d.text}</li>
            ))}
          </ul>
        </section>
      )}

      {actionItems.length > 0 && (
        <section>
          <h3 className="mb-2 font-semibold text-slate-800">Action items</h3>
          <ul className="space-y-2">
            {actionItems.map((item) => (
              <ActionItemRow key={item.id} item={item} />
            ))}
          </ul>
        </section>
      )}

      {/* 原文默认折叠，避免页面过长 */}
      {data.transcript && (
        <details className="rounded-lg border border-slate-200 bg-white p-4">
          <summary className="cursor-pointer font-medium text-slate-700">Transcript</summary>
          <pre className="mt-3 whitespace-pre-wrap text-sm text-slate-600">{data.transcript}</pre>
        </details>
      )}
    </div>
  );
}
