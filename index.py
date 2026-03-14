#默认端口为8000，可以直接使用localhost:8000在浏览器访问
#本人环境：python3.13+（其它版本不知道能不能用）；
#         dashscope1.25.13（其它版本不知道能不能用）
#        适用于阿里云百炼控制台应用api调用       
import os
from http import HTTPStatus
from dashscope import Application
try:
    response = Application.call(
        # 若没有配置环境变量，
        # 可用百炼API Key将下行替换为：api_key="sk-xxx"。
        # 但不建议在生产环境中直接将API Key硬编码到代码中，
        # 以减少API Key泄露风险。
        api_key='', # 填写api
        app_id='',# 替换为实际的应用 ID
        prompt='你是谁？')

    if response.status_code != HTTPStatus.OK:
        print(f'request_id={response.request_id}')
        print(f'code={response.status_code}')
        print(f'message={response.message}')
        print(f'请参考文档：https://help.aliyun.com/zh/model-studio/developer-reference/error-code')
    else:
        print(response.output.text)
except Exception as e:
    print(f'示例调用失败：{e}')

import ast
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

INDEX_HTML = """<!doctype html>
<html lang=\"zh-CN\">
<head>
  <meta charset=\"utf-8\" />
  <meta name=\"viewport\" content=\"width=device-width, initial-scale=1\" />
  <title>Local Chat</title>
  <style>
    :root {
      --font-size: clamp(14px, 1.2vw + 0.5rem, 18px);
      --gap: clamp(8px, 1.2vw, 14px);
    }
    * { box-sizing: border-box; }
    html, body { height: 100%; }
    body {
      margin: 0;
      font-family: "Segoe UI", Tahoma, Arial, sans-serif;
      font-size: var(--font-size);
      line-height: 1.4;
      -webkit-text-size-adjust: 100%;
    }
    #app {
      display: flex;
      flex-direction: column;
      height: 100vh;
      padding: var(--gap);
      gap: var(--gap);
    }
    #chat {
      flex: 1;
      border: 1px solid #ccc;
      padding: var(--gap);
      overflow-y: auto;
    }
    .msg { margin: 0 0 var(--gap) 0; }
    .msg .label { font-weight: 600; margin: 0 0 4px 0; }
    .msg .content { word-break: break-word; }
    .msg .content p { margin: 0 0 8px 0; }
    .msg .content h1,
    .msg .content h2,
    .msg .content h3,
    .msg .content h4,
    .msg .content h5,
    .msg .content h6 { margin: 8px 0 6px 0; }
    .msg .content ul { margin: 6px 0 6px 1.2em; padding: 0; }
    .msg .content li { margin: 0 0 4px 0; }
    .msg .content blockquote {
      margin: 6px 0;
      padding-left: 10px;
      border-left: 3px solid #ccc;
      color: #555;
    }
    .msg .content code {
      background: #f0f0f0;
      padding: 0 4px;
      border-radius: 4px;
    }
    .msg .content pre {
      background: #f5f5f5;
      padding: 8px;
      border-radius: 6px;
      overflow-x: auto;
      margin: 6px 0;
    }
    .msg .content pre code {
      background: transparent;
      padding: 0;
    }
    #inputRow {
      display: flex;
      gap: var(--gap);
    }
    #message {
      flex: 1;
      min-height: 3.2em;
      resize: vertical;
      font: inherit;
    }
    #send {
      min-width: 6rem;
      font: inherit;
    }
    @media (min-resolution: 2dppx) {
      :root { --font-size: clamp(15px, 1.1vw + 0.6rem, 19px); }
    }
    @media (max-resolution: 1.25dppx) {
      :root { --font-size: clamp(13px, 1.3vw + 0.4rem, 17px); }
    }
  </style>
</head>
<body>
  <div id=\"app\">
    <div id=\"chat\" aria-live=\"polite\"></div>
    <div id=\"inputRow\">
      <textarea id=\"message\" placeholder=\"输入消息，回车发送，Shift+Enter 换行\"></textarea>
      <button id=\"send\">发送</button>
    </div>
  </div>

  <script>
    const chat = document.getElementById("chat");
    const messageEl = document.getElementById("message");
    const sendBtn = document.getElementById("send");

    function escapeHtml(str) {
      return str
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/\"/g, "&quot;")
        .replace(/'/g, "&#39;");
    }

    function inlineMarkdown(text) {
      let t = text;
      t = t.replace(/`([^`]+)`/g, "<code>$1</code>");
      t = t.replace(/\\*\\*([^*]+)\\*\\*/g, "<strong>$1</strong>");
      t = t.replace(/\\*([^*]+)\\*/g, "<em>$1</em>");
      return t;
    }

    function renderMarkdown(md) {
      const lines = md.replace(/\\r\\n/g, \"\\n\").split(\"\\n\");
      let out = [];
      let inCode = false;
      let inList = false;

      for (const rawLine of lines) {
        const line = rawLine;

        if (line.trim().startsWith(\"```\")) {
          if (!inCode) {
            if (inList) {
              out.push(\"</ul>\");
              inList = false;
            }
            inCode = true;
            out.push(\"<pre><code>\");
          } else {
            inCode = false;
            out.push(\"</code></pre>\");
          }
          continue;
        }

        if (inCode) {
          out.push(escapeHtml(line));
          continue;
        }

        const listMatch = line.match(/^\\s*[-*+]\\s+(.*)$/);
        if (listMatch) {
          if (!inList) {
            out.push(\"<ul>\");
            inList = true;
          }
          const item = inlineMarkdown(escapeHtml(listMatch[1]));
          out.push(\"<li>\" + item + \"</li>\");
          continue;
        } else if (inList) {
          out.push(\"</ul>\");
          inList = false;
        }

        const headingMatch = line.match(/^\\s*(#{1,6})\\s+(.*)$/);
        if (headingMatch) {
          const level = headingMatch[1].length;
          const text = inlineMarkdown(escapeHtml(headingMatch[2]));
          out.push(\"<h\" + level + \">\" + text + \"</h\" + level + \">\");
          continue;
        }

        const quoteMatch = line.match(/^\\s*>\\s?(.*)$/);
        if (quoteMatch) {
          const text = inlineMarkdown(escapeHtml(quoteMatch[1]));
          out.push(\"<blockquote>\" + text + \"</blockquote>\");
          continue;
        }

        if (line.trim() === \"\") {
          out.push(\"\");
          continue;
        }

        const text = inlineMarkdown(escapeHtml(line));
        out.push(\"<p>\" + text + \"</p>\");
      }

      if (inList) {
        out.push(\"</ul>\");
      }
      if (inCode) {
        out.push(\"</code></pre>\");
      }

      return out.join(\"\\n\");
    }

    function append(role, text) {
      const div = document.createElement(\"div\");
      div.className = \"msg \" + role;

      const label = document.createElement(\"div\");
      label.className = \"label\";
      label.textContent = role === \"user\" ? \"你\" : \"AI\";

      const content = document.createElement(\"div\");
      content.className = \"content\";
      content.innerHTML = renderMarkdown(text);

      div.appendChild(label);
      div.appendChild(content);
      chat.appendChild(div);
      chat.scrollTop = chat.scrollHeight;
    }

    async function sendMessage() {
      const text = messageEl.value.trim();
      if (!text) return;
      append("user", text);
      messageEl.value = "";
      sendBtn.disabled = true;
      try {
        const res = await fetch("/api/chat", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ message: text })
        });
        const data = await res.json();
        if (!res.ok) {
          append("assistant", data.error || "请求失败");
        } else {
          append("assistant", data.reply || "");
        }
      } catch (err) {
        append("assistant", "网络错误");
      } finally {
        sendBtn.disabled = false;
        messageEl.focus();
      }
    }

    sendBtn.addEventListener("click", sendMessage);
    messageEl.addEventListener("keydown", (e) => {
      if (e.key === "Enter" && !e.shiftKey) {
        e.preventDefault();
        sendMessage();
      }
    });
  </script>
</body>
</html>
"""


def _extract_credentials_from_self(path):
    try:
        with open(path, "r", encoding="utf-8") as f:
            tree = ast.parse(f.read(), filename=path)
    except FileNotFoundError:
        return None, None

    api_key = None
    app_id = None

    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        func = node.func
        if not (isinstance(func, ast.Attribute) and func.attr == "call"):
            continue
        if isinstance(func.value, ast.Name) and func.value.id != "Application":
            continue
        for kw in node.keywords:
            if kw.arg == "api_key" and isinstance(kw.value, ast.Constant) and isinstance(kw.value.value, str):
                api_key = kw.value.value
            elif kw.arg == "app_id" and isinstance(kw.value, ast.Constant) and isinstance(kw.value.value, str):
                app_id = kw.value.value
        if api_key and app_id:
            return api_key, app_id

    return api_key, app_id


def load_credentials():
    api_key = os.getenv("DASHSCOPE_API_KEY")
    app_id = os.getenv("DASHSCOPE_APP_ID")

    if not api_key or not app_id:
        file_key, file_app_id = _extract_credentials_from_self(__file__)
        api_key = api_key or file_key
        app_id = app_id or file_app_id

    return api_key, app_id


API_KEY, APP_ID = load_credentials()


def call_model(prompt):
    if not API_KEY or not APP_ID:
        return None, "Missing api_key or app_id. Set DASHSCOPE_API_KEY and DASHSCOPE_APP_ID, or keep them in RUIJIE.py."

    try:
        response = Application.call(
            api_key=API_KEY,
            app_id=APP_ID,
            prompt=prompt,
        )
    except Exception:
        return None, "网络错误"

    if response.status_code != HTTPStatus.OK:
        return None, "网络错误"

    return response.output.text, None


class Handler(BaseHTTPRequestHandler):
    def _send(self, status, body, content_type):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path in ("/", "/index.html"):
            body = INDEX_HTML.encode("utf-8")
            self._send(HTTPStatus.OK, body, "text/html; charset=utf-8")
            return

        if self.path == "/health":
            self._send(HTTPStatus.OK, b"ok", "text/plain; charset=utf-8")
            return

        if self.path == "/favicon.ico":
            self._send(HTTPStatus.NO_CONTENT, b"", "text/plain; charset=utf-8")
            return

        self._send(HTTPStatus.NOT_FOUND, b"Not Found", "text/plain; charset=utf-8")

    def do_POST(self):
        if self.path != "/api/chat":
            self._send(HTTPStatus.NOT_FOUND, b"Not Found", "text/plain; charset=utf-8")
            return

        length = self.headers.get("Content-Length")
        if not length:
            self._send(HTTPStatus.LENGTH_REQUIRED, b"Missing Content-Length", "text/plain; charset=utf-8")
            return

        try:
            raw = self.rfile.read(int(length))
            payload = json.loads(raw.decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            self._send(HTTPStatus.BAD_REQUEST, b"Invalid JSON", "text/plain; charset=utf-8")
            return

        message = (payload.get("message") or "").strip()
        if not message:
            self._send(HTTPStatus.BAD_REQUEST, b"Empty message", "text/plain; charset=utf-8")
            return

        reply, error = call_model(message)
        if error:
            body = json.dumps({"error": error}, ensure_ascii=False).encode("utf-8")
            self._send(HTTPStatus.BAD_REQUEST, body, "application/json; charset=utf-8")
            return

        body = json.dumps({"reply": reply}, ensure_ascii=False).encode("utf-8")
        self._send(HTTPStatus.OK, body, "application/json; charset=utf-8")

#在下面的  port = int(os.getenv("PORT", "8000")) 中，8000为端口号，可以自行更改
if __name__ == "__main__":
    port = int(os.getenv("PORT", "8000"))
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    print(f"Server running at http://localhost:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
