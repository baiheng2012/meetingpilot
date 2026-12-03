/**
 * Relay 环境：由"网络层 (Network)"和"缓存 (Store)"组成。
 * - Network：告诉 Relay 怎么把 GraphQL 请求发给后端
 * - Store：Relay 的本地缓存，按全局 id 把数据"规范化"存储，
 *   同一个对象在不同页面共享一份数据，更新一处，所有用到它的组件自动刷新
 */
import {
  Environment,
  Network,
  RecordSource,
  Store,
  type FetchFunction,
} from "relay-runtime";

// 后端地址；可通过 frontend/.env 里的 VITE_GRAPHQL_URL 覆盖（部署时会用到）
const GRAPHQL_URL: string =
  import.meta.env.VITE_GRAPHQL_URL ?? "http://localhost:8000/graphql/";

/** 网络层：Relay 每次需要数据时都会调用它。 */
const fetchGraphQL: FetchFunction = async (request, variables) => {
  const response = await fetch(GRAPHQL_URL, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    // request.text 是编译器生成的查询文本
    body: JSON.stringify({ query: request.text, variables }),
  });

  if (!response.ok) {
    throw new Error(`Network error: HTTP ${response.status}`);
  }

  const json = await response.json();

  // 没有任何数据且有错误：整个请求失败，抛出让 ErrorBoundary 处理。
  // 如果同时有 data 和 errors（部分字段失败），交给 Relay 正常处理。
  if (!json.data && Array.isArray(json.errors) && json.errors.length > 0) {
    throw new Error(
      json.errors.map((e: { message: string }) => e.message).join("; "),
    );
  }
  return json;
};

/** 全局唯一的 Relay 环境，在 main.tsx 里通过 Provider 注入整个应用。 */
export const environment = new Environment({
  network: Network.create(fetchGraphQL),
  store: new Store(new RecordSource()),
});
