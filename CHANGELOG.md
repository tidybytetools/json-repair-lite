# Changelog

What changed in json-repair-lite, newest first.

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
