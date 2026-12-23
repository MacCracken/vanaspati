#!/usr/bin/env python3
"""Checks the documents: every link to a file or a heading in the repository leads somewhere, and writes each whole
Cyrius program in them to a folder, for scripts/gates.sh to build and run.

    python3 scripts/docs.py <folder>
"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def documents():
    for name in sorted(os.listdir(ROOT)):
        if name.endswith(".md"):
            yield name
    for folder, _, names in sorted(os.walk(os.path.join(ROOT, "docs"))):
        for name in sorted(names):
            if name.endswith(".md"):
                yield os.path.relpath(os.path.join(folder, name), ROOT)


def headings(path):
    text = re.sub(r"^```.*?^```", "", open(path).read(), flags=re.S | re.M)
    for line in re.findall(r"^#+ (.*)$", text, re.M):
        yield re.sub(r"[^\w\- ]", "", line.lower()).strip().replace(" ", "-")


def main():
    out, links, programs, wrong = sys.argv[1], 0, 0, []
    for name in documents():
        text = open(os.path.join(ROOT, name)).read()
        for block in re.findall(r"^```cyrius\n(.*?)^```", text, re.S | re.M):
            if "fn main()" in block:
                programs += 1
                open(os.path.join(out, "doc-%d.cyr" % programs), "w").write(block)
        for target in re.findall(r"\]\(([^)\s]+)\)", re.sub(r"^```.*?^```", "", text, flags=re.S | re.M)):
            if re.match(r"[a-z]+:", target):
                continue
            links += 1
            path, _, heading = target.partition("#")
            full = os.path.normpath(os.path.join(ROOT, os.path.dirname(name), path)) if path else os.path.join(ROOT, name)
            if not os.path.exists(full) or heading and heading not in headings(full):
                wrong.append("%s: %s" % (name, target))
    print("\n".join(wrong))
    print("documents: %d links, %d lead nowhere, %d programs" % (links, len(wrong), programs))
    return bool(wrong)


if __name__ == "__main__":
    sys.exit(main())
