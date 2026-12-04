/**
 * 跨会议提问面板:输入问题 -> askQuestion mutation -> 显示回答和来源。
 * 后端用 mutation 而不是 query,避免缓存/预取意外触发付费模型调用。
 * 命名规则:Mutation 名以文件名开头 => AskPanelMutation
 */
import { useState } from "react";
import { graphql, useMutation } from "react-relay";
import { Link } from "react-router-dom";
import type { AskPanelMutation } from "../__generated__/AskPanelMutation.graphql";

// 只保存界面需要的结果;来源没有 id,Relay 不会把它们规范化进缓存,所以自己存 state
interface Result {
  answer: string;
  sources: { meetingId: string; meetingTitle: string; text: string; distance: number }[];
}

export function AskPanel() {
  const [question, setQuestion] = useState("");
  const [result, setResult] = useState<Result | null>(null);
  const [errorMessage, setErrorMessage] = useState("");

  const [commit, isInFlight] = useMutation<AskPanelMutation>(graphql`
    mutation AskPanelMutation($input: AskQuestionInput!) {
      askQuestion(input: $input) {
        answer
        sources {
          meetingId
          meetingTitle
          text
          distance
        }
      }
    }
  `);

  function handleSubmit(event: React.FormEvent) {
    event.preventDefault();
    setErrorMessage("");
    commit({
      variables: { input: { question: question.trim() } },
      onCompleted: (response, errors) => {
        if (errors && errors.length > 0) {
          setErrorMessage(errors.map((e) => e.message).join("; "));
          return;
        }
        const payload = response.askQuestion;
        setResult({
          answer: payload?.answer ?? "",
          // 列表和元素在 schema 里都可空,先过滤再收窄类型
          sources: (payload?.sources ?? []).flatMap((s) =>
            s && s.meetingId && s.meetingTitle && s.text != null && s.distance != null
              ? [{ meetingId: s.meetingId, meetingTitle: s.meetingTitle, text: s.text, distance: s.distance }]
              : [],
          ),
        });
      },
      onError: (err) => setErrorMessage(err.message),
    });
  }

  return (
    <div className="space-y-6">
      <form onSubmit={handleSubmit} className="flex gap-2">
        <input
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
          placeholder="e.g. What did we decide about the price?"
          className="flex-1 rounded border border-slate-300 px-3 py-2 text-sm"
        />
        <button
          type="submit"
          disabled={isInFlight || !question.trim()}
          className="rounded-lg bg-indigo-600 px-4 py-2 text-sm text-white hover:bg-indigo-700 disabled:opacity-50"
        >
          {isInFlight ? "Searching..." : "Ask"}
        </button>
      </form>

      {errorMessage && <p className="text-sm text-red-600">{errorMessage}</p>}

      {result && (
        <div className="space-y-4">
          <section>
            <h3 className="mb-2 font-semibold text-slate-800">Answer</h3>
            <p className="whitespace-pre-wrap rounded-lg bg-white p-4 text-slate-700 shadow-sm">
              {result.answer}
            </p>
          </section>

          {result.sources.length > 0 && (
            <section>
              <h3 className="mb-2 font-semibold text-slate-800">Sources</h3>
              <ul className="space-y-2">
                {result.sources.map((s, i) => (
                  <li key={`${s.meetingId}-${i}`} className="rounded-lg border border-slate-200 bg-white p-3">
                    <div className="flex items-center justify-between">
                      {/* 点击来源跳到对应会议详情 */}
                      <Link
                        to={`/meetings/${encodeURIComponent(s.meetingId)}`}
                        className="font-medium text-indigo-600 hover:underline"
                      >
                        [{i + 1}] {s.meetingTitle}
                      </Link>
                      {/* 距离越小越相关 */}
                      <span className="text-xs text-slate-500">distance {s.distance.toFixed(2)}</span>
                    </div>
                    <p className="mt-2 line-clamp-3 whitespace-pre-wrap text-sm text-slate-600">{s.text}</p>
                  </li>
                ))}
              </ul>
            </section>
          )}
        </div>
      )}
    </div>
  );
}
