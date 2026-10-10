from llm_second_opinion.exposure import audit, corpus_lines, sections, source_outputs

BRIEF = """Issue:
json::at throws on missing keys.

Their report:
The key lookup in `basic_json::at(const typename object_t::key_type& key)` throws.
It calls `grep -rn "at(" include | head` to find it.
if (it == m_value.object->end()) { JSON_THROW(out_of_range::create(403, key)); }
Small example: `json j; j.at("x");`

Latest build or test output:
repro.cpp:3:5: error: no member named 'at_or'
"""

SOURCE = """    const_reference at(const typename object_t::key_type& key) const
    {
        if (it == m_value.object->end()) { JSON_THROW(out_of_range::create(403, key)); }
"""


def test_sections_split_a_brief_by_its_headers():
    got = sections(BRIEF)
    assert ("issue", "json::at throws on missing keys.") in got
    assert ("output", "repro.cpp:3:5: error: no member named 'at_or'") in got
    assert sum(c == "prose" for c, line in got if line) == 4
    assert sections("a clarify follow-up")[0] == ("prose", "a clarify follow-up")


def test_audit_counts_verbatim_lines_and_spans_in_prose():
    exp = audit([BRIEF], "json::at throws on missing keys.", corpus_lines([SOURCE]))
    assert exp.sent == 1
    assert exp.code_lines["prose"] == 1  # the pasted `if` line
    assert exp.spans == 2  # the shell command is not code
    assert exp.spans_verbatim == 0  # a restated signature and a made-up example
    assert exp.texts_with_code == 1
    assert exp.code_lines["output"] == 0


def test_audit_counts_fenced_blocks_once():
    text = "Their report:\n```\nint x = 1;\n```\nmore\n```cpp\ny();\n```\n"
    assert audit([text], "", set()).fenced == 2


def test_source_outputs_skip_logs_and_piped_output():
    def call(i, command, text):
        return [
            {"type": "tool_execution_start", "toolCallId": i, "args": {"command": command}},
            {"type": "message_end", "message": {"role": "toolResult", "toolName": "bash",
                                                "toolCallId": i, "content": text}},
        ]  # fmt: skip

    events = (
        call("1", "sed -n 1,40p include/a.hpp", "file")
        + call("2", "/opt/lso/run-tests 2>&1 | tail -30", "log")
        + call("3", "cat build/test.log", "log")
        + call("4", "cd /testbed && cat src/b.cpp", "file")
        + [{"type": "message_end", "message": {"role": "toolResult", "toolName": "read",
                                               "content": [{"type": "text", "text": "file"}]}}]
    )  # fmt: skip
    assert source_outputs(events) == ["file", "file", "file"]
