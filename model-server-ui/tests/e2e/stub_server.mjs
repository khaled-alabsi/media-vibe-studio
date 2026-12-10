// A stub model server for developing the page by hand when the live one lacks an endpoint or a model:
//   node tests/e2e/stub_server.mjs [port]            (default 8798)
//   MODEL_SERVER_URL=http://127.0.0.1:8798 npm run dev
// It answers with the same fake answers the browser tests use.
import http from "node:http";
import {createFakeApi} from "./fake_api.js";

const port = Number(process.argv[2] ?? 8798);
const api = createFakeApi();

http.createServer((request, response) => {
  const chunkList = [];
  request.on("data", (chunk) => chunkList.push(chunk));
  request.on("end", () => {
    const url = new URL(request.url, `http://127.0.0.1:${port}`);
    const reply = api.handle({
      method: request.method, path: url.pathname.replace(/^\/v1/, ""), search: url.search, bodyText: Buffer.concat(chunkList).toString("latin1"),
    });
    response.writeHead(reply.status, {"Content-Type": reply.contentType});
    response.end(reply.body);
  });
}).listen(port, "127.0.0.1", () => console.log(`stub model server on http://127.0.0.1:${port}`));
