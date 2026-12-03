/**
 * 单条待办。用 Fragment 声明自己需要的字段（数据与组件共置）。
 * 本步只读展示；5.4 会加上"勾选"mutation 和乐观更新。
 * Fragment 命名规则：文件名_属性名 => ActionItemRow_item
 */
import { graphql, useFragment } from "react-relay";
import type { ActionItemRow_item$key } from "../__generated__/ActionItemRow_item.graphql";

export function ActionItemRow({ item }: { item: ActionItemRow_item$key }) {
  const data = useFragment(
    graphql`
      fragment ActionItemRow_item on ActionItemNode {
        id
        description
        assignee
        dueDate
        isDone
      }
    `,
    item,
  );

  return (
    <li className="flex items-start gap-3 rounded-lg border border-slate-200 bg-white px-4 py-3">
      {/* readOnly：只展示状态，不能点击 */}
      <input type="checkbox" checked={data.isDone} readOnly className="mt-1" />
      <div>
        <p className={data.isDone ? "text-slate-400 line-through" : "text-slate-900"}>
          {data.description}
        </p>
        <p className="mt-1 text-xs text-slate-500">
          {/* 空字符串/null 都显示为 Unassigned / No due date */}
          {data.assignee || "Unassigned"} · {data.dueDate ?? "No due date"}
        </p>
      </div>
    </li>
  );
}
