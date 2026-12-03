/**
 * 会议列表页：页面级组件负责发起 Query，
 * 具体要哪些字段由子组件的 Fragment 决定，这里只"展开"它们。
 * 命名规则：Query 名 = 文件名 + Query
 */
import { graphql, useLazyLoadQuery } from "react-relay";
import type { MeetingListPageQuery } from "../__generated__/MeetingListPageQuery.graphql";
import { MeetingList } from "../components/MeetingList";

export function MeetingListPage() {
  const data = useLazyLoadQuery<MeetingListPageQuery>(
    graphql`
      query MeetingListPageQuery {
        ...MeetingList_query
      }
    `,
    {},
    // 先显示缓存，同时后台重新请求，保证返回此页时数据是新的
    { fetchPolicy: "store-and-network" },
  );

  return (
    <div>
      <h2 className="mb-4 text-xl font-semibold text-slate-800">Meetings</h2>
      <MeetingList query={data} />
    </div>
  );
}
