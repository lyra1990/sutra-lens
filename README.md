# Sutra Lens

查阅汉文佛典，核对原文与出处，对读不同译本。

**公共只读 MCP**　`https://reader-164855955130.us-central1.run.app/mcp`
在支持远程 MCP 的客户端中选 Streamable HTTP，无需登录或密钥。首次查经可能需要约一分钟，建议超时设为 120 秒。请勿提交私人信息。

**复制给 AI**

> 请连接 https://reader-164855955130.us-central1.run.app/mcp（Streamable HTTP，无需凭据），用 research 检索《杂阿含经》（scope=text，work=T02n0099，query=无常），给我短引、题名、卷册和完整 ref，注明截断处，并把解释和原文分开。

数据来自中华佛典宝库。查题名用 `scope=title`，查经文用 `scope=text` 并指定经号，如《金刚经》`T08n0235`。每次输入 2–24 个汉字，最多两条，每条在命中处前后各保留至多 18 字。简繁归一可能产生近似命中，请核对原字。仅供查证，不提供翻页、全文、分藏或索引下载。数字整理本的再分发范围尚未确认。

**使用限制**　同一网络每分钟最多 6 次工具调用、36 次协议请求，12 小时内最多 24 次调用、150 次请求。多人共用出口时共享额度。超限先返回 429，5 分钟内超限 12 次暂停该来源 12 小时。公共入口每 12 小时最多 120 次调用、1,200 次请求，再超额或累计 8 个来源触发暂停时，全站公共入口暂停 12 小时。按 `Retry-After` 或 `retryAt` 等待，期间重试不延长熔断。详见[网关说明](docs/ops/reader.md)。

**本地阅读与完整核验**

以下步骤需要本地电子资料、阅读版或已建好的经文库。

**[我想读经](#我想读经)**　已有本地阅读版，点这里看如何打开《杂阿含经》。

**[让 AI 帮我查经](#让-ai-帮我查经)**　已有本地经文库、分藏包或源资料，点这里复制指令，交给能操作本机文件的助手。

[自己安装与建库](#安装检索工具) · [已有库直接查](#已有库直接查) · [English](QUICKSTART.md)

## 我想读经

双击本机阅读版的 **read/index.html**，依次点 **T · 大正藏 → 01阿含部 → T02 → T02n0099 杂阿含经**。打开正文后用 ⌘F 或 Ctrl+F 找「无常」。不必安装软件或登录。若收到的是整个导出目录，入口在 `edition/read/index.html`（edition 是导出时取的目录名）。

只有原始资料？用下一节的指令让助手替你生成阅读版。只有分藏包或数据库？可以直接让助手查原文。网页无法代你打开电脑里的文件。

## 让 AI 帮我查经

先在本机助手中选中存放资料的文件夹，允许它在本机运行程序，再复制整段。**远程模型可能收到查询、原文和上下文。** 许可不明时，只用完全离线的助手和模型，或用下方终端命令。

> 请只检查我指定的本地资料目录，按 https://github.com/lyra1990/sutra-lens 的指南使用 Sutra Lens。优先复用已有经文库和工具。若只有分藏包或含 toc.xml 的原始资料，请检查 Python 和 SQLite，缺工具时在独立环境从项目主分支自动下载安装工具和依赖，另建新库，优先导入大正藏。原始资料符合导出条件时也请生成阅读版并给我可点开的首页。不要覆盖已有文件，不上传资料，不另找经文。若缺少可用资料或大正藏，先告诉我缺什么并停止。建好后查 stats，核对《杂阿含经》T02n0099，逐字查「无常」，用完整 ref 回读前后各两行，给我原文、题名、经号、卷册、出处和完整引用。

助手不能访问本机时，请直接打开阅读版，或按下面的步骤自己操作。只允许联网获取工具时，可先在不含资料的目录完成安装，再断网处理资料。

## 安装检索工具

已有可用的 `sutra-lens` 可跳过安装。macOS 或 Linux 打开终端，运行 `python3 --version`，需要 Python 3.11 以上（含 3.11）、venv 和 pip。若系统版本太旧，请安装新版，把下一段的 `python3` 换成对应命令，例如 `python3.12`。首次使用选新目录，最后一行检查 SQLite 的 FTS5 trigram 支持。

```sh
mkdir -p "$HOME/SutraLens"
cd "$HOME/SutraLens"
python3 -m venv .venv
. .venv/bin/activate
python -c "import sys,sqlite3; assert sys.version_info >= (3,11); sqlite3.connect(':memory:').execute(\"CREATE VIRTUAL TABLE probe USING fts5(t, tokenize='trigram')\"); print('OK')"
```

看到 `OK` 再执行下一步。首次安装需联网获取工具和依赖，资料留在本机。安装后可断网建库、检索。

```sh
python -m pip install "https://github.com/lyra1990/sutra-lens/archive/refs/heads/main.zip"
sutra-lens --help
```

如果曾在这个虚拟环境装过发行版，pip 可能因软件版本号相同而跳过更新。仅在这种情况下，确认已安装依赖后执行

```sh
python -m pip install --force-reinstall --no-deps "https://github.com/lyra1990/sutra-lens/archive/refs/heads/main.zip"
```

帮助中应列出 build、setup、search 和 mcp。以后重新打开终端只需执行这两行。

```sh
cd "$HOME/SutraLens"
. .venv/bin/activate
```

## 从获准使用的本地资料建库

先看资料目录里有什么，**只选下面一种**。示例中的 `/path/to/...` 换成本机实际路径，保留双引号。

- **已有 Sutra Lens 的 T.db、all.db 或其他库文件**　跳到[已有库直接查](#已有库直接查)，不用重新建库。
- **有 agent 文件夹**　确认里面有 manifest.json、SHA256SUMS 和 T.zip。直接导入大正藏，其他藏见[分藏选装](EDITIONS.md#已有分藏包时选装)。

```sh
sutra-lens --db "$HOME/SutraLens/T.db" setup --from "/path/to/agent"
```

- **有 toc.xml 和对应的 UTF-8 文本或 7z 包**　输入含 toc.xml 的文件夹，或含 foreader2/fodian 的根目录。下方命令导入目录中的全部资料。若还想生成可点击的阅读版，请改用[导出步骤](EDITIONS.md)。有 7z 包时先运行 `command -v 7zz || command -v 7z`，没有输出请先安装 7-Zip。预留数 GB 磁盘空间。

```sh
sutra-lens --db "$HOME/SutraLens/T.db" build "/path/to/collection"
```

## 已有库直接查

上一步新建的库可直接用以下命令。已有库只需把第一行换成实际文件路径。示例完整引用来自本次核对的文件，其他来源请复制自己检索到的 `ref`。

```sh
db="$HOME/SutraLens/T.db"
sutra-lens --db "$db" stats
sutra-lens --db "$db" search 雜阿含經 --scope title
sutra-lens --db "$db" info T02n0099
sutra-lens --db "$db" search 无常 --work T02n0099 --exact --limit 1
sutra-lens --db "$db" context T02n0099:16@026287a2dbde291f --radius 2
```

1. 本次分藏安装的 T 库显示 `selected: ["T"]`，目录匹配 3,016 项，另有 3 个未编目文件。直接用 build 建库可能没有 selected，看 collections 和 info 确认范围。
2. 从题名结果选经号。用 info 核对册号、原题签和来源摘要。查正文时保留 `--work`，只想找原样出现的字串才加 `--exact`。
3. 核对 `match` 与 `anchor`，记录原句、题名、经号和带摘要的引用。示例的首条逐字命中在第 16 行。查异译时另选锚点。

```sh
sutra-lens --db "$db" related T02n0099
sutra-lens --db "$db" search 無常 --work T02n0100 --limit 1
sutra-lens --db "$db" compare T02n0099:16@026287a2dbde291f T02n0100:16@173535caf6038f99 --radius 2
```

两处首条命中恰好都在第 16 行。返回的 `aligned: false` 表示工具只并排显示。继续核对人物、场景和前后句，不能仅凭同词或行号判定对应。

## 在大正藏里查《杂阿含经》

中华佛典宝库《历代佛教藏经》（构建 201607220119）包括大正藏（T）和另外 14 藏，共 4,909 个文本。轻量库只装大正藏，完整库包括下表全部资料。数量按本版文本文件统计，含未编目文件，不代表独立经数、卷数或各藏足本。

|代号与藏别|文件|代号与藏别|文件|代号与藏别|文件|
|---|---:|---|---:|---|---:|
|T 大正藏|3,019|X 卍续藏|1,233|J 嘉兴藏|287|
|A 金藏|12|C 中华藏|11|F 房山石经|27|
|G 佛教大藏经|6|K 高丽藏|10|L 乾隆藏|26|
|M 卍正藏|1|P 永乐北藏|20|S 宋藏遗珍|2|
|U 洪武南藏|3|N 南传大藏经|83|B 大藏经补编|169|

例如，想知道《杂阿含经》在什么语境里谈「无常」，先按题名找书。**大正藏 → 阿含部 → 第二册**里，T02n0099 和 T02n0101 都题为《杂阿含经》，T02n0100 是《别译杂阿含经》。选定经号后再查正文，能避免把三个文件的命中混在一起。

### 目录格式与覆盖率

- 输入目录可含 `foreader2/fodian/toc.xml`，或直接指向 toc.xml 所在目录。BOOK 下按 DIR 嵌套，ITEM 的 FILE 对应唯一的 UTF-8 文本文件名，大小写不敏感。支持目录列出的散装 txt 与递归发现的 7z 包内 txt。压缩包内多出的文本也收录，藏别留空。不要混放无关压缩包。
- 默认库为 `~/.local/share/sutra-lens/library.sqlite3`。用环境变量 `SUTRA_LENS_DB` 或在子命令前加 `--db PATH` 切换。已有库需用 `build ROOT --replace` 明确替换。先在临时目录构建，成功后整体替换。请先看 stats 并保留原件，缺件也能建库。
- 可追加 `--glossary FILE`。UTF-8 TSV 无表头，每行依次是词目、解释、出处。仅检索词目。未解析专有 fodict.bin。
- stats 按目录文件名统计 catalog、matched、missing。uncatalogued 是包内额外文件，empty 是空文本。collections 的 null 键指未编目。一个文件可能含多卷、序跋和附录，同一作品也可能分散或重复。文件覆盖率无法证明经文完整或校勘正确。

## 如何核验

1. 查题名后按完整 ID 限定作品。按 `--limit 5 --offset 0` 分页，下一页用 next_offset。全库结果按导入顺序返回，注疏可能先于经文。查询最长 512 字符。
2. `--exact` 检查同一原始行中的连续子串，含标点和空格。默认用 Unicode NFKC、小写、OpenCC TSCharacters 单字首选映射和少量补充异体，去除基本多文种平面的标点与分隔符、空白。三字以上归一查询用三元组筛选再检查子串。短词和全库逐字核验可能较慢。没有跨行拼接、上下文消歧或全量异体覆盖。归并可能误合，漏检时拆词、换字形并查相邻行。只把 `verbatim` 当作逐字命中。
3. 引用格式为 `ID:源文件行号@原始文件SHA256前16位`。行号从 1 开始，空行参与计数但不返回，保留非空行原文和缩进。行号只对应此电子文本，不能当作印本页栏行。简写可省略摘要，复核请保留完整引用。info 含完整摘要、相对来源、成员名、原目录题签、藏别、部类、册号和经号。
4. `credit_candidate` 来自开头 14 行，可能是序作者。另查前 120 个非空行内的译署候选及引用。卷题从相邻标题样式推测，体裁按题名关键词推测。所有 candidate、inferred 字段都需人工核实。
5. related 优先给出金刚经题首互见组，T07n0220C 仅看第九会，236 A/B 分列。其他 T 系文本解析题首简单数字及短区间，忽略复杂会次等，缺线索时退回归一同名。互见、同名均可能包含重刊、分卷或不同作品。用 `compare REF1 REF2 --radius 2` 并读左右两组上下文，须自行选择两个锚点，程序不认定段落对应。未检出时报告查词和范围，不据此判伪。

## MCP 与 Skill

- **CLI** 是终端命令。自己建库、查原文、复核引文，只需它。
- **MCP** 让支持 stdio 的客户端启动本地子进程，调用只读的 `research` 工具。本地模式无需填 URL、端口或密钥。公共入口只支持上方的受限检索。
- **[Skill](sutra_lens/SKILL.md)** 是给 Agent 的研究步骤，需配合可执行的 CLI 或已接通的 MCP。它不包含数据库，也不会建立连接。

**片段可能离开本机。** 使用远程模型时，客户端可能把查询词、原文片段和上下文发送给模型服务。若版本许可或保密要求不允许外传，或权限尚不明确，请仅用本地 CLI，或确认客户端与模型全程离线后再接入。

### 生成配置并连接

激活环境后执行下面的命令。第一行指向刚才验证过的经文库。

```sh
db="$HOME/SutraLens/T.db"
sutra-lens --db "$db" stats
python - "$db" <<'PYTHON'
import json, os, shutil, sys
exe = shutil.which("sutra-lens")
db = os.path.abspath(sys.argv[1])
assert exe and os.path.isfile(db), "Check PATH and database"
server = {"command": os.path.abspath(exe), "args": ["--db", db, "mcp"]}
print(json.dumps({"mcpServers": {"sutra-lens": server}}, ensure_ascii=False, indent=2))
PYTHON
```

1. 在客户端的 MCP 设置中选本地命令或 stdio。支持 `mcpServers` 的客户端可合并输出的 JSON，只在现有对象中添加 `sutra-lens`，保留其他服务。分栏表单里，command 填输出的可执行文件绝对路径，args 按顺序分三项填 `--db`、数据库绝对路径、`mcp`。不要填 shell 变量或把整条命令塞进 command。
2. 保存后重新加载 MCP 服务或完全重启客户端，开启新会话。检查工具列表中有 `research`。客户端若只接受 HTTP 地址，无法直接使用本项目。
3. 先让助手「调用 research，参数用 `{"action":"stats"}`，报告藏别、匹配数和缺件」。与终端结果核对。确认有大正藏后再查原文。
4. 向离线助手发送「用 research 查 T02n0099 的题名，逐字搜索『无常』，取第一处完整 ref，回读前后各两行，列出原句和来源」。可依次检查以下调用参数，每行一次，最后一行按实际结果替换。

```jsonl
{"action":"info","work":"T02n0099"}
{"action":"search","scope":"text","query":"无常","work":"T02n0099","exact":true,"limit":1}
{"action":"context","query":"T02n0099:16@026287a2dbde291f","radius":2}
```

`related` 用 work，`compare` 用 query 和 other 分别传两个引用。工具不能建库或临时换库。

### 可选安装 Skill

以读取该目录的 Codex 为例，执行 `sutra-lens install-skill "$HOME/.codex/skills"`。检查输出目录有 `SKILL.md`，重载技能或打开新会话，请助手按 sutra-lens 技能先查 stats。若用 CLI，确保助手能找到程序并明确指定同一数据库。已有同名目录时安装会停止，先对照现有内容，保留自己的修改。

## 常见问题

|现象|检查方法|
|---|---|
|没有 OK、缺少 venv、fts5 或 trigram|检查解释器版本和 venv 组件。换用带相应 SQLite 功能的 Python，在新目录重建环境并重新测试。|
|找不到 sutra-lens 或 MCP 启动失败|重新激活环境，运行 `command -v sutra-lens` 和 `sutra-lens --help`。确认客户端有权读取路径，按上文重新生成配置。手动执行 mcp 会等待标准输入，按 Ctrl+C 结束。|
|下载失败、清单或包摘要不符|见[目录与校验](EDITIONS.md#目录与校验)，核对同一批次文件并重新取得可信副本，不跳过校验。|
|Database exists 或无法打开库|已有库直接查 stats。新建时选未占用的文件名，检查父目录权限；切换目录后使用绝对路径，`--db` 放在子命令之前。|
|Unknown work 或 hits 为空|先看 stats 是否包含大正藏，确认经号与大小写。查题名去掉 --work，查正文先去掉 --exact，再缩短查词。|
|Source digest changed 或找不到该行|检查所选库和来源，重新检索并记录新 ref。保留旧引用以便追溯，不删摘要来绕过核验。|

## 数据与许可

本仓库的代码、说明和测试材料采用 [MIT](LICENSE)。未附带佛典、辞典、索引、第三方程序或转换字表。MIT 许可不涵盖另行取得的电子整理本或辞典。请将原件和含原文的索引保留在本地，引用、修改或传播前逐项核对来源及版本许可。[CBETA 版权宣告](https://cbeta.org/copyright) 可供核对相关来源，不能据此推定其他整理本的许可。依赖各自适用原许可。

汉文佛典是中华文化的重要遗产。谨向历代翻译、校勘、整理与传承这些典籍的大德致敬。

[开发者测试附录](DEVELOPMENT.md)
