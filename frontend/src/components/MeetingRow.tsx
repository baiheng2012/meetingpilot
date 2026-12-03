/**
 * 列表中的一行会议。
 * Relay 的核心思想"数据与组件同处一地 (colocation)"：
 * 组件用 Fragment 声明"我需要 meeting 的哪些字段"，
 * 父组件不需要知道，也无法读取这些字段（数据遮蔽 data masking）。
 *
 * 命名规则（编译器强制）：Fragment 名 = 文件名_属性名，即 MeetingRow_meeting
 */
import { graphql, useFragment } from "react-relay";
import { Link } from "react-router-dom";
import type { MeetingRow_meeting$key } from "../__generated__/MeetingRow_meeting.graphql";
import { StatusBadge } from "./StatusBadge";

interface Props {
  // $key 是 Relay 生成的"引用凭证"类型，父组件传下来，本组件用它读取真实数据
  meeting: MeetingRow_meeting$key;
}

export function MeetingRow({ meeting }: Props) {
  const data = useFragment(
    graphql`
      fragment MeetingRow_meeting on MeetingNode {
        id
        title
        status
        createdAt
      }
    `,
    meeting,
  );

  return (
    <li>
      <Link
        to={`/meetings/${encodeURIComponent(data.id)}`}
        className="flex items-center justify-between rounded-lg border border-slate-200 bg-white px-4 py-3 shadow-sm transition hover:border-indigo-300 hover:shadow"
      >
        <div>
          <p className="font-medium text-slate-900">{data.title}</p>
          <p className="text-xs text-slate-500">
            {new Date(data.createdAt).toLocaleString()}
          </p>
        </div>
        <StatusBadge status={data.status} />
      </Link>
    </li>
  );
}
