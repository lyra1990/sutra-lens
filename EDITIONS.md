# Sutra Lens 阅读版与分藏包

本页仅适用于本地已有且获准使用的电子资料。项目未提供经文下载。已有 read 目录可直接双击 index.html。需要建库时先[安装检索工具](README.md#安装检索工具)，已有 agent 目录可[直接选装](#已有分藏包时选装)。

## 导出已有的《历代佛教藏经》

自行核对使用条件。保留原件，输出放在仓库和原件之外。输入仅限此版的历代佛教藏经，目录摘要和分藏篇数须匹配。其他版本仍可用原来的 build。首次从 7z 导出需安装 7zz 或 7z。已有 agent 目录可以跳过导出，导入仅用 Python 环境。为全量导出和索引建议预留 8 GiB。

```sh
out="$HOME/SutraLens/edition"
sutra-lens export "/path/to/collection" "$out"
```

将输入换成资料根目录或含 toc.xml 的目录。输出目录须尚不存在。成功会给出 manifest 摘要与各藏数量，并生成 read 和 agent 两个目录。只想阅读可到这里停下。遇到目录摘要不符时，先确认输入位置，其他目录格式兼容的版本可用 [build](README.md#从获准使用的本地资料建库)。

## 已有分藏包时选装

用当前主分支安装的工具可以导入早期包和新包。旧发行版工具可能无法识别新包。将下方 packs 指向实际含 manifest.json、SHA256SUMS 和所选 ZIP 的目录。三个 setup 任选一个，每次生成独立的库，无需解压 ZIP。以下以默认目录为例。

**大正藏** 适合查《杂阿含经》，默认只需 T.zip。

```sh
packs="$HOME/SutraLens/edition/agent"
sutra-lens --db "$HOME/SutraLens/T.db" setup --from "$packs"
sutra-lens --db "$HOME/SutraLens/T.db" stats
```

**指定多藏** 用[藏别代号](README.md#在大正藏里查杂阿含经)以英文逗号连接，不加空格。例如同时导入大正藏和卍续藏。

```sh
packs="$HOME/SutraLens/edition/agent"
sutra-lens --db "$HOME/SutraLens/selected.db" setup --from "$packs" --collections T,X
sutra-lens --db "$HOME/SutraLens/selected.db" stats
```

**全部 15 藏** 需要所有 ZIP。

```sh
packs="$HOME/SutraLens/edition/agent"
sutra-lens --db "$HOME/SutraLens/full.db" setup --from "$packs" --collections all
sutra-lens --db "$HOME/SutraLens/full.db" stats
```

检查 selected 和 missing。目录匹配数加未编目文件数，以上三种应分别为 3,019、4,252 和 4,909。扩充范围时另建新库。setup 不覆盖已有库，不改客户端配置。接下来按[查原文](README.md#在大正藏里查杂阿含经)和 [MCP 与 Skill](README.md#mcp-与-skill) 指向同一个文件。权限未明时请全程离线。

## 目录与校验

- 双击 read/index.html 逐层阅读，Markdown 入口为 read/README.md。目录按藏别、部类、册、经号与题签组织。无部类沿用「未分部」，包内额外文本归「未编目」，未推定题名。完整编号区分同名、异译和分册。文件名中的部分符号已替换，完整题签见 locations.json。正文保留原字节，包括可能存在的 BOM、空行、异常字符和图像标记。未嵌入图像和字体。
- agent/manifest.json 记录格式、版本、篇数、包大小和 SHA-256。ZIP 中的 catalog.json 逐篇记录来源、成员名、目录、阅读路径和摘要。setup 校验所选包和正文，按编号在临时目录写入文本，再从原行重建 SQLite。stats 给出版本、选择和清单摘要。未编目在旧版统计字段 collections 下仍归 null。
- 离线导入默认对照同目录 SHA256SUMS，可另传 `--sha256 清单摘要` 对照可信渠道留下的值。同目录校验仅能发现损坏，不能证明来源。请仅导入可信资料。

## 随附说明核对范围

本次只核查 中华佛典宝库《历代佛教藏经》（构建 201607220119）的随附材料。以下记录说明公开范围的选择，未推断任何外部版本的许可。

|随附位置|查到的内容和适用范围|
|---|---|
|BUILDID 与 foreader2/fodian/repository.properties|构建 201607220119。中华佛典宝库《历代佛教藏经》，标识 fodian_baoku_j，元数据更新日 2016-07-10，简体中文 UTF-8。可据此注明整理来源，未见允许重打包公开下载的条款。|
|foreader2/help/index.html、fodict2/help/index.html、程序关于与致谢文字|介绍阅读、导出和辞典安装等功能，致谢提到 CBETA。未见将导出能力或致谢转为对这套电子版的传播授权。|
|foreader2/fodian/index.html、toc.xml、15 藏的正文及文末|目录提供分类与题签。全文关键词复查中，B28n0157 有作者谈本人作品翻刻的文字，无法据此确认合编文件和电子整理层的授权。T77n2414 的英文版权字样混在异常字符中，不能据此确认授权。未确认可独立公开的分项。|
|repo 下 28 份 repository.properties|分列辞典或工具书的名称、版本或厂商等，未找到覆盖其专用数据的再分发依据。未解析专有辞典。|
|其他目录|国家图书馆善本佛典、近代新编文献属独立资料库。图像、字体、运行环境和程序也不在本次 15 藏范围。|

本次核对未逐句审定每一篇文献。尚需能对应具体文件或整套电子整理版的授权，涵盖原文、目录信息和可还原原文的数据包公开传播，以及署名、用途和改编条件。在确认前，真实阅读版、数据包和索引均只留在本地。
