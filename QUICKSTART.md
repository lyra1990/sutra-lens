# Sutra Lens

Read Chinese Buddhist texts, verify quotations and sources, and compare translations.

**Public read-only MCP** · `https://reader-164855955130.us-central1.run.app/mcp`

Use Streamable HTTP without credentials. Allow 120 seconds for cold starts. Copy this into an MCP client.

> Connect to https://reader-164855955130.us-central1.run.app/mcp and call research with scope=text, work=T08n0235 and query=应无所住. Show a short excerpt, title, volume and full ref, marking any cuts.

Search titles with scope=title or specify a work for text. Use 2–24 Chinese characters. Up to two hits include at most 18 characters on each side. No paging, full texts or downloads. The source is 中华佛典宝库. Redistribution terms for this digital edition remain unconfirmed. Keep personal information out of queries.

Shared networks share limits of 6 calls and 36 total requests per minute, 24 calls and 150 requests per 12 hours. Twelve excess attempts in five minutes pause that network for 12 hours. Eight such networks or exceeding 120 calls or 1,200 requests in a 12-hour window pauses public access for 12 hours. Follow Retry-After. Blocked retries do not extend a pause.

**Local use** requires local material or an existing index.

**[Read a text](#read-a-text)** with a local reading edition · **[Ask an agent](#ask-an-agent)** with a local database, collection packages or catalog and texts · [中文](README.md)

## Read a text

Double-click the local `read/index.html`. Choose **T · 大正藏 → 01阿含部 → T02 → T02n0099 杂阿含经**. Press Cmd+F or Ctrl+F and enter 无常. No installation is necessary. If you have the original files, ask an agent to export the reading tree.

## Ask an agent

Select the folder containing the local texts or index in an agent with local file and command access. A remote model may receive text and surrounding lines. If permission is unclear, use a fully offline agent and model or the CLI. Copy this request.

> Follow https://github.com/lyra1990/sutra-lens and check only my selected folder. Reuse an existing Sutra Lens database and tools. For local packages or a catalog with source texts, check Python and SQLite, install missing tools and dependencies automatically from the project’s main branch in a separate environment, and build a fresh index, preferring Taishō. Export a reading tree and link its home page if the source supports it. Never overwrite files, upload material or seek other texts. If the material or Taishō is missing, explain what is missing and stop. Verify stats and the title of T02n0099, search for the literal 无常, check two lines on each side using the full ref, then give me the original passage, title, volume, work ID, source and complete citation.

## Install the CLI

On macOS or Linux, check `python3 --version`. Use Python 3.11+ with venv and pip. Substitute `python3.12` if needed. Start in a new directory. The final command checks SQLite FTS5 and its trigram tokenizer.

```sh
mkdir -p "$HOME/SutraLens"
cd "$HOME/SutraLens"
python3 -m venv .venv
. .venv/bin/activate
python -c "import sys,sqlite3; assert sys.version_info >= (3,11); sqlite3.connect(':memory:').execute(\"CREATE VIRTUAL TABLE probe USING fts5(t, tokenize='trigram')\"); print('OK')"
```

After `OK`, install the software and dependencies online. Indexing and search work offline.

```sh
python -m pip install "https://github.com/lyra1990/sutra-lens/archive/refs/heads/main.zip"
sutra-lens --help
```

If this environment already has the released wheel, pip may skip the update because the software version is unchanged. With dependencies already installed, refresh only the tool using

```sh
python -m pip install --force-reinstall --no-deps "https://github.com/lyra1990/sutra-lens/archive/refs/heads/main.zip"
```

To resume in a new terminal, run these two lines.

```sh
cd "$HOME/SutraLens"
. .venv/bin/activate
```

## Index authorized local material

Skip this section if you already have a database. For a catalog with listed UTF-8 text files, point src at the directory containing toc.xml or its parent tree containing foreader2/fodian. For 7z archives, check `command -v 7zz || command -v 7z` first.

```sh
src="/path/to/collection"
sutra-lens --db "$HOME/SutraLens/T.db" build "$src"
sutra-lens --db "$HOME/SutraLens/T.db" stats
```

For the verified collection (中华佛典宝库《历代佛教藏经》, build 201607220119), you can also export a reading tree and packages. Choose a new output outside the source. Skip export if you already have the agent folder. Set packs to the folder with manifest.json, SHA256SUMS and the selected ZIP files. Pick **one** setup line. The default T covers the Taishō canon. [See all 15 codes](README.md#在大正藏里查杂阿含经).

```sh
sutra-lens export "/path/to/collection" "$HOME/SutraLens/edition"
packs="$HOME/SutraLens/edition/agent"
sutra-lens --db "$HOME/SutraLens/T.db" setup --from "$packs"
sutra-lens --db "$HOME/SutraLens/selected.db" setup --from "$packs" --collections T,X
sutra-lens --db "$HOME/SutraLens/full.db" setup --from "$packs" --collections all
```

## Check a citation in a real database

Set db to the local database path. Check stats for missing files and collections. T alone has 3,016 catalog matches and three extra files in this edition. A direct build may omit selected. In Taishō volume 2, T02n0099 and T02n0101 share a title. Check info before searching within a work.

```sh
db="$HOME/SutraLens/T.db"
sutra-lens --db "$db" stats
sutra-lens --db "$db" search 雜阿含經 --scope title
sutra-lens --db "$db" info T02n0099
sutra-lens --db "$db" search 无常 --work T02n0099 --exact --limit 1
sutra-lens --db "$db" context T02n0099:16@026287a2dbde291f --radius 2
```

Use the full ref returned by your search. It includes a one-based physical line number and the first 16 hex digits of the file SHA-256. Printed pages may differ. Only `verbatim` confirms a literal substring. Normalization folds some variants and removes punctuation and whitespace. Neither mode spans lines.

```sh
sutra-lens --db "$db" related T02n0099
sutra-lens --db "$db" search 無常 --work T02n0100 --limit 1
sutra-lens --db "$db" compare T02n0099:16@026287a2dbde291f T02n0100:16@173535caf6038f99 --radius 2
```

T02n0100 is 別譯雜阿含經. Both examples happen to hit line 16. Verify the speakers and context yourself. Related works are leads and compare does no automatic alignment.

## Connect an agent

**Check permissions before connecting.** Even with a local index, a client using a remote model may send queries, excerpts and surrounding lines to the model provider. If transmission is restricted or permission is unclear, use the CLI alone or keep both the client and model offline.

The CLI works on its own. MCP lets an agent launch a local read-only subprocess over stdio. This local mode supports the full tool set. The optional [Skill](sutra_lens/SKILL.md) gives research instructions and requires CLI or MCP access. Run `sutra-lens install-skill "$HOME/.codex/skills"` for clients using that directory, then reload skills. Existing directories are preserved.

Generate absolute paths in the activated environment. Use the database you just checked.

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

Merge the JSON into the client’s MCP settings, preserving other servers. For form-based clients select stdio, put the executable in command and enter three separate arguments in order. Save, reload servers or restart the client and open a new conversation. Look for `research`.

1. Call `{"action":"stats"}` and compare with CLI stats. Confirm that Taishō is present.
2. Try `{"action":"info","work":"T02n0099"}`, then `{"action":"search","work":"T02n0099","query":"无常","exact":true,"limit":1}`.
3. Substitute the returned ref in `{"action":"context","query":"T02n0099:16@026287a2dbde291f","radius":2}`. Verify the anchor against CLI output.

## Troubleshooting

- A failed SQLite check requires a compatible Python build. Recreate the environment with that interpreter. If the command is missing, reactivate and check `command -v sutra-lens`.
- For an existing database use stats or choose a fresh filename. Keep `--db` before the subcommand. If a work is missing, check the selected collections and verify the ID with a title search.
- Replace damaged files from a trusted copy. If a citation digest changes, search again in the intended edition and keep the old citation for comparison.
- If MCP fails, verify both absolute paths, file permissions and stdio support. Running mcp directly waits for client input. Press Ctrl+C to stop.

[Developer tests](DEVELOPMENT.md) · Check the rights for the edition in use before sharing. MIT covers only the software, documentation and test material.
