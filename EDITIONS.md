# 14.2 阅读版与 Agent 包

## 先看能公开使用的内容

[在线浏览自编阅读版](examples/reading/README.md) · [v0.2.1 发布页](https://github.com/lyra1990/sutra-lens/releases/tag/v0.2.1)

代码、说明、围绕《杂阿含经》自编的检索练习及其 D 包采用 [MIT](LICENSE)。发布页只提供这份演示数据。演示版含两篇短文，不提供佛典检索结果。用本地安装的命令行工具即可下载并建库。

```sh
work=$(mktemp -d)
sutra-lens --db "$work/demo.db" setup --demo
sutra-lens --db "$work/demo.db" search 雜阿含經
```

断网时可将同一发行版的 D.zip、manifest.json、SHA256SUMS 放在同一目录，使用 `setup --demo --from 目录`。在仓库根目录运行 `sutra-lens export examples/demo "$work/sample" --demo` 可自己生成阅读目录和包。此包不含词表，查词演示见 [README](README.md)。

## 在本地处理已有的 14.2

自行核对使用条件。保留原件，输出放在仓库和原件之外。输入仅限此版的历代佛教藏经，目录摘要和分藏篇数须匹配。其他版本仍可用原来的 build。首次从 7z 导出需安装 7zz 或 7z。已有 agent 目录可以跳过导出，导入仅用 Python 环境。为全量导出和索引建议预留 8 GiB。

```sh
out="$HOME/SutraLens-14.2"
sutra-lens export "/path/to/14.2 Da Zheng Zang" "$out"
sutra-lens --db "$out/T.db" setup --from "$out/agent"
sutra-lens --db "$out/full.db" setup --from "$out/agent" --collections all
sutra-lens --db "$out/selected.db" setup --from "$out/agent" --collections T,X
sutra-lens --db "$out/T.db" search 雜阿含經 --scope title
```

三个 setup 示例任选其一。T 为默认大正藏。可按首页字母组合选装，保留清单、校验文件和所选 ZIP 即可。程序不覆盖已有目标库，不改客户端配置。只输入 setup 会说明当前没有真实资料的公开下载。连接 [MCP 和 Skill](README.md#mcp-与-skill) 时指定同一个数据库。权限未明时请全程离线。

- 双击 read/index.html 逐层阅读，Markdown 入口为 read/README.md。目录按藏别、部类、册、经号与题签组织。无部类沿用「未分部」，包内额外文本归「未编目」，未推定题名。完整编号区分同名、异译和分册。文件名中的部分符号已替换，完整题签见 locations.json。正文保留原字节，包括可能存在的 BOM、空行、异常字符和图像标记。未嵌入图像和字体。
- agent/manifest.json 记录格式、版本、篇数、包大小和 SHA-256。ZIP 中的 catalog.json 逐篇记录来源、成员名、目录、阅读路径和摘要。setup 校验所选包和正文，按编号在临时目录写入文本，再从原行重建 SQLite。stats 给出版本、选择和清单摘要。未编目在旧版统计字段 collections 下仍归 null。
- 下载演示包时，工具内置清单摘要。离线导入默认对照同目录 SHA256SUMS，可另传 `--sha256 清单摘要` 对照可信渠道留下的值。同目录校验仅能发现损坏，不能证明来源。请仅导入可信资料。

## 随附说明核对范围

本次只核查 14.2 自带材料。以下记录说明公开范围的选择，未推断任何外部版本的许可。

|随附位置|查到的内容和适用范围|
|---|---|
|BUILDID 与 foreader2/fodian/repository.properties|构建 201607220119。中华佛典宝库《历代佛教藏经》，标识 fodian_baoku_j，元数据更新日 2016-07-10，简体中文 UTF-8。可据此注明整理来源，未见允许重打包公开下载的条款。|
|foreader2/help/index.html、fodict2/help/index.html、程序关于与致谢文字|介绍阅读、导出和辞典安装等功能，致谢提到 CBETA。未见将导出能力或致谢转为对这套电子版的传播授权。|
|foreader2/fodian/index.html、toc.xml、15 藏的正文及文末|目录提供分类与题签。全文关键词复查中，B28n0157 有作者谈本人作品翻刻的文字，无法据此确认合编文件和电子整理层的授权。T77n2414 的英文版权字样混在异常字符中，不能据此确认授权。未确认可独立公开的分项。|
|repo 下 28 份 repository.properties|分列辞典或工具书的名称、版本或厂商等，未找到覆盖其专用数据的再分发依据。未解析专有辞典。|
|其他目录|国家图书馆善本佛典、近代新编文献属独立资料库。图像、字体、运行环境和程序也不在本次 15 藏范围。|

本次核对未逐句审定每一篇文献。尚需能对应具体文件或整套电子整理版的授权，涵盖原文、目录信息和可还原原文的数据包公开传播，以及署名、用途和改编条件。在确认前，真实阅读版、数据包和索引均只留在本地。
