/**
 * 单条待办:展示 + 勾选。
 * 勾选使用 Relay 的乐观更新 (optimisticResponse):
 *   1. 点击 -> Relay 立刻把 optimisticResponse 写进 Store(界面马上变化)
 *   2. 后端返回 -> 用真实数据覆盖临时数据
 *   3. 后端失败 -> Relay 自动撤销临时数据(自动回滚)
 * 命名规则:
 *   Fragment: 文件名_属性名       => ActionItemRow_item
 *   Mutation: 文件名 + 任意 + Mutation => ActionItemRowToggleMutation
 */
import { useState } from "react";
import { graphql, useFragment, useMutation } from "react-relay";
import type { ActionItemRow_item$key } from "../__generated__/ActionItemRow_item.graphql";
import type { ActionItemRowToggleMutation } from "../__generated__/ActionItemRowToggleMutation.graphql";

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

  // commit 用来触发 mutation;isInFlight 表示请求是否还在路上
  const [commit, isInFlight] = useMutation<ActionItemRowToggleMutation>(graphql`
    mutation ActionItemRowToggleMutation($input: ToggleActionItemInput!) {
      toggleActionItem(input: $input) {
        # 只需要返回 id 和被修改的字段:Relay 按 id 找到 Store 里的同一条记录并更新,
        # 所有展示这条待办的组件会自动刷新
        actionItem {
          id
          isDone
        }
      }
    }
  `);

  // 失败提示文案;为空表示没有错误
  const [errorMessage, setErrorMessage] = useState("");

  function handleToggle() {
    setErrorMessage("");
    commit({
      variables: { input: { id: data.id } },
      // 乐观响应:假设后端成功,结果就是"状态取反"
      optimisticResponse: {
        toggleActionItem: {
          actionItem: { id: data.id, isDone: !data.isDone },
        },
      },
      // 请求完成(HTTP 成功)。GraphQL 业务错误(如"Action item not found")
      // 会出现在 errors 里,此时 response 里对应字段为 null,Relay 已自动回滚
      onCompleted: (_response, errors) => {
        if (errors && errors.length > 0) {
          setErrorMessage(errors.map((e) => e.message).join("; "));
        }
      },
      // 网络层失败(后端宕机、断网等),Relay 同样自动回滚
      onError: (err) => setErrorMessage(err.message),
    });
  }

  return (
    <li className="rounded-lg border border-slate-200 bg-white px-4 py-3">
      <div className="flex items-start gap-3">
        <input
          type="checkbox"
          checked={data.isDone}
          onChange={handleToggle}
          // 请求未返回前禁止再次点击:后端是"取反"语义,连点会造成状态与预期不一致
          disabled={isInFlight}
          className="mt-1 h-4 w-4 cursor-pointer"
        />
        <div>
          <p className={data.isDone ? "text-slate-400 line-through" : "text-slate-900"}>
            {data.description}
          </p>
          <p className="mt-1 text-xs text-slate-500">
            {data.assignee || "Unassigned"} · {data.dueDate ?? "No due date"}
          </p>
        </div>
      </div>
      {errorMessage && (
        <p className="mt-2 text-xs text-red-600">Could not update: {errorMessage}</p>
      )}
    </li>
  );
}
