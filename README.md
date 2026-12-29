# JobScout · 面向 BOSS 直聘的求职辅助工具（非官方）

**0.1.0rc6 预览版** · [快速开始](#快速开始) · [配置手册与三人复测](CONFIG.md) · [三个虚构岗位](#三个虚构岗位) · [接入-agent](#接入-agent) · [常见问题](#常见问题) · [English](GUIDE.md) · [MIT](LICENSE)

想找月薪至少 4500 元、最好双休的测试岗，碰到“面议”怎么办？把自己有权使用的岗位笔记填进表格，JobScout 会把明确达标、需要核实和明确不符的岗位分开。选中一个匹配岗位，再用自己确认过的技能写一条开场白。

**本项目独立开发，不代表 BOSS 直聘，也不声称获得平台授权。** 它不会登录平台、抓取网页、接管浏览器、投递简历或发送消息。请遵守平台规则，仅手动整理有权处理的信息。遇到验证或访问限制就停止。整个示例无需招聘账号、API 密钥或云模型。

## 快速开始

准备 Python 3.11.5 或更高版本，包含 `venv` 和 `ensurepip`。解压源码 ZIP，进入能看到 `install.py` 的目录。以下两种系统选一种。默认从源码安装，可能联网获取 setuptools。程序运行只需 Python 标准库。

**离线安装**可把 `jobscout_agent_candidate-0.1.0rc6-py3-none-any.whl` 单独放进当前目录的 `wheelhouse` 文件夹，然后在下面的 `install.py .venv` 后追加 `--wheelhouse wheelhouse`。两种安装方式只运行一种，目标环境必须是新目录。

### Windows PowerShell

~~~powershell
python install.py .venv
$js = (Resolve-Path .venv/Scripts/jobscout-agent.exe).Path
$mcp = (Resolve-Path .venv/Scripts/jobscout-mcp.exe).Path
& $js capabilities
& $js init "$HOME/ScoutNotes"
~~~

### Linux 终端

~~~sh
python3 install.py .venv
js="$PWD/.venv/bin/jobscout-agent"
mcp="$PWD/.venv/bin/jobscout-mcp"
"$js" capabilities
"$js" init "$HOME/ScoutNotes"
~~~

看到 `initialized` 后保留这个终端。`ScoutNotes` 是个人笔记目录，放在仓库和同步盘之外。若已有同名目录，请给演示另取新名字，后续路径也要一起改。

## 按自己的求职方向配置

首次使用可以先试下方的三条岗位。要换城市、学历、经验、薪资、排班或技能，请看[完整中文配置表和一键复测](CONFIG.md)。源码包内的演示可生成三套互相独立的虚构笔记和账本，分别演示成都软件实习、青岛物流校招和苏州工业设计。美元时薪请用结构化 JSON。仅安装 Wheel 的用户请另外打开同版本源码包查看手册和演示。

## 三个虚构岗位

在刚创建的 `ScoutNotes` 中找到下面三个文件，分别用代码块内容完整替换，保存为 UTF-8。样例公司、城市和收件人均为虚构代号。

**jobs.csv**

~~~csv
id,title,company,recipient_id,description,employment,salary_raw,city,weekends
qa7,测试实习,样例一,person1,Python 接口测试,实习,5500元/月,甲市,双休
qa8,初级全职测试,样例二,person2,接口测试,初级全职,面议,甲市,
qa9,校招测试,样例三,person3,接口测试,校招,3200元/月,甲市,
~~~

**preferences.json**

~~~json
{"schema_version":"1","hard":[{"field":"salary","min":4500,"currency":"CNY","period":"month"}],"preferred":[{"field":"weekends","values":["双休"]}]}
~~~

**profile.json**

~~~json
{"skills":["Python","Java"]}
~~~

### 筛选和拟稿

`hard` 要求月薪至少 4500 元，`preferred` 让双休的岗位在同组排得更靠前。确认自己有权处理笔记后，在刚才的终端执行对应命令。

**Windows PowerShell**

~~~powershell
& $js shortlist "$HOME/ScoutNotes" --confirm-data-rights
& $js shortlist "$HOME/ScoutNotes" --confirm-data-rights --draft qa7
~~~

**Linux**

~~~sh
"$js" shortlist "$HOME/ScoutNotes" --confirm-data-rights
"$js" shortlist "$HOME/ScoutNotes" --confirm-data-rights --draft qa7
~~~

第一条命令返回的 `results` 应包含下列三项。

| 岗位 | 状态 | 依据与处理 |
|---|---|---|
| qa7 测试实习 | `matched` | 5500 元/月，满足底线，也符合双休偏好 |
| qa8 初级全职测试 | `pending` | 面议，先向对方核实薪资。改用 `--draft qa8` 会得到空草稿 |
| qa9 校招测试 | `rejected` | 3200 元/月，低于底线 |

第二条命令只给 qa7 拟稿。岗位描述提到 Python，没有提到 Java，因此 `draft.text` 为

> 您好，想了解一下测试实习的日常工作。我掌握的相关技能有Python，方便介绍一下岗位的主要任务吗？

### 人工提交示例

演示到这里就结束，虚构岗位无需发送。换成自己的笔记后，先在官方界面确认账号、公司、岗位和收件人都对应，检查历史会话，确认没有重复联系。核实技能和意愿，再自行编辑，例如“您好，我会用 Python 做接口测试。想请问测试实习生主要负责哪些模块？”仅在内容属实且本人决定联系时，由本人在官方界面粘贴并点击发送。提交简历需要单独决定，工具不会附加文件。回执不明确就暂停并人工核查，不重发。

### 换成自己的条件

CSV 的 id、title 必填，拟稿另需 recipient_id 和 description。岗位按本地代号去重。城市、区县、学历、经验和岗位类型按允许值精确匹配，岗位类型缺失时尝试从标题识别实习、校招和初级全职。关键词按字面子串匹配。重叠薪资区间、裸 K、面议、缺失和无法解析时须核对。硬条件只要明确冲突就排除，偏好只影响同组排序。未配置规则时 shortlist 不拟稿。请检查否定句和混合要求，不把分类结果当成事实。

## 接入 Agent

只用命令行可以跳过本节。在安装时的终端用 PowerShell 的 `$mcp` 或 Linux 的 `printf '%s\n' "$mcp"` 查看绝对路径。宿主以 stdio 启动 `jobscout-mcp`，不加参数。保留工具审批，先用虚构数据。宿主可看到传入内容，使用云模型可能产生费用并将输入交给第三方。

### Codex CLI

把下面片段合并到自己的 Codex `config.toml`，替换为上面打印的路径，保留已有配置。单引号可保留 Windows 反斜杠。重开会话，检查工具列表。

~~~toml
[mcp_servers.jobscout]
command = '替换为安装后的绝对路径'
~~~

### Claude Code

在可信的项目目录、同一终端里运行。`local` 将注册范围限制在本人当前项目。重新打开 Claude Code 后用 `/mcp` 检查连接。

~~~sh
claude mcp add --transport stdio --scope local jobscout -- "$mcp"
claude mcp list
~~~

### Pydantic AI

在已有 Pydantic AI 2.85.0 与 FastMCP 4.2.12 的宿主环境中，从含 `.venv` 的项目根目录运行以下 Python 片段。它使用本地固定响应请求工具信息，无需模型密钥。宿主依赖不随 JobScout 分发。

~~~python
import os
from pathlib import Path
from fastmcp.client.transports import StdioTransport
from pydantic_ai import Agent, models
from pydantic_ai.mcp import MCPToolset
from pydantic_ai.models.function import FunctionModel
from pydantic_ai.messages import ModelResponse, ToolCallPart, TextPart

models.ALLOW_MODEL_REQUESTS = False
exe = Path(".venv") / ("Scripts/jobscout-mcp.exe" if os.name == "nt" else "bin/jobscout-mcp")
tools = MCPToolset(StdioTransport(command=str(exe.resolve(strict=True)), args=[], keep_alive=False))

def local_check(messages, info):
    if len(messages) == 1:
        print([tool.name for tool in info.function_tools])
        return ModelResponse(parts=[ToolCallPart("jobscout_info", {})])
    return ModelResponse(parts=[TextPart(str(messages[-1].parts[0].content))])

print(Agent(FunctionModel(local_check), toolsets=[tools]).run_sync("检查本地工具").output)
~~~

### 验收三项工具

在可调用工具的宿主中逐项核对。可复制下面这段给 Agent，示例只传内联数据，不需要读取文件。模型是否按要求调用请查看宿主实际工具记录。

~~~text
只使用 JobScout，不访问网络、文件或招聘平台。依次调用并展示原始返回。
1. jobscout_info {}
2. jobscout_filter {"jobs":[{"id":"qa7","salary_raw":"5500元/月"},{"id":"qa8","salary_raw":"面议"},{"id":"qa9","salary_raw":"3200元/月"}],"hard":[{"field":"salary","min":4500,"currency":"CNY","period":"month"}],"preferred":[]}
3. 仅当 qa7 为 matched 时调用 jobscout_draft {"job":{"id":"qa7","title":"测试实习","recipient_id":"person1","description":"Python 接口测试"},"skills":["Python","Java"]}
仅展示草稿，不发送，不提交简历。
~~~

检查版本 `0.1.0rc6`、`real_send=false`、三种筛选状态，以及拟稿的 `status=draft` 和 `sent=false`。MCP 拟稿独立运行，不继承上一次筛选或账本状态。需要程序强制先筛选时用 `shortlist`。运行 `jobscout-agent hosts` 可离线查看[宿主矩阵和错误恢复示例](scout4/HOSTS.md)。

## RC6 实测范围与限制

RC6 Wheel 在 Windows（Python 3.14.11）和 WSL Ubuntu 26.04.1 LTS（Python 3.14.4）全新环境中离线安装，两边各通过 10 项回归。Ubuntu 的结果限于 WSL。原生 Linux 主机、macOS、最低版本 Python 3.11.5 和远程 CI 尚未验证。

以下三个 Windows 宿主均发现并调用了 `jobscout_info`、`jobscout_filter` 和 `jobscout_draft`。筛选返回一项匹配和一项排除，草稿包含 SQL 且 `sent=false`。空收件人被拒绝后，同一会话再次查询信息成功。

| 实测宿主 | 调用方式 |
|---|---|
| Codex CLI 0.180.0-alpha.5.1 | 在 app-server 临时只读线程中直接调用工具 |
| Claude Code 2.1.358 | 由本机回环端点提供固定模型响应，客户端执行工具调用 |
| Pydantic AI 2.85.0 + FastMCP 4.2.12 | 由本地 FunctionModel 指定调用顺序 |

测试只用虚构数据，没有调用云模型、验证模型自主决策或连接招聘平台。以上宿主和 WSL 结果来自程序代码相同的 RC6 文档更新前构建，本次仅重打包文档并在 Windows 复测安装与回归。MCP 拟稿的 `job` 只传 `id`、`title`、`recipient_id`、`description` 四个字段。

Cursor CLI 只在 RC4 验证过工具发现与关闭，实际调用因未认证而未测。Cursor IDE、Devin Local 和旧 Windsurf Cascade 均未验证。详见[宿主矩阵](scout4/HOSTS.md)。

RC6 可在本地运行[三人复测](CONFIG.md)。该测试直连安装后的 CLI 和 MCP 服务，不验证云模型或具体宿主。

## 数据与版本边界

所有输入、输出和账本均可能含敏感信息，明文保存在用户选择的位置。不要提供凭据、简历文件、未授权网页副本或生产会话。不要让云端代理接触未获授权的输入。请勿用电子表格执行外部文本中的公式。

将私人笔记和账本置于仅本人可访问的目录。Windows 请核查目录及文件的有效访问权限。Linux 请检查目录和文件权限。此次 WSL 测试中，Windows 挂载盘上的虚拟环境与启动器显示为 0777。这不能证明账本对其他用户可读，也不能保证私密。请同时核查 Windows ACL，未确认前仅用合成数据。暂停只约束当前账本，不会阻止独立拟稿或人工操作。工具不会自动外发。

RC6 沿用 RC4 的 .rc4.sqlite 账本。请指定同一 --state-dir 和会话名，保留暂停和防重记录。RC3 及更早版本的状态不自动导入。历史回执不清的会话应保持暂停，不得通过切换账本重试。旧版网页采集、模拟发送、直接浏览器入口及演示命令不随本版提供。迁移时只重新核对自己的 CSV 与 JSON。详细参数和回执示例见 [GUIDE.md](GUIDE.md)。

卸载使用 .venv/Scripts/python.exe -m pip uninstall jobscout-agent-candidate 并检查提示。保留个人目录和账本，宿主中自行添加的 MCP 注册项应单独移除。

## 常见问题

| 现象 | 怎么处理 |
|---|---|
| 找不到 python 或缺少 venv | 确认所用解释器的版本和 venv、ensurepip 组件。Windows 有 Python 启动器时可用 `py -3` 替代 `python` |
| `missing RC6 wheel in --wheelhouse` | 核对文件名和目录，传入装有 Wheel 的文件夹路径 |
| `choose a new folder` | `init` 不覆盖已有笔记。已有资料直接用 `shortlist`，演示请另建目录 |
| `check CSV columns` 或 `check CSV commas` | 保留英文表头和半角逗号，含逗号的描述用英文双引号包裹，检查每行列数 |
| `needs_review` 或 `draft=null` | 检查是否配置了规则、岗位是否匹配、描述中是否有本人核实的技能。不要补造技能 |
| MCP 看似卡住或找不到工具 | 手动启动时程序会等待标准输入。让宿主启动它，检查可执行文件绝对路径、权限和工具审批，先用空对象调用 `jobscout_info` |

## 贡献和问题反馈

`scout4/` 包含筛选、账本、命令行和 MCP 服务，`tests/test_release.py` 使用合成数据。提 Issue 时请提供系统、Python 和 JobScout 版本、最短复现命令、虚构输入、预期和实际结果。不要贴真实岗位、聊天记录、个人路径、令牌或完整日志。涉及敏感信息的安全问题请勿公开提交。

提交改动前请补充合成测试，在已安装项目的虚拟环境运行 `.venv/bin/python -I -m unittest discover -s tests -v`，Windows 将解释器换成 `.venv/Scripts/python.exe`。在 Pull Request 中写明改动、验证环境和未测部分。[许可](LICENSE)与[归属说明](NOTICE.txt)仅覆盖相应项目材料，不授予平台数据或商标权利。
