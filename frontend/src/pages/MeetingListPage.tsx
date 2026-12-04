/**
 * 会议列表页:顶部是创建表单,下面是分页列表。
 */
import { graphql, useLazyLoadQuery } from "react-relay";
import type { MeetingListPageQuery } from "../__generated__/MeetingListPageQuery.graphql";
import { CreateMeetingForm } from "../components/CreateMeetingForm";
import { MeetingList } from "../components/MeetingList";

export function MeetingListPage() {
  const data = useLazyLoadQuery<MeetingListPageQuery>(
    graphql`
      query MeetingListPageQuery {
        ...MeetingList_query
      }
    `,
    {},
    { fetchPolicy: "store-and-network" },
  );

  return (
    <div>
      <CreateMeetingForm />
      <h2 className="mb-4 text-xl font-semibold text-slate-800">Meetings</h2>
      <MeetingList query={data} />
    </div>
  );
}
