<p>
  <a href="https://github.com/tidybytetools">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/tidybytetools/json-repair-lite/main/assets/tidybytetools-lockup-dark.png">
      <img alt="Tidy Byte Tools" src="https://raw.githubusercontent.com/tidybytetools/json-repair-lite/main/assets/tidybytetools-lockup-light.png" height="44">
    </picture>
  </a>
</p>

# json-repair-lite

<!-- tbt-top-cta -->
[![Run it hosted, no install](https://img.shields.io/badge/Run%20it%20hosted-no%20install-0b7285?style=for-the-badge)](https://apify.com/tidybytetools/json-repair?ref=readme_top_button)

**One-line install:** `pipx install json-repair-lite` (or `pip install json-repair-lite`). Hosted runs are pay per use on Apify. Apify's free plan includes monthly credit, enough to try it.

**Install in Claude Code:** `claude mcp add json-repair-lite -- uvx --from "json-repair-lite[mcp]" json-repair-lite-mcp`  
**Use it when you ask:** "Fix this broken JSON."

[![Tests](https://github.com/tidybytetools/json-repair-lite/actions/workflows/tests.yml/badge.svg)](https://github.com/tidybytetools/json-repair-lite/actions/workflows/tests.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](https://github.com/tidybytetools/json-repair-lite/blob/main/LICENSE)
[![Version](https://img.shields.io/github/v/release/tidybytetools/json-repair-lite?label=version)](https://github.com/tidybytetools/json-repair-lite/releases)
[![Apify](https://apify.com/actor-badge?actor=tidybytetools/json-repair)](https://apify.com/tidybytetools/json-repair?ref=readme)
[![PyPI](https://img.shields.io/pypi/v/json-repair-lite)](https://pypi.org/project/json-repair-lite/)
[![OpenSSF Scorecard](https://api.scorecard.dev/projects/github.com/tidybytetools/json-repair-lite/badge)](https://scorecard.dev/viewer/?uri=github.com/tidybytetools/json-repair-lite)
[![Glama](https://glama.ai/mcp/servers/tidybytetools/json-repair-lite/badges/score.svg)](https://glama.ai/mcp/servers/tidybytetools/json-repair-lite)

Free tool that repairs broken or incomplete JSON, including output from language models. Runs offline. No API key.

Need it in the cloud with no install? The pay-per-use version is on [Apify](https://apify.com/tidybytetools/json-repair?ref=readme).

## Is this the right tool?

**Use it when** you have broken or cut-off JSON (for example from a language model) and want it fixed with one command, a pipe, or an MCP tool call, and you do not want to write code.

**Skip it when:**
- You want to call a repair function inside your own Python code. Use the [json_repair](https://github.com/mangiucugna/json_repair) library directly (json-repair-lite uses it for some kinds of damage), or [jsonrepair](https://github.com/josdejong/jsonrepair) for JavaScript.
- You need the model to return JSON that matches a schema. Ask the model for structured output instead; a repair step cannot know what you meant.
- The text is not close to JSON at all. It will exit with an error instead of guessing.

**Alternative to:** json_repair (library, Python), jsonrepair (library, JavaScript). This one is a ready command and MCP server around the same job, with JSON Lines support.

## Example

Input (this is not valid JSON: unquoted keys, single quotes, and a trailing comma):

```
{name: 'Ada', ok: true, trailing: 'comma',}
```

Output from an actual run of `json-repair-lite`:

```json
{
  "name": "Ada",
  "ok": true,
  "trailing": "comma"
}
```

Already-valid JSON is left alone and reported honestly as `wasValid: true`.

![A terminal run of json-repair-lite turning messy JSON into valid JSON](https://raw.githubusercontent.com/tidybytetools/json-repair-lite/main/docs/demo.gif)

Plain code, not AI, so the same input always gives the same output. Runs on your own computer. MIT license. Works with Python 3.10 and newer, on Windows, Mac and Linux.

Also searched as: ES: reparar JSON, JSON roto / PT: reparar JSON / DE: JSON reparieren / FR: réparer un JSON cassé / JA: 壊れたJSONを修復

## Benchmark

- json-repair-lite fixes 40/40 broken JSON cases exactly, with types kept. json_repair fixes 37/40. On a 2 MB file it runs at 10.6 MB/s, vs 3.33 MB/s for json_repair.

![Benchmark chart](https://tidybytetools.com/benchmarks/charts/json-accuracy.png)

Where we lose: cold start (0.048 vs 0.017 for demjson3 (non-strict)); peak memory (45 vs 35.2 for demjson3 (non-strict)).

All numbers, charts, losses and how to rerun it: [tidybytetools.com/benchmarks](https://tidybytetools.com/benchmarks/). Benchmark run: 2026-12-21 17:01 UTC.

## Links

- **[Apify (no-install cloud version)](https://apify.com/tidybytetools/json-repair?ref=readme)** — pay $0.001 per document; already-valid JSON is reported honestly
- **[Website](https://tidybytetools.com/tools/json-repair-lite/?utm_source=github&utm_medium=readme&utm_campaign=json-repair-lite)** — product page with options
- **[Free agent skill](https://github.com/tidybytetools/json-repair-skill)** — the same repair as a `SKILL.md` for Claude Code, Cursor and Codex
- **[Fix Broken JSON in your browser](https://huggingface.co/spaces/runescapeprivateservers/fix-broken-json)** — paste broken JSON, get valid JSON, nothing to install

<!-- mcp-name: io.github.tidybytetools/json-repair-lite -->
<!-- mcp-name: com.tidybytetools/json-repair-lite -->

## Install

```
pip install json-repair-lite
```

Or straight from GitHub: `pip install git+https://github.com/tidybytetools/json-repair-lite`

Or use pipx, which keeps it in its own space:

```
pipx install json-repair-lite
```

The basic install is small (about 1 MB). It only adds the [json-repair](https://pypi.org/project/json-repair/) library, which does the repair work.

Want the MCP server for your AI app too? Add the `mcp` extra. It pulls in the bigger `mcp` package, so it is not part of the basic install:

```
pip install "json-repair-lite[mcp]"
```

## Use it

```
printf "{name: 'Ada', ok: true,}" | json-repair-lite
json-repair-lite broken.json
json-repair-lite data.jsonl --json-lines
json-repair-lite broken.json --json     # {"ok": true, "count": 1, "failed": 0, "format": "json", "warnings": [], "documents": [...]}
```

**JSON Lines are found for you.** If the text holds several JSON values (one per line, or stuck together like `{"a":1}{"b":2}`), you get every one of them back. Each value is repaired on its own, and each result is printed as one line of JSON. Before 1.1.0 this kind of input quietly came back as only the last value.

If the values have other text between them, it cannot tell where one ends, so it returns one value and adds a `warning` (in the `--json` output, and on stderr). Nothing is dropped without telling you. `--json-lines` still works if you want every non-empty line treated as its own document.

**Cut-off JSON is flagged.** If the text stops in the middle, the end is closed for you and the result has `"truncated": true`. A key that was cut off right after its name (`{"a": 1, "b"`) or right after the colon (`{"a": 1, "b":`) gets the value `null`. A key cut off in the middle of its name is left out. Before 1.1.0 these came back as an empty string, a missing key, or a stray list.

From Python:

```python
from json_repair_lite import repair_one, repair_text
repair_one("{name: 'Ada',}")["value"]  # {'name': 'Ada'}
repair_text('{"a": 1}\n{"a": 2}')["count"]  # 2
```

`repair_one` raises a `ValueError` if the text holds several separate values, so you never get just one of them by accident. Use `repair_text` for those.

It is also fast. Big files with extra commas before a closing bracket (a very common export bug) are fixed in one quick pass, about 3 times faster than calling the json-repair library alone (7.8 MB/s against 2.4 MB/s on a 2 MB file in our [benchmark](https://github.com/tidybytetools/benchmarks)).

When you run it in a terminal it prints one short line about the Apify version to stderr after the result. It never goes into your JSON output, it only shows when you are looking at a terminal, and `--quiet` turns it off.

## Known limits

- **This is a repair step, not a language model.** It can close missing brackets and fix common syntax issues. It cannot invent the data you meant to write.
- **Some text cannot be repaired.** Those runs exit with an error.
- **Other kinds of damage go through the json-repair library**, so they run at its speed.
- **Local files only.** This free tool does not fetch file links from the internet. The Apify version does.
- **5 MB cap in the MCP file tool.** The command line will read a larger local file, but very large jobs are a better fit for Apify.

## Lite vs Apify

| | lite (free, this repo) | [Apify cloud version](https://apify.com/tidybytetools/json-repair?ref=readme) |
|---|---|---|
| Repair broken or incomplete JSON | yes, on your computer | yes, in the cloud |
| JSON Lines | yes | yes |
| Fetch file links | no | yes |
| Many documents in one run | yes, from one file or stdin | yes, including file links |
| MCP server for local AI apps | yes | use Apify MCP for the cloud tool |
| Price | free | $0.001 per document, including JSON that was already valid. Empty input is free |

## Use it from Claude Desktop or Cursor (MCP)

There is a small free MCP server. It gives your AI app two tools. Both only read. They never write or change files, and they never use the internet. It needs [uv](https://docs.astral.sh/uv/) and the `mcp` extra. If you start it without the extra, it tells you what to install and stops.

Run it by hand to check it starts (it waits quietly for an app to talk to it):

```
uvx --from "json-repair-lite[mcp]" json-repair-lite-mcp
```

Claude Desktop (`claude_desktop_config.json`) or Cursor (`~/.cursor/mcp.json`):

```json
{
  "mcpServers": {
    "json-repair-lite": {
      "command": "uvx",
      "args": ["--from", "json-repair-lite[mcp]", "json-repair-lite-mcp"]
    }
  }
}
```

`uvx --from "json-repair-lite[mcp]" json-repair-lite mcp` starts the same server.

Tools:

- `repair_json_text(text, json_lines=false)`: for JSON in the chat.
- `repair_json_file(path, json_lines=false)`: for a local `.json` or `.jsonl` file, up to 5 MB.

For one document, both return `{"wasValid", "repaired", "value", "text", "truncated"}`. For several documents, they return `{"count", "failed", "format", "warnings", "documents": [...]}`.

## For AI agents

- **Use when:** you have JSON that may be missing quotes, have trailing commas, or be cut off, including output from a language model.
- **Don't use when:** you need to fetch a file from a URL, or the file is bigger than 5 MB in MCP. Use the Apify version for those jobs. Do not use it to invent missing data.
- **Input:** text on stdin or a file path. Optional `--json-lines`.
- **MCP:** `uvx --from "json-repair-lite[mcp]" json-repair-lite-mcp` gives two read-only tools, `repair_json_text` and `repair_json_file`.
- **Output:** with `--json`, one object: `{"ok": true, "count": 1, "failed": 0, "format": "json", "warnings": [], "documents": [...]}`. Several JSON values in the input give several documents, never just one. On error `ok` is false. Exit code 0 ok, 1 error.
- Hint lines go to stderr only, and only in a terminal, so stdout is always clean JSON. See also [`llms.txt`](https://github.com/tidybytetools/json-repair-lite/blob/main/llms.txt).

## Tests

```
pip install -e ".[mcp]"
python3 -m unittest discover tests
```

The MCP tests are skipped if `mcp` is not installed.

## FAQ

**What input does it take?**
One JSON value, or several JSON values (JSON Lines). Text on stdin, or a local file.

**Do my files leave my computer?**
No. The tool runs on your computer and never uses the internet.

**Do you call an AI model?**
No. The repair runs offline.

**How is this different from the Apify version?**
The Apify version runs in the cloud, can fetch file links, and is built for many documents in one run. This lite tool is free and local.

**Does it work with AI apps?**
Yes. It includes a free MCP server. No API key.

## License

MIT. See `LICENSE`.
