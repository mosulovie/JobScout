# JobScout 0.1.0rc6 | Agent quick start / 宿主接入

Register the absolute installed jobscout-mcp executable as a local stdio command with no arguments. No server URL or JobScout key is needed. Use a trusted, private folder and keep the host's approval prompts enabled. Do not paste credentials or private messages into an Agent. The host can see the data it passes.

## What to verify

1. List tools. Expect jobscout_info, jobscout_filter and jobscout_draft. Call jobscout_info with {} and check version 0.1.0rc6 and real_send=false.
2. Call jobscout_filter with the first example. Expect a matched row and a rejected row. Empty hard and preferred arrays mean no constraints.
3. Call jobscout_draft with the second example. Expect status=draft and sent=false. An empty job must be refused. Check info again after the refusal.

~~~json
{"jobs":[{"id":"a","city":"X"},{"id":"b","city":"Y"}],"hard":[{"field":"city","values":["X"]}],"preferred":[]}
~~~

~~~json
{"job":{"id":"a","title":"QA","recipient_id":"demo","description":"SQL"},"skills":["SQL"]}
~~~

Drafting is stateless. For a draft gated by local rules, use jobscout-agent shortlist instead. The CLI hosts command prints this guide in UTF-8. If the MCP command appears idle when started manually, it is waiting for stdio input.

## RC6 compatibility / RC6 实测范围

RC6 requires exactly the four draft job fields shown above. On Windows, each host below listed all three tools, called info, filter and draft, rejected an empty recipient_id, then returned the original info successfully in the same session. The filter matched one job and rejected the other. The SQL draft returned sent=false.

| Windows host | How the tools were called |
|---|---|
| Codex CLI 0.180.0-alpha.5.1 | Direct app-server calls in an ephemeral read-only thread. Exit 0 |
| Claude Code 2.1.358 | Fixed responses from a local loopback endpoint drove the client. Client and server exited normally |
| Pydantic AI 2.85.0 + FastMCP 4.2.12 | A local FunctionModel selected the calls. Agent context closed normally |

RC6 installed offline and passed 10 regression tests on each of Windows (Python 3.14.11) and WSL Ubuntu 26.04.1 LTS (Python 3.14.4). The host and WSL results apply to the earlier RC6 build with identical program code. This documentation rebuild was checked on Windows. The tests used synthetic data, with no cloud inference, autonomous model decisions or live recruitment platform access.

Claude Code continued with protocol 2025-06-18 after an unsupported server/discover probe. Pydantic AI can return error text as a ToolReturnPart. Verify that a draft is JSON with status=draft and sent=false before showing it.

Cursor CLI 2026.12.23-045d656 on Linux only demonstrated discovery and shutdown with RC4. Authentication blocked invocation. Cursor IDE, Devin Local, Windsurf Cascade, native Linux hosts, macOS, Python 3.11.5 and remote CI remain unverified for RC6.

RC6 在 Windows 和 WSL Ubuntu 各通过 10 项回归。上表三个 Windows 宿主均完成三工具调用、空收件人拒绝和同会话恢复。Codex 直接调用，Claude Code 和 Pydantic AI 使用本地固定响应。未调用云模型或接入招聘平台。宿主和 WSL 结果沿用程序代码相同的 RC6 文档更新前构建，本次重打包仅在 Windows 复测安装与回归。

拟稿的 job 只传 id、title、recipient_id、description。Pydantic AI 可能把错误作为普通工具结果交给模型，展示前请核对 JSON 和状态。Cursor CLI 仅有 RC4 发现与关闭记录，未验证实际调用。Cursor IDE、Devin Local、旧 Windsurf Cascade、原生 Linux 主机、macOS、Python 3.11.5 和远程 CI 均未完成 RC6 验证。

## Privacy and delivery / 私有账本与外发

JobScout does not send applications, messages or attachments. Review any draft and use the official interface yourself. Ledger pauses affect only that ledger. Store plaintext notes and state in a private directory. Check effective file and directory permissions. On WSL, check the Windows ACL as well as Linux mode bits for mounted Windows paths. During testing the mounted environment and launchers showed 0777. This does not establish effective access to a private ledger.

本地笔记与账本为明文，请核实目录和文件仅向获准用户开放。WSL 挂载目录也要核查 Windows 权限。未确认前请只用合成数据。暂停仅限当前账本，工具不会自动发消息或提交简历。

## 登录和授权

- Cursor CLI 在自己的独立配置环境运行 agent login，按浏览器提示授权本人账号。先用 agent mcp list-tools jobscout 查看工具。只有本人确认账户用量后，才发起模型调用。不要发送密钥给维护者。以安装版本的 login --help 为准。
- [Devin Desktop](https://docs.devin.ai/desktop/getting-started) 由本人登录，使用 Devin Local。按[官方 MCP 配置](https://docs.devin.ai/desktop/devin-local/customizations)选择项目本地覆盖 .devin/mcp_config.local.json，保留逐次确认，先测试合成数据。[旧 Cascade](https://docs.devin.ai/desktop/cascade)不能作为新版验收依据。
- 只需本地筛选时不必登录任何模型。请在招聘平台官方界面自行核对和操作。历史会话使用原有 RC4 状态目录与会话名，不要切换目录重试不确定的操作。
