/**
 * 会议列表 + "加载更多"。
 * usePaginationFragment 封装了 Relay 的游标分页：
 * loadNext(10) 会自动带上上一页的 endCursor，并把新数据追加进同一个列表。
 */
import { graphql, usePaginationFragment } from "react-relay";
import type { MeetingList_query$key } from "../__generated__/MeetingList_query.graphql";
import type { MeetingListPaginationQuery } from "../__generated__/MeetingListPaginationQuery.graphql";
import { MeetingRow } from "./MeetingRow";

export function MeetingList({ query }: { query: MeetingList_query$key }) {
  const { data, loadNext, hasNext, isLoadingNext } = usePaginationFragment<
    MeetingListPaginationQuery,
    MeetingList_query$key
  >(
    graphql`
      fragment MeetingList_query on Query
      @refetchable(queryName: "MeetingListPaginationQuery")
      @argumentDefinitions(
        count: { type: "Int", defaultValue: 10 }
        cursor: { type: "String" }
      ) {
        # @connection 告诉 Relay：这是一个分页列表。
        # key 是缓存里的标识，之后"新建会议后把它插入列表"会用到
        meetings(first: $count, after: $cursor)
          @connection(key: "MeetingList_meetings") {
          edges {
            node {
              id
              ...MeetingRow_meeting
            }
          }
        }
      }
    `,
    query,
  );

  // edges 和 node 在 schema 里都是可空的，这里过滤掉空值
  const nodes = (data.meetings?.edges ?? []).flatMap((edge) =>
    edge?.node ? [edge.node] : [],
  );

  if (nodes.length === 0) {
    return (
      <p className="rounded-lg border border-dashed border-slate-300 p-8 text-center text-slate-500">
        No meetings yet.
      </p>
    );
  }

  return (
    <div>
      <ul className="space-y-2">
        {nodes.map((node) => (
          <MeetingRow key={node.id} meeting={node} />
        ))}
      </ul>

      {hasNext && (
        <button
          onClick={() => loadNext(10)}
          disabled={isLoadingNext}
          className="mt-4 w-full rounded-lg border border-slate-300 bg-white py-2 text-sm text-slate-700 hover:bg-slate-50 disabled:opacity-50"
        >
          {isLoadingNext ? "Loading..." : "Load more"}
        </button>
      )}
    </div>
  );
}
