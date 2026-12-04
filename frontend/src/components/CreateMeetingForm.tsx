/**
 * 创建会议表单。
 * 关键点:mutation 返回新会议后,用 @prependNode 让 Relay 自动把它插入
 * 列表连接(connection)的最前面,列表无需重新请求就能显示新会议。
 * 命名规则:Mutation 名以文件名开头 => CreateMeetingFormMutation
 */
import { useState } from "react";
import { graphql, useMutation } from "react-relay";
import { useNavigate } from "react-router-dom";
import { ConnectionHandler, ROOT_ID } from "relay-runtime";
import type { CreateMeetingFormMutation } from "../__generated__/CreateMeetingFormMutation.graphql";

export function CreateMeetingForm() {
  const navigate = useNavigate();
  const [title, setTitle] = useState("");
  const [transcript, setTranscript] = useState("");
  const [errorMessage, setErrorMessage] = useState("");

  const [commit, isInFlight] = useMutation<CreateMeetingFormMutation>(graphql`
    mutation CreateMeetingFormMutation($input: CreateMeetingInput!, $connections: [ID!]!) {
      createMeeting(input: $input) {
        # @prependNode:把返回的 meeting 包装成 edge,插入 connections 指定的列表开头
        # edgeTypeName 必须与 schema 中的边类型名一致
        meeting @prependNode(connections: $connections, edgeTypeName: "MeetingNodeEdge") {
          id
          # 列表行需要的字段由 MeetingRow 自己声明,这里只展开
          ...MeetingRow_meeting
        }
      }
    }
  `);

  function handleSubmit(event: React.FormEvent) {
    event.preventDefault();
    setErrorMessage("");

    // 列表的 connection 挂在根节点上,key 要与 MeetingList 里 @connection(key: ...) 一致
    const connectionId = ConnectionHandler.getConnectionID(ROOT_ID, "MeetingList_meetings");

    commit({
      variables: {
        input: { title: title.trim(), transcript },
        connections: [connectionId],
      },
      onCompleted: (response, errors) => {
        if (errors && errors.length > 0) {
          setErrorMessage(errors.map((e) => e.message).join("; "));
          return;
        }
        const newId = response.createMeeting?.meeting?.id;
        setTitle("");
        setTranscript("");
        // 跳到详情页:新会议处于 PROCESSING,详情页会自动轮询到 READY
        if (newId) navigate(`/meetings/${encodeURIComponent(newId)}`);
      },
      onError: (err) => setErrorMessage(err.message),
    });
  }

  return (
    <form
      onSubmit={handleSubmit}
      className="mb-8 space-y-3 rounded-lg border border-slate-200 bg-white p-4 shadow-sm"
    >
      <h2 className="font-semibold text-slate-800">New meeting</h2>
      <input
        value={title}
        onChange={(e) => setTitle(e.target.value)}
        placeholder="Title"
        className="w-full rounded border border-slate-300 px-3 py-2 text-sm"
      />
      <textarea
        value={transcript}
        onChange={(e) => setTranscript(e.target.value)}
        placeholder="Paste the meeting transcript here (e.g. Alice: ...)"
        rows={6}
        className="w-full rounded border border-slate-300 px-3 py-2 text-sm"
      />
      {errorMessage && <p className="text-sm text-red-600">{errorMessage}</p>}
      <button
        type="submit"
        disabled={isInFlight || !title.trim()}
        className="rounded-lg bg-indigo-600 px-4 py-2 text-sm text-white hover:bg-indigo-700 disabled:opacity-50"
      >
        {isInFlight ? "Creating..." : "Create & analyze"}
      </button>
    </form>
  );
}
