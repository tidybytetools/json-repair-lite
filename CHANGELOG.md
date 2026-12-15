# Changelog

What changed in json-repair-lite, newest first.

## 1.1.0 - 2026-12-15

- **No more lost records.** Text with several JSON values (JSON Lines, one per line, or values stuck together) used to come back as only the last one. Now every value is found and repaired on its own. If values have other text between them, you get one value plus a clear `warning`. `repair_one` raises an error instead of quietly dropping values. `--json-lines` still works.
- **Cut-off JSON is handled cleanly.** `{"a": 1, "b":` and `{"a": 1, "b"` now give `{"a": 1, "b": null}`. A key cut off in the middle of its name is left out. Results have a new `truncated` flag.
- **Faster.** The text is repaired once instead of twice, and the usual "extra comma before a closing bracket" is fixed in one quick pass. A 2 MB file takes about 0.25 seconds instead of 1.8 (about 3 times the speed of the json-repair library alone).
- **Much smaller install.** The `mcp` package is now an extra: `pip install "json-repair-lite[mcp]"`. The basic install is about 1 MB instead of about 30 MB. The MCP server works the same when the extra is installed. Without it, `json-repair-lite-mcp` prints what to install and stops.
- New fields on results: `truncated` on every document, and `format` and `warnings` on the several-document result. Nothing was removed.

## 1.0.3 - 2026-12-02

- Links now point to tidybytetools.com. The package is also listed in the MCP Registry as `com.tidybytetools/json-repair-lite`, under our own domain. No code changes.

## 1.0.2 - 2026-12-02

- MCP Registry listing: plainer description, an icon, and links to the hosted paid version ([Apify](https://apify.com/tidybytetools/json-repair?ref=mcp-registry), [API.market](https://api.market/store/tidy-byte-tools/tidy-byte-tools-api)). No code changes.

## 1.0.0 - 2026-11-10

- First release.
- Repairs broken or incomplete JSON, including output from language models. Already-valid JSON is reported honestly.
- Optional `--json-lines` treats each non-empty line as its own document.
- `--json` gives one clean object for scripts and AI agents. `--quiet` hides the tip line.
- A free MCP server with two read-only tools: `repair_json_text` and `repair_json_file`.
- Needs Python 3.10 or newer, plus the json-repair library.
