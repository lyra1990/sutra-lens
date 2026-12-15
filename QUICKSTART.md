# Sutra Lens offline quick start

Chinese Buddhist texts are an important part of China’s cultural heritage. We honor the generations of Buddhist masters and scholars who translated, collated, edited and passed down these texts.

After installation, Sutra Lens builds and searches a SQLite index offline. **No rented server or connection to the maintainer’s computer is needed.**

This repository includes only the tools, documentation and original samples. It ships neither a complete Buddhist canon nor a prebuilt index. We have not confirmed permission to redistribute the complete digital edition. The cultural importance of these texts does not determine the terms of use for a particular digital edition. Check those terms before sharing excerpts or indexes. The project’s MIT license covers only the tools, documentation and original samples.

## Download and index the sample

Follow the [wheel installation commands](README.md#直接浏览或一键建库). Run `sutra-lens --db demo.db setup --demo` once to download and verify the two original search tutorials on the Saṃyukta Āgama (雜阿含經). [Browse them online](examples/reading/README.md). For an authorized local 14.2 collection, see the [export and package instructions](EDITIONS.md). Use `setup --from /path/to/agent` for T or append `--collections all` or `--collections T,X`. Choose a new database with `--db` before setup. No public 14.2 data download is available.

## Try the demo without a collection

The Saṃyukta Āgama tutorial lets you practice title and glossary searches, compare passages and check literal matches against normalized results. It contains no Buddhist scripture.

Use Python 3.11+ with SQLite FTS5 and the trigram tokenizer. From the repository root on macOS or Linux, try the original search tutorial first.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install .
demo=$(mktemp -d)
export SUTRA_LENS_DB="$demo/demo.db"
sutra-lens build examples/demo --glossary examples/terms.tsv
sutra-lens stats
sutra-lens search 雜阿含經 --scope title
sutra-lens search 查大正藏雜阿含經先核對經號
sutra-lens search 查大正藏 --exact --work D01n0001
sutra-lens context D01n0001:4 --radius 1
sutra-lens related D01n0001
sutra-lens compare D01n0001:4 D01n0002:3
sutra-lens search 雜阿含經 --scope term
unset SUTRA_LENS_DB
```

## Index local texts

The lightweight edition covers the Taishō canon (大正藏, T). The [collection table](README.md#在大正藏里查杂阿含经) lists all 15 collections in this edition. In Taishō volume 2, T02n0099 and T02n0101 share the title 雜阿含經. T02n0100 is 別譯雜阿含經. Start with T02n0099 and inspect the context of 無常.

Use trusted material cleared for the intended use. Follow the [sample catalog](examples/demo/toc.xml) and supply the listed UTF-8 text files. For 7z archives, install `7zz` or `7z`. Replace the path below and use a work ID from the title search in place of the example ID.

```sh
sutra-lens build "/path/to/collection"
sutra-lens stats
sutra-lens search 雜阿含經 --scope title
sutra-lens info T02n0099
sutra-lens search 無常 --work T02n0099
```

The default database is `~/.local/share/sutra-lens/library.sqlite3`. Check missing and extra members with `stats`. Keep the database local because it contains source text.

A citation records the work ID, one-based physical text line and a prefix of the file digest. Pass a complete ref to context to catch source changes. These are digital line numbers only. Normalization folds some traditional and variant characters and removes punctuation and whitespace. Verify exact quotes with --exact. Neither mode spans lines. Related works and inferred metadata require human review. Choose each comparison anchor independently.

## Connect an agent

**Check permissions before connecting.** Even with a local index, a client using a remote model may send queries, excerpts and surrounding lines to the model provider. If transmission is restricted or permission is unclear, use the CLI alone or keep both the client and model offline.

After building the index, adapt the [client configuration](README.md#mcp-与-skill) so the agent starts `sutra-lens mcp` locally over stdio. Set absolute paths for the executable and database. For the demo, run `echo "$demo/demo.db"` in the same shell to find the database. Ask the agent to use the read-only `research` tool to search for `杂阿含经` and return the full citation and surrounding lines. Optionally install the Chinese research guide with `sutra-lens install-skill ~/.codex/skills`.
