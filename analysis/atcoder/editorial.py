"""Fetch the official editorial's reference implementation for each scraped task.

For every task dir under ATCODER_ROOT with a PROBLEM.md and no ref.*, read the task's editorial
list (Japanese page, where official editorials carry the 公式 label), take the first editorial
with a C++ or Python code block, official ones first, then community ones, and save the code as
ref.cpp or ref.py, with the kind and URL in ref.source. Tasks with none get ref.missing. AtCoder owns this code: it stays in
the gitignored task dir.
"""

import html
import os
import pathlib
import re
import subprocess
import time

ROOT = pathlib.Path(__file__).resolve().parents[2] / os.environ.get(
    "ATCODER_ROOT", "runs/tasks/atcoder-v3"
)


def lang_ext(lang: str) -> str | None:
    """cpp, c++, cpp17, C++20 -> cpp; py, python, Python3, pypy3 -> py."""
    lang = lang.lower()
    if lang.startswith(("cpp", "c++")):
        return "cpp"
    if lang.startswith(("py", "python")):
        return "py"
    return None


def fetch(url: str) -> str:
    out = subprocess.run(["curl", "-sf", url], capture_output=True, text=True, check=True).stdout
    time.sleep(3)
    return out


def editorial_ids(contest: str, tid: str) -> list[tuple[str, str]]:
    """(kind, id) for the task's editorials, official ones first, then community ones."""
    page = fetch(f"https://atcoder.jp/contests/{contest}/tasks/{tid}/editorial?lang=ja")
    official = re.findall(
        r'公式</span>\s*<a href="/contests/[^/]+/editorial/(\d+)"', page, flags=re.DOTALL
    )
    every = re.findall(r'<a href="/contests/[^/]+/editorial/(\d+)" target', page)
    return [("official", i) for i in official] + [
        ("community", i) for i in every if i not in official
    ]


def code_blocks(page: str) -> list[tuple[str, str]]:
    out = []
    for lang, body in re.findall(
        r'<code class="language-([\w+]+)"[^>]*>(.*?)</code>', page, flags=re.DOTALL
    ):
        ext = lang_ext(lang)
        if ext:
            out.append((ext, html.unescape(body)))
    return out


for d in sorted(p for p in ROOT.iterdir() if (p / "PROBLEM.md").exists()):
    if any((d / f"ref.{e}").exists() for e in ("cpp", "py", "missing")):
        continue
    tid = d.name
    contest = tid.rsplit("_", 1)[0]
    found = None
    for kind, eid in editorial_ids(contest, tid):
        url = f"https://atcoder.jp/contests/{contest}/editorial/{eid}?lang=ja"
        blocks = code_blocks(fetch(url))
        # Prefer C++ (closer to the executor's language and fast enough for max tests).
        blocks.sort(key=lambda b: b[0] != "cpp")
        if blocks:
            found = (blocks[0][0], blocks[0][1], f"{kind} {url}")
            break
    if found:
        ext, code, url = found
        (d / f"ref.{ext}").write_text(code)
        (d / "ref.source").write_text(url + "\n")
        print(tid, "ref." + ext, len(code.splitlines()), "lines")
    else:
        (d / "ref.missing").write_text("no official editorial with C++ or Python code\n")
        print(tid, "no reference")
