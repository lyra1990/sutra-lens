# Sutra Lens offline quick start

Use Python 3.11+ with SQLite FTS5 and the trigram tokenizer. From the repository root on macOS or Linux, try the original fictional sample first.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install .
demo=$(mktemp -d)
export SUTRA_LENS_DB="$demo/demo.db"
sutra-lens build examples/demo --glossary examples/terms.tsv
sutra-lens stats
sutra-lens search 紙舟 --scope title
sutra-lens search 眾人折紙舟試水
sutra-lens search 众人折纸舟 --exact --work D01n0001
sutra-lens context D01n0001:4 --radius 1
sutra-lens related D01n0001
sutra-lens compare D01n0001:4 D01n0002:3
sutra-lens search 紙舟 --scope term
unset SUTRA_LENS_DB
```

Use `sutra-lens build /path/to/collection` for trusted local material you have permission to use. See the demo XML for the expected layout. Supply UTF-8 text files or install 7zz or 7z for compressed collections. The default database is `~/.local/share/sutra-lens/library.sqlite3`. Check missing and extra members with stats. Keep the database private as it contains source text.

A citation records the work ID, one-based physical text line and a prefix of the file digest. Pass a complete ref to context to catch source changes. These are digital line numbers only. Normalization folds some traditional and variant characters and removes punctuation and whitespace. Verify exact quotes with --exact. Neither mode spans lines. Related works and inferred metadata require human review. Choose each comparison anchor independently.

Run `sutra-lens mcp` for the read-only stdio tool research. See [client configuration](README.md#mcp-与-skill). Install the Chinese research guide with `sutra-lens install-skill ~/.codex/skills`. A cloud client may transmit search results. No third-party collections are included or licensed by this project.
