# 开发者测试附录 · Developer tests

D 包只有两篇自编的检索操作说明，不含经文，不能用作佛典证据。The two original D fixtures contain no scripture. Use them only to test the software. [浏览测试输出](examples/reading/README.md) · [测试包](https://github.com/lyra1990/sutra-lens/releases/tag/v0.2.1)

在[安装](README.md#安装检索工具)后的新工作目录运行。setup 下载并核对 D 包。预期 selected 为 D、matched 为 2、lines 为 9，missing 为空。

```sh
sutra-lens --help
sutra-lens --db demo.db setup --demo
sutra-lens --db demo.db stats
sutra-lens --db demo.db search 雜阿含經 --scope title
sutra-lens --db demo.db info D01n0001
sutra-lens --db demo.db search 查大正藏雜阿含經先核對經號
sutra-lens --db demo.db search 查大正藏雜阿含經先核對經號 --exact
sutra-lens --db demo.db context D01n0001:4@0098993597ecbd6e --radius 1
sutra-lens --db demo.db compare D01n0001:4 D01n0002:3
```
题名会找到 D01n0001 和 D01n0002。长句检索返回「查大正藏《杂阿含经》，先核对经号。」并标为 `normalized`。加上 `--exact` 会得到空的 `hits`，因为字形与标点有别。复制结果里的完整 `ref` 给 `context`，在 `anchor` 核对原句。最后一条分别显示左右两处上下文。

若想试词表，在已下载的仓库根目录、已激活的环境中另建一库。演示 ZIP 不带词表。

```sh
sutra-lens --db "$HOME/SutraLens/terms.db" build examples/demo --glossary examples/terms.tsv
sutra-lens --db "$HOME/SutraLens/terms.db" search 雜阿含經 --scope term
```

离线时将同一版 D.zip、manifest.json 和 SHA256SUMS 放在一起，运行 `sutra-lens --db offline.db setup --demo --from "/path/to/folder"`。在仓库根目录运行下列测试，未安装 7-Zip 时压缩包测试会跳过。

```sh
python -m pip install -e . pytest
python -m pytest -q
work=$(mktemp -d)
sutra-lens export examples/demo "$work/sample" --demo
```
