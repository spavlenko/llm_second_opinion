"""Scrape recent AtCoder ABC problems (English statement, samples, limits) into task dirs.

Data goes to runs/tasks/atcoder-pilot/ (gitignored): AtCoder owns the statements.
Base image: docker build -t llm-second-opinion/atcoder:1 -f Dockerfile.base .
"""

import html
import pathlib
import re
import subprocess
import sys
import time

import os

# gitignored; ATCODER_ROOT=runs/tasks/atcoder-v3 for Study 3
ROOT = pathlib.Path(__file__).resolve().parents[2] / os.environ.get(
    "ATCODER_ROOT", "runs/tasks/atcoder-pilot"
)
CONTESTS = (
    sys.argv[1].split(",")
    if len(sys.argv) > 1
    else ["abc474", "abc475", "abc476", "abc477", "abc478"]
)
LETTERS = sys.argv[2] if len(sys.argv) > 2 else "defg"


def fetch(url):
    return subprocess.run(
        ["curl", "-sf", url], capture_output=True, text=True, check=True
    ).stdout


def to_text(h):
    h = re.sub(r"<var>(.*?)</var>", r"$\1$", h, flags=re.DOTALL)
    h = re.sub(r"<h3>(.*?)</h3>", r"\n## \1\n", h, flags=re.DOTALL)
    h = re.sub(r"<li>", "\n- ", h)
    h = re.sub(
        r"<pre>(.*?)</pre>",
        lambda m: "\n```\n" + m.group(1).strip("\n") + "\n```\n",
        h,
        flags=re.DOTALL,
    )
    h = re.sub(r"</p>", "\n", h)
    h = re.sub(r"<[^>]+>", "", h)
    h = html.unescape(h)
    return re.sub(r"\n{3,}", "\n\n", h).strip() + "\n"


for c in CONTESTS:
    for L in LETTERS:
        tid = f"{c}_{L}"
        d = ROOT / tid
        if (d / "PROBLEM.md").exists():
            continue
        page = fetch(f"https://atcoder.jp/contests/{c}/tasks/{tid}?lang=en")
        time.sleep(3)
        tl, ml = re.search(
            r"Time Limit: ([\d.]+) sec / Memory Limit: (\d+) MiB", page
        ).groups()
        en = page[page.index('<span class="lang-en">') :]
        samples = re.findall(
            r"<h3>Sample (Input|Output) (\d+)</h3><pre>(.*?)</pre>", en, flags=re.DOTALL
        )
        if "<h3>Sample Input 1</h3>" not in en:
            print(tid, "skipped: no Sample Input 1 (interactive?)")
            continue
        # The statement body ends at the first sample section.
        body = en[: en.index("<h3>Sample Input 1</h3>")]
        (d / "samples").mkdir(parents=True, exist_ok=True)
        for kind, n, txt in samples:
            ext = "in" if kind == "Input" else "out"
            (d / "samples" / f"{n}.{ext}").write_text(
                html.unescape(txt).strip("\n") + "\n"
            )
        text = to_text(body)
        stmt = f"# {tid}\n\nTime limit: {tl} s. Memory limit: {ml} MiB.\n\n{text}"
        (d / "PROBLEM.md").write_text(stmt)
        (d / "limits").write_text(f"{tl} {ml}\n")
        print(tid, tl, ml, len(samples) // 2, "samples", len(stmt), "chars")
