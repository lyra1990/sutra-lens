# Sutra Lens · 佛典检索与引文核验

[English quick start](QUICKSTART.md) · [研究 Skill](sutra_lens/SKILL.md) · [MIT](LICENSE)

汉文佛典是中华文化的重要遗产。今天能读到这些典籍，得益于历代大德的翻译、校勘、整理与传承。谨向他们致敬。

Sutra Lens 让读者从一句话查回原文，核对署名和上下文，辨别逐字引文与简繁异文，也能把两段文字并排读。安装依赖后，建库和检索都能在本机断网运行，**无需租用服务器，也无需连接维护者的电脑**。

仓库只提供工具、文档和自编样本，不附全藏或预建索引。我们尚未确认整套电子整理本的再分发许可。使用或分享电子文本前，请另行核对该版本的[使用条件](#数据与许可)。

## 直接浏览或一键建库

[浏览自编阅读版](examples/reading/README.md) · [下载演示包](https://github.com/lyra1990/sutra-lens/releases/tag/v0.2.0) · [14.2 本地导出、分藏安装与授权核对](EDITIONS.md)

使用 Python 3.11+ 和支持 FTS5 trigram 的 SQLite。macOS 或 Linux 下，在新目录运行以下命令。setup 会下载并校验两篇自编样本，再建离线索引。已有真实资料可按上方指南导出阅读版、选装大正藏或全 15 藏。

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install "https://github.com/lyra1990/sutra-lens/releases/download/v0.2.0/sutra_lens-0.2.0-py3-none-any.whl"
sutra-lens --db demo.db setup --demo
sutra-lens --db demo.db search 紙舟
```

## 没有佛典资料也能试用

用虚构的《纸舟记》练习建库、简繁检索、逐字核验、查词和并读。样本不含佛典，检索结果仅供熟悉操作。

需要 Python 3.11+，以及支持 FTS5 trigram 的 SQLite。以下命令适用于 macOS 或 Linux。在仓库根目录执行。

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install .
demo=$(mktemp -d)
sutra-lens --db "$demo/demo.db" build examples/demo --glossary examples/terms.tsv
sutra-lens --db "$demo/demo.db" search 眾人折紙舟試水
sutra-lens --db "$demo/demo.db" search 眾人折紙舟試水 --exact
sutra-lens --db "$demo/demo.db" search 紙舟 --scope term
sutra-lens --db "$demo/demo.db" context D01n0001:4 --radius 1
sutra-lens --db "$demo/demo.db" compare D01n0001:4 D01n0002:3
```

第一次检索会返回「众人折纸舟，试水深浅。」及原始缩进，标记为 `normalized`。第二次要求逐字匹配，结果为空。将结果里的完整 `ref` 交给 context，能同时检查版本。

## 从获准使用的本地资料建库

完成上面的安装后，将示例路径换成来源可信、获准使用的资料目录。先查题名，再用结果中的作品 ID 替换下方示例经号。读取压缩包还需要 PATH 中的 7zz 或 7z。程序通过标准输出读取压缩包并核对非空成员 CRC，不启动资料包自带的软件。单个包需能在内存中解开。建库前留出数 GB 空间，重建期间新旧索引同时占空间。

```sh
sutra-lens build "/path/to/collection"
sutra-lens stats
sutra-lens search 金剛般若 --scope title
sutra-lens info T08n0235
sutra-lens search 无所住 --work T08n0235 --exact
sutra-lens related T08n0235
sutra-lens search 無所住 --work T08n0236A
```

- 输入目录可含 `foreader2/fodian/toc.xml`，或直接指向 toc.xml 所在目录。参照 [目录示例](examples/demo/toc.xml)，BOOK 下按 DIR 嵌套，ITEM 的 FILE 对应唯一的 UTF-8 文本文件名，大小写不敏感。支持目录列出的散装 txt 与递归发现的 7z 包内 txt。压缩包内多出的文本也收录，藏别留空。不要混放无关压缩包。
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

**片段可能离开本机。** 使用远程模型时，客户端可能把查询词、原文片段和上下文发送给模型服务。若版本许可或保密要求不允许外传，或权限尚不明确，请仅用本地 CLI，或确认客户端与模型全程离线后再接入。

让支持 stdio MCP 的 Agent 在本机启动只读查询工具。先用 CLI 建库，再将下方两处路径换成程序和数据库的绝对路径。试用时可用 `echo "$demo/demo.db"` 查看样本库路径。省略 `--db` 和其后的路径可用默认库。

```json
{
  "mcpServers": {
    "sutra-lens": {
      "command": "/absolute/path/to/.venv/bin/sutra-lens",
      "args": ["--db", "/absolute/path/to/library.sqlite3", "mcp"]
    }
  }
}
```

连接样本库后，可请 Agent「用 Sutra Lens 查『纸舟』，列出原句、完整引用和前后各一行」。

工具 `research` 的 action 可为 stats、search、info、related、context、compare。参数同 CLI，context 的引用放 query，compare 的两处引用分别放 query 和 other。示例调用参数为 `{"action":"search","query":"纸舟","scope":"text","exact":true,"limit":3}`。只读工具无法建库或指定其他数据库。

执行 `sutra-lens install-skill ~/.codex/skills` 可在指定技能目录安装 SKILL.md，已存在时停止。重新载入客户端，并确保 CLI 在 PATH 中或 MCP 已连接。

## 数据与许可

本仓库的代码、说明和自编样本采用 MIT。未附带佛典、辞典、索引、第三方程序或转换字表。MIT 许可不涵盖另行取得的电子整理本或辞典。请将原件和含原文的索引保留在本地，引用、修改或传播前逐项核对来源及版本许可。[CBETA 版权宣告](https://cbeta.org/copyright) 可供核对相关来源，不能据此推定其他整理本的许可。依赖各自适用原许可。

开发测试在虚拟环境中运行 `python -m pip install -e . pytest` 和 `python -m pytest -q`。没有 7-Zip 时会跳过压缩包测试。
