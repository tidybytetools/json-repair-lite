"""Tests for 1.1.0: JSON Lines are never dropped, truncation after a key, one repair pass, mcp is optional."""
import io, json, os, subprocess, sys, unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest import mock

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, ROOT)
import json_repair_lite as jr


def values(bundle):
    return [d.get("value") for d in bundle["documents"]]


class JsonLines(unittest.TestCase):
    def test_three_lines_come_back_as_three_records(self):
        b = jr.repair_text('{"a": 1}\n{"a": 2}\n{"a": 3}\n')
        self.assertEqual(b["count"], 3)
        self.assertEqual(values(b), [{"a": 1}, {"a": 2}, {"a": 3}])
        self.assertEqual(b["failed"], 0)

    def test_broken_lines_are_each_repaired(self):
        b = jr.repair_text("{\"a\": 1}\n{\"a\": 2,}\n{'a': 3}\n")
        self.assertEqual(values(b), [{"a": 1}, {"a": 2}, {"a": 3}])

    def test_last_line_cut_off(self):
        b = jr.repair_text('{"a": 1}\n{"a": 2}\n{"a": [3, 4')
        self.assertEqual(values(b), [{"a": 1}, {"a": 2}, {"a": [3, 4]}])
        self.assertTrue(b["documents"][2]["truncated"])
        self.assertFalse(b["documents"][0]["truncated"])

    def test_values_stuck_together(self):
        self.assertEqual(values(jr.repair_text('{"a": 1}{"b": 2}')), [{"a": 1}, {"b": 2}])
        self.assertEqual(values(jr.repair_text("[1, 2][3]")), [[1, 2], [3]])

    def test_windows_line_endings_and_blank_lines(self):
        b = jr.repair_text('{"a": 1}\r\n\r\n{"a": 2}\r\n')
        self.assertEqual(values(b), [{"a": 1}, {"a": 2}])

    def test_braces_inside_strings_do_not_split(self):
        b = jr.repair_text('{"t": "}\n{", "n": 1,}')
        self.assertEqual(b["count"], 1)
        self.assertEqual(values(b), [{"t": "}\n{", "n": 1}])

    def test_one_pretty_broken_object_stays_one(self):
        b = jr.repair_text('{\n  "a": 1,\n  "b": {\n    "c": [1, 2,],\n  },\n}')
        self.assertEqual(b["count"], 1)
        self.assertEqual(values(b), [{"a": 1, "b": {"c": [1, 2]}}])

    def test_cut_off_array_of_objects_stays_one(self):
        b = jr.repair_text('[\n{"a": 1},\n{"a": 2},\n{"a": 3')
        self.assertEqual(b["count"], 1)
        self.assertEqual(values(b), [[{"a": 1}, {"a": 2}, {"a": 3}]])

    def test_chatter_around_one_value_stays_one(self):
        b = jr.repair_text('Sure! Here is the JSON:\n\n{"ok": true, "items": ["a", "b"]}\n\nLet me know if you need more.')
        self.assertEqual(b["count"], 1)
        self.assertEqual(values(b), [{"ok": True, "items": ["a", "b"]}])

    def test_fenced_blocks_back_to_back(self):
        b = jr.repair_text('```json\n{"a": 1}\n```\n```json\n{"a": 2}\n```')
        self.assertEqual(values(b), [{"a": 1}, {"a": 2}])

    def test_prose_between_values_warns_instead_of_dropping_silently(self):
        b = jr.repair_text('First: {"a": 1}\nand second: {"b": 2}')
        self.assertTrue(b["warnings"], "must warn when more than one value was found")
        self.assertIn("2", b["warnings"][0])

    def test_repair_one_refuses_many_values(self):
        with self.assertRaises(ValueError) as ctx:
            jr.repair_one('{"a": 1}\n{"a": 2}')
        self.assertIn("repair_text", str(ctx.exception))

    def test_explicit_json_lines_still_works(self):
        b = jr.repair_text('{"a": 1}\n{b: 2,}', json_lines=True)
        self.assertEqual(values(b), [{"a": 1}, {"b": 2}])

    def test_cli_prints_every_record(self):
        out, err = io.StringIO(), io.StringIO()
        old = sys.stdin
        sys.stdin = io.StringIO('{"a": 1}\n{"a": 2}\n{"a": 3}\n')
        try:
            with redirect_stdout(out), redirect_stderr(err):
                code = jr.main([])
        finally:
            sys.stdin = old
        self.assertEqual(code, 0)
        self.assertEqual([json.loads(x) for x in out.getvalue().splitlines()], [{"a": 1}, {"a": 2}, {"a": 3}])

    def test_valid_jsonl_does_not_need_the_repair_library(self):
        text = "\n".join(json.dumps({"i": i}) for i in range(200))
        with mock.patch.object(jr, "repair_json", side_effect=AssertionError("should not be called")):
            b = jr.repair_text(text)
        self.assertEqual(b["count"], 200)
        self.assertTrue(all(d["wasValid"] for d in b["documents"]))


class TruncatedAfterKey(unittest.TestCase):
    def one(self, text):
        b = jr.repair_text(text)
        self.assertEqual(b["count"], 1, b)
        return b["documents"][0]

    def test_after_colon(self):
        d = self.one('{"a": 1, "b":')
        self.assertEqual(d["value"], {"a": 1, "b": None})
        self.assertTrue(d["truncated"])

    def test_right_after_key(self):
        d = self.one('{"a": 1, "b"')
        self.assertEqual(d["value"], {"a": 1, "b": None})
        self.assertTrue(d["truncated"])

    def test_inside_a_key(self):
        d = self.one('{"a": 1, "b')
        self.assertEqual(d["value"], {"a": 1})
        self.assertTrue(d["truncated"])

    def test_first_key(self):
        self.assertEqual(self.one('{"a"')["value"], {"a": None})

    def test_nested(self):
        self.assertEqual(self.one('{"a": {"b":')["value"], {"a": {"b": None}})

    def test_key_inside_array_of_objects(self):
        self.assertEqual(self.one('[1, 2, {"k"')["value"], [1, 2, {"k": None}])

    def test_array_of_strings_is_not_a_key(self):
        self.assertEqual(self.one('{"a": ["x", "y"')["value"], {"a": ["x", "y"]})

    def test_single_quotes(self):
        self.assertEqual(self.one("{'a': 1, 'b':")["value"], {"a": 1, "b": None})

    def test_truncated_flag_is_false_for_complete_input(self):
        self.assertFalse(self.one('{"a": 1,}')["truncated"])
        self.assertFalse(self.one('{"a": 1}')["truncated"])

    def test_truncated_flag_for_cut_array(self):
        self.assertTrue(self.one('{"ids": [1, 2, 3')["truncated"])


class OnePass(unittest.TestCase):
    def test_broken_text_is_repaired_once(self):
        with mock.patch.object(jr, "repair_json", wraps=jr.repair_json) as m:
            b = jr.repair_text("{name: 'Ada', ok: true}")
        self.assertEqual(values(b), [{"name": "Ada", "ok": True}])
        self.assertEqual(m.call_count, 1)

    def test_trailing_commas_use_the_fast_path(self):
        text = '{"a": [1, 2, 3,], "b": {"c": "x,]",},}'
        with mock.patch.object(jr, "repair_json", side_effect=AssertionError("should not be called")):
            d = jr.repair_one(text)
        self.assertEqual(d["value"], {"a": [1, 2, 3], "b": {"c": "x,]"}})
        self.assertTrue(d["repaired"])
        self.assertFalse(d["wasValid"])

    def test_fast_path_leaves_strings_alone(self):
        d = jr.repair_one('{"s": "keep ,} and ,] here", "n": 1,}')
        self.assertEqual(d["value"], {"s": "keep ,} and ,] here", "n": 1})

    def test_big_file_is_fast(self):
        import time
        rows = ",".join('{"id": %d, "name": "user %d", "tags": ["a", "b"], "score": %d.5}' % (i, i, i) for i in range(30000))
        text = "[" + rows + ",]"
        t = time.perf_counter()
        d = jr.repair_one(text)
        took = time.perf_counter() - t
        self.assertEqual(len(d["value"]), 30000)
        self.assertLess(took, 1.0, "2 MB of trailing-comma JSON should take well under a second")


def read_pyproject():
    with open(os.path.join(ROOT, "pyproject.toml"), encoding="utf-8") as f:
        return f.read()


class McpIsOptional(unittest.TestCase):
    def run_py(self, code):
        env = dict(os.environ, PYTHONPATH=ROOT)
        return subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, env=env, timeout=60)

    def test_core_import_does_not_load_mcp(self):
        p = self.run_py("import sys; sys.modules['mcp'] = None; import json_repair_lite as j; print(j.repair_text('{a: 1}')['count'])")
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(p.stdout.strip(), "1")

    def test_server_command_without_the_extra_is_friendly(self):
        p = self.run_py("import sys; sys.modules['mcp'] = None; import json_repair_lite as j; sys.exit(j.mcp_main())")
        self.assertEqual(p.returncode, 1)
        self.assertIn("json-repair-lite[mcp]", p.stderr)
        self.assertNotIn("Traceback", p.stderr)

    def test_cli_mcp_subcommand_without_the_extra_is_friendly(self):
        p = self.run_py("import sys; sys.modules['mcp'] = None; import json_repair_lite as j; sys.exit(j.main(['mcp']))")
        self.assertEqual(p.returncode, 1)
        self.assertIn("json-repair-lite[mcp]", p.stderr)
        self.assertNotIn("Traceback", p.stderr)

    def test_pyproject_has_mcp_only_as_an_extra(self):
        text = read_pyproject()
        deps = text.split("dependencies = [", 1)[1].split("]", 1)[0]
        self.assertNotIn("mcp", deps)
        self.assertIn("[project.optional-dependencies]", text)
        extra = text.split("[project.optional-dependencies]", 1)[1].split("\n[", 1)[0]
        self.assertIn("mcp>=1.10", extra)

    def test_console_script_goes_through_the_friendly_entry_point(self):
        text = read_pyproject()
        self.assertIn('json-repair-lite-mcp = "json_repair_lite:mcp_main"', text)


if __name__ == "__main__":
    unittest.main()
