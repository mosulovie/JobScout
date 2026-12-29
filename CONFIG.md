# JobScout 0.1.0rc6 中文配置手册

[安装与快速开始](README.md) · [三套独立演示](#三套独立演示) · [命令速查](#命令速查) · [岗位表](#岗位表) · [筛选规则](#筛选规则) · [拟稿与来信](#拟稿与来信) · [人工复核账本](#人工复核账本) · [布尔值和固定能力](#布尔值和固定能力)

普通用户只需编辑三份文本。`jobs.csv` 放手动整理的岗位，`preferences.json` 放自己的条件，`profile.json` 放自己确认掌握的技能。没有全局用户画像。请给每个人建独立私有目录，使用不同系统账号和访问权限保护真实资料。程序不会登录、采集、投递、验证平台回执或发送简历。

## 三套独立演示

先在解压后的项目根目录按 [README](README.md) 安装到新的 `.venv`。下面选一套命令，使用虚构数据在新的 `ScoutDemo6` 下生成 A、B、C 三个工作区。脚本拒绝复用已有路径。再次演示请换新的演示目录，切勿复制真实账本进行重试。测试脚本只在源码包内，调用安装后的程序，包含模拟确认、暂停和恢复，最后三个演示账本都保持暂停。

**Windows PowerShell**

~~~powershell
$root = "$HOME/ScoutDemo6"
.\.venv\Scripts\python.exe -I tests/replay.py "$root"
$js = (Resolve-Path .venv/Scripts/jobscout-agent.exe).Path
& $js shortlist "$root/A" --confirm-data-rights --draft j1
& $js shortlist "$root/B" --confirm-data-rights --draft j1
& $js filter "$root/C/jobs.json" --config "$root/C/preferences.json"
& $js filter "$root/C/jobs.json" --config "$root/C/higher.json"
& $js ledger demo "$root/C/status.json" --state-dir "$root/C/state"
~~~

**Linux**

~~~sh
root="$HOME/ScoutDemo6"
.venv/bin/python -I tests/replay.py "$root"
js="$PWD/.venv/bin/jobscout-agent"
"$js" shortlist "$root/A" --confirm-data-rights --draft j1
"$js" shortlist "$root/B" --confirm-data-rights --draft j1
"$js" filter "$root/C/jobs.json" --config "$root/C/preferences.json"
"$js" filter "$root/C/jobs.json" --config "$root/C/higher.json"
"$js" ledger demo "$root/C/status.json" --state-dir "$root/C/state"
~~~

| 目录 | 虚构目标与要求 | 月、日或时薪底线 | j1 给出的条件 | 会写进草稿的技能 |
|---|---|---|---|---|
| A | 成都软件测试实习，本科、在读，接口测试 | 4500 元/月 | 5500 元/月，双休 | Python |
| B | 青岛物流调度校招，大专、应届，运输排班 | 200 元/天 | 230 元/天，单休 | Excel |
| C | 苏州工业设计全职，硕士、3年，产品建模 | 30 美元/小时 | 38 美元/小时，双休 | Rhino |

每组的 `jobs.json` 配合 `preferences.json` 应得到 j1 匹配，j2 待核，j3 排除。A 的 j2 面议，B 缺薪资，C 无法解析。C 的 CSV 写着 `38 USD/hour`，程序无法据此识别美元，j1 也待核。不要把美元换成元骗过规则。改用演示中给出的结构化 JSON。

- **改硬条件**。`higher.json` 只提高薪资下限至 5501、231、39，j1 都改为排除。换回 `preferences.json` 再筛。
- **改偏好**。把 `--config` 后的文件改为同目录 `prefer-single.json`。三组 j1 的偏好分分别从 1、0、1 变成 0、1、0，分类不变。
- **核实后拟稿**。C 使用原配置，人工检查 j1 匹配并确认 `draft.json` 中是同一岗位。PowerShell 运行 `& $js draft "$root/C/draft.json"`，Linux 运行 `"$js" draft "$root/C/draft.json"`。换成 `other-skill.json` 时没有相关技能，不拟稿。换成 `incoming.json` 时识别简历索要，只提示人工复核。文件是独立快照，改动 CSV 或 profile 不会同步更新 JSON 请求。
- **改为自己的内容**。用 `init` 建新私有目录，只参考上述三份文本。不要沿用演示的代号、确认事件或账本。学历和经验是岗位标签，程序不推导求职者是否满足门槛。职位行业可用关键词描述，没有单独行业选项。

## 命令速查

大写参数表示要换成实际路径或代号。`jobscout-agent` 指安装器输出的可执行文件。运行目录不必放私人数据。参数不指定时不会自动寻找个人目录或配置。所有命令和安装器都有 `-h`、`--help`，显示帮助后退出。

| 命令或参数 | 类型与默认值 | 作用 |
|---|---|---|
| `python install.py DEST` | 必填，新目录路径 | Python ≥3.11.5，默认 venv + ensurepip，从源码构建，可能下载 setuptools ≥77 |
| `--wheelhouse DIR` | 可选，默认不用 | 安装器从此目录离线安装 `jobscout_agent_candidate-0.1.0rc6-py3-none-any.whl` |
| `--pip-wheel FILE` | 可选，默认不用 | 缺 ensurepip 时指定 `pip-26.3-py3-none-any.whl`，文件名和 SHA-256 必须通过安装器校验。可与上项合用 |
| `--version` | 无值 | 输出版本，放在主命令后 |
| `init FOLDER` | 必填，新目录路径 | 创建表头、空技能和空规则，附忽略所有文件的 .gitignore。不会创建账本 |
| `shortlist FOLDER` | 必填，已初始化目录 | 读取 CSV 和规则。仅拟稿时读取个人技能 |
| `--confirm-data-rights` | 默认缺席，必须主动提供 | 仅 shortlist 要求。确认有处理权，不代表同意联系 |
| `--draft ID` | 可选，默认只列结果 | 仅 shortlist。需至少一条规则且指定岗位 matched。只给一条草稿或复核提示 |
| `filter REQUEST` | 必填，JSON 文件路径 | 只筛选，不读取 profile，不写账本 |
| `--config FILE` | 可选，默认规则同 REQUEST | 仅 filter。分离时 REQUEST 仅含 schema_version、jobs，FILE 仅含版本和规则 |
| `draft REQUEST` | 必填，JSON 文件路径 | 独立拟稿或判断来信，不读取筛选历史和账本 |
| `ledger SESSION REQUEST --state-dir DIR` | 三项必填，文本、JSON 路径、目录 | 每次一个事件。SESSION 为 1–48 位英文字母、数字、下划线或短横线。DIR 不存在会创建，文件名为 SESSION 加 `.rc4.sqlite` |
| `capabilities`、`status` | 无参数 | 二者输出相同的命令、字段和能力。都不查账本 |
| `hosts` | 无参数 | 输出 Markdown 宿主说明 |
| `jobscout-mcp` | 无需参数 | 独立 stdio 入口，见下方，不在终端里交互填表 |

文件使用 UTF-8，可带 BOM。CLI JSON 顶层必须为对象，键不重复。每个请求、配置或 CSV 最大 8 MiB。输入数据文件用普通文件，不用符号链接。程序一般以 0 表示完成，仍须看业务状态。错误通常退出 2，查看 `detail`，安装器另有文本提示。帮助、版本和 hosts 不输出 JSON。检查 `jobs.csv` 是否真的以 .csv 结尾。

## 岗位表

`init` 只写下列表头，不预填岗位。CSV 需 1–1000 条，保留所需的英文列名，每行列数一致，含半角逗号的内容用英文双引号包裹。均为文本，空列可留空。附加未知列会报错。岗位和联系人都用本地稳定代号，禁止把账号密码当代号。

~~~csv
id,title,recipient_id,company,description,city,district,location,employment,education,experience,weekends,work_mode,shift,overtime,salary_raw
j1,软件测试实习,r1,虚构单位A,Python 接口测试,成都,甲区,示例园区,实习,本科,在读,双休,现场,白班,偶尔,5500元/月
~~~

| 字段 | 默认或缺失处理 | 如何填写及用途 |
|---|---|---|
| id | 必填，不能重复 | j1，区分大小写，重复会拒绝整批 |
| title | CSV 必填，JSON 筛选可省略 | 岗位名，参与精确匹配、关键词和拟稿 |
| recipient_id | 默认无，拟稿必填 | r1，个人对照表中与岗位对应的联系人 |
| company | 默认无 | 显示用，不能作规则 |
| description | 默认空，拟稿必填 | 岗位职责，参与关键词和技能匹配，不能直接作 field |
| city | 默认未知 | 成都 |
| district | 默认未知 | 甲区，与 city 独立 |
| location | 默认未知 | 示例园区，不计算距离 |
| employment | 默认尝试从标题推断 | 可写实习、校招、初级全职、全职等。只尝试推断前三类，应届可识别为校招。多类或含非、不、无时不推断 |
| education | 默认未知 | 本科等，按原标签，不自动包含更高学历 |
| experience | 默认未知 | 应届、在读、3年等，不做数值比较 |
| weekends | 默认未知 | 双休、单休等，描述整段为双休或周末双休时可补为双休 |
| work_mode | 默认未知 | 现场、远程等 |
| shift | 默认未知 | 白班等 |
| overtime | 默认未知 | 偶尔等，不推断加班时长 |
| salary_raw | 默认 missing | 5500元/月等。筛选字段用 salary |

## 筛选规则

`preferences.json` 初始值如下。`schema_version` 是字符串，不能写数字 1。hard 和 preferred 都是数组，可省略，分别最多 50 条。空规则会将岗位列为 matched，`rules_configured=false`，shortlist 拒绝拟稿。

~~~json
{"schema_version":"1","preferred":[],"hard":[]}
~~~

将规则文件整体替换为下面的例子，配合本页 CSV 使用。城市和技能是必需条件，双休是偏好。

~~~json
{"schema_version":"1","hard":[{"field":"city","values":["成都","青岛"]},{"field":"keywords","values":["Python","接口测试"],"match":"all"},{"field":"exclude_keywords","values":["外派"]},{"field":"salary","min":4500,"currency":"CNY","period":"month"}],"preferred":[{"field":"weekends","values":["双休"]}]}
~~~

| 配置 | 类型、默认、取值 | 对结果的影响 |
|---|---|---|
| hard | 默认 [] | 任一 mismatch 则 rejected，否则任一 unknown 则 pending，其余 matched |
| preferred | 默认 [] | 每条 match 加 1 分，其余 0 分。仅在同组按总分降序，再按岗位 ID 字典序 |
| field | 必填字符串 | title、city、district、location、employment、education、experience、weekends、work_mode、shift、overtime、keywords、exclude_keywords、salary |
| values | 除 salary 外必填 | 1–64 个非空文本，每项去首尾空白后最长 16000 字符。普通标签忽略大小写精确匹配，空、未知、unknown、未说明按未知 |
| match | 文本规则默认 any，可选 all | any 命中任一即可。单值标签用 all 要求同时等于所有不同值，通常应选 any |
| keywords | field 的取值 | 在标题和描述中按字面子串查找。all 要求全中。未满足且没有描述时待核，不理解否定语义 |
| exclude_keywords | field 的取值 | 命中任一即 mismatch，all 不改变该行为。要硬排除须放 hard |
| min、max | salary 至少给一个数字，0–10000000000，下限不高于上限 | 省略的一侧不设要求。给出的薪资范围必须满足全部指定边界，部分重叠待核，完全不相交排除 |
| currency | salary 规则必填，3 个大写英文字母 | CNY、USD 等，不校验币种是否真实，不换汇 |
| period | salary 规则必填 | hour、day、month、year，不自动折算 |

薪资原文支持 `20元/时`、`200元/天`、`5-7K元/月`、`12万元/年` 等。只有写了“元”才识别 CNY。裸 K 即使给出数值也缺币种和周期。`numeric` 只说明有数值，单位不匹配仍待核。空白为 `missing`，面议或可谈为 `negotiable`，无法解析为 `collection_or_parse_error`。这些状态在硬薪资条件下都需要人工核对，其他硬条件明确冲突时仍会排除。

**美元时薪**。单文件 `filter` 请求如下，保存为 `usd.json`，运行 `jobscout-agent filter usd.json`。JSON 的 jobs 为 0–1000 个对象，最少有 id。结构化 salary 的 min、max 至少给一个正数，建议都写，不要同时填写非空 salary_raw。缺币种、周期会导致比较未知。仅 JSON 岗位可用 `acquisition_error` 标记人工记录失败，默认缺省，建议仅用布尔值。实现按真值判断，字符串 "false" 也会触发失败。

~~~json
{"schema_version":"1","jobs":[{"id":"j1","title":"工业设计师","salary":{"min":38,"max":38,"currency":"USD","period":"hour"}}],"hard":[{"field":"salary","min":30,"currency":"USD","period":"hour"}]}
~~~

## 拟稿与来信

`profile.json` 默认 `{"skills":[],"facts":{}}`。skills 为本人核实的技能字符串数组，每项非空、至多 80 字符。facts 预留，当前不读取。没有个人简介、简历解析、附件路径、模板或模型密钥配置。草稿使用固定句式，在描述中按词边界找技能，按个人列表顺序最多写入 4 项。请人工核实上下文和否定句。没有命中时提示 `needs_review`。

~~~json
{"skills":["Python","Excel"]}
~~~

将下例保存为 `draft.json`，执行 `jobscout-agent draft draft.json`。非来信模式要求 job 的四个非空文本和 profile.skills。岗位、收件人及消息 ID 用非空字符串，不带首尾空白。文本标识最长 16000 字符。没有默认收件人。

~~~json
{"job":{"id":"j1","recipient_id":"r1","title":"软件测试实习","description":"Python 接口测试"},"profile":{"skills":["Python"]}}
~~~

来信模式用下面内容替换整个请求。incoming 默认不存在，出现时需要 id、job_id、recipient_id、text。程序核对岗位和收件人，明确索要简历时返回 `resume_requested`，其他表达可能返回 `manual_reply`。都只提示复核，不能验证对方真实身份。

~~~json
{"job":{"id":"j1","recipient_id":"r1"},"incoming":{"id":"q","job_id":"j1","recipient_id":"r1","text":"请发简历"}}
~~~

**Agent**。按 [README](README.md) 注册。MCP 协议 2025-06-18，单行含换行不超过 1 MiB。`jobscout_info` 输入空对象。`jobscout_filter` 只接收 jobs、hard、preferred 三个必填数组，不传 schema_version。`jobscout_draft` 只接收 job 和 skills 数组对应的两个参数，job 必须恰含 id、title、recipient_id、description 四个字段。不要整行传入筛选结果。MCP 无文件、来信、账本、授权或发送工具。检查 isError、业务状态和 sent，不能只看模型回复。

## 人工复核账本

这是一份独立的手动复核记录，不拦截其他命令或浏览器。每人每账号固定自己的目录和会话。写入第一个 hold 后该账本限定同一 account，锁定键为账号、收件人、岗位。暂停与恢复只看所选目录和会话，**不会认证操作者**。确认选对目录再操作。

每次将一份 JSON 保存为 `event.json`，运行 `jobscout-agent ledger demo event.json --state-dir demo-state`。仅在新的演示目录尝试。真实资料不要照抄确认值。下表按演示顺序列出，首次查询也会创建数据库。

| action | 示例文件或完整内容 | 效果 |
|---|---|---|
| status | `{"action":"status"}` | 新账本 paused=false，locked=0，matched=0 |
| hold | 下方第一段 | 仅在人工核准记录后建立锁，初始 unknown。重复 hold 拒绝 |
| receipt | 下方第二段 | 人工输入证据。无法确认则 unknown，仍锁定，禁止重发 |
| pause | `{"action":"pause"}` | 暂停后拒绝 hold 和 receipt，重开仍保持 |
| resume | `{"action":"resume","confirm_user_approved":true}` | 仅本人明确同意才恢复，不解锁旧记录 |

~~~json
{"action":"hold","account":"demoA","recipient_id":"r1","job_id":"j1","incoming_id":"q","baseline":["q"],"started_ms":100,"text":"请发简历","attachment":"sample-A.pdf","confirm_user_approved":true}
~~~

~~~json
{"action":"receipt","account":"demoA","recipient_id":"r1","job_id":"j1","incoming_id":"q","observed_ms":300,"rows":[{"id":"q"},{"id":"a","account":"demoA","recipient_id":"r1","job_id":"j1","incoming_id":"q","side":"system","source":"platform_named_attachment","name":"sample-A.pdf","time_ms":200,"receipt":"处理中"}]}
~~~

| 事件字段 | 要求与影响 |
|---|---|
| action | 必填，上表五选一。无默认动作 |
| account、recipient_id、job_id、incoming_id | hold 和 receipt 均必填，非空规范文本，按原值比较 |
| text、attachment | hold 必填，明确索要简历的短句与附件名称标签。不会读取文件 |
| baseline、started_ms | hold 必填，非空且无重复的消息 ID 数组，末项为 incoming_id。起始时间为正整数毫秒 |
| confirm_user_approved | hold 和 resume 必须显式给布尔 true，缺失时拒绝 |
| observed_ms、rows | receipt 需要观察时间整数毫秒和非空记录数组。已匹配的锁再次提交同身份回执会直接返回 already_locked |
| rows 中的 id | 按原顺序保留 baseline 每个 id，只新增一条未使用的 id。原行如带账号、联系人或岗位，必须一致 |
| 新行的四个身份字段、side、source、name | 四项身份同上，必须是 system、platform_named_attachment，名称匹配 attachment |
| time_ms、receipt | 新行时间为整数毫秒，在开始与观察之间且距开始不超过 120000 毫秒。仅送达、已送达、已读可匹配 |

演示中把“处理中”改成“已送达”后可验证 `evidence_matched`，再次输入得到 `already_locked`。仅为虚构演示。真实场景不要改造证据。`real_delivery_verified=false`，`retry_allowed=false`。回执不明时停下核查，切勿切换目录、账号代号或会话绕过锁。

## 布尔值和固定能力

| 项目 | 默认、修改方式和范围 |
|---|---|
| --confirm-data-rights | CLI 无值标志，不加为假，加上为真。不要跟 0、1 或 true |
| confirm_user_approved | 只认 JSON 布尔 true，数字 1、字符串 "true"、false 和缺省都不授权 |
| acquisition_error | 默认未标记，见薪资段。仅影响该岗位的薪资解析 |
| paused | 账本状态，只能通过 pause、resume 事件切换 |
| rules_configured、locked、matched、preference_score | 返回值，分别为是否有规则、锁数、证据匹配数和偏好得分，不是开关 |
| mode、real_send、network、sent、inline_only | 运行能力或结果，分别为 manual、false、false、false、true，按入口返回。不能改 0 为 1 开通自动化 |
| real_delivery_verified、retry_allowed | 账本结果固定 false，不是可放开的选项 |

配置和账本明文存储。不要上传真实文件、密钥或会话。请在官方界面亲自核对收件人、岗位、历史联系和草稿，再决定是否发送。操作简历另行确认。遇验证或访问限制就停止。
