/**
 * 会议详情页：从 URL 取出会议的全局 ID，用 node(id:) 查询。
 * node 是 Relay 规范的通用入口：给任何对象的全局 ID，都能取回它。
 */
import { graphql, useLazyLoadQuery } from "react-relay";
import { Link, useParams } from "react-router-dom";
import type { MeetingDetailPageQuery } from "../__generated__/MeetingDetailPageQuery.graphql";
import { MeetingDetail } from "../components/MeetingDetail";

// 内层组件：只有在拿到 id 之后才调用 Hook（Hook 不能放在条件分支里）
function MeetingDetailLoader({ id }: { id: string }) {
  const data = useLazyLoadQuery<MeetingDetailPageQuery>(
    graphql`
      query MeetingDetailPageQuery($id: ID!) {
        node(id: $id) {
          ...MeetingDetail_meeting @alias
        }
      }
    `,
    { id },
    { fetchPolicy: "store-and-network" },
  );

  // 加了 @alias 后,Fragment 引用挂在 node.MeetingDetail_meeting 上;
  // 如果该 id 不是会议(或不存在),这个属性为 undefined
  const meeting = data.node?.MeetingDetail_meeting;
  if (!meeting) {
    return <p className="text-slate-500">Meeting not found.</p>;
  }
  return <MeetingDetail meeting={meeting} />;
}
 
  // id 不存在或不是会议：node 返回 null
  //if (!data.node) {
  //  return <p className="text-slate-500">Meeting not found.</p>;
  //}
  //return <MeetingDetail meeting={data.node} />;
//}

export function MeetingDetailPage() {
  // react-router 会自动对 URL 参数解码，拿到的就是原始的 Base64 ID
  const { id } = useParams<{ id: string }>();

  return (
    <div>
      <Link to="/" className="mb-4 inline-block text-sm text-indigo-600 hover:underline">
        &larr; All meetings
      </Link>
      {id ? <MeetingDetailLoader id={id} /> : <p>Invalid URL.</p>}
    </div>
  );
}
