#!/usr/bin/env python3
"""Checks what people read, and makes the projects in which scripts/gates.sh builds the documents' programs.

    python3 scripts/docs.py <folder>

- Every link to a file or a heading in the repository leads somewhere.
- cyrius.cyml, CLAUDE.md, docs/development/state.md, each `tag` in the documents and the newest numbered section of
  CHANGELOG.md give the version that VERSION holds, and that section says something.
- A document that names a version of Cyrius names the one that cyrius.cyml pins, and docs/development/state.md has the
  numbers of modules and of public functions that src/ has.
- Every function in src/, private ones too, has a comment above it, and every public one is #must_use but those that
  only begin or end a record.
- <folder>/consumer, which must not exist yet, becomes a project as a reader of the README makes it. Its cyrius.cyml is
  the README's, with a path to this tree in place of git and tag, and with this tree's toolchain. Its src/ holds each
  whole Cyrius program in the documents. <folder>/consumer-logging is the same with sakshi in the manifest.
"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NUMBER = r"(\d+\.\d+\.\d+(?:-[0-9A-Za-z]+(?:\.[0-9A-Za-z]+)*)?)"


def read(name):
    with open(os.path.join(ROOT, name)) as file:
        return file.read()


def documents():
    for name in sorted(os.listdir(ROOT)):
        if name.endswith(".md"):
            yield name
    for folder, _, names in sorted(os.walk(os.path.join(ROOT, "docs"))):
        for name in sorted(names):
            if name.endswith(".md"):
                yield os.path.relpath(os.path.join(folder, name), ROOT)


def blocks(text, language):
    return re.findall(r"^```%s\n(.*?)^```" % language, text, re.S | re.M)


def prose(text):
    return re.sub(r"^```.*?^```", "", text, flags=re.S | re.M)


def headings(name):
    for line in re.findall(r"^#+ (.*)$", prose(read(name)), re.M):
        yield re.sub(r"[^\w\- ]", "", line.lower()).strip().replace(" ", "-")


def links(wrong):
    """How many links into the repository the documents have."""
    count = 0
    for name in documents():
        for target in re.findall(r"\]\(([^)\s]+)\)", prose(read(name))):
            if re.match(r"[a-z]+:", target):
                continue
            count += 1
            path, _, heading = target.partition("#")
            path = os.path.normpath(os.path.join(os.path.dirname(name), path)) if path else name
            if not os.path.exists(os.path.join(ROOT, path)) or heading and heading not in headings(path):
                wrong.append("%s: %s leads nowhere" % (name, target))
    return count


def versions(wrong, manifests):
    """Holds every place that names the version to VERSION."""
    version = read("VERSION").strip()
    changes = re.split(r"^## \[(.*?)\].*$", read("CHANGELOG.md"), flags=re.M)[1:]  # a heading, its section, the next
    numbered = [(name, text) for name, text in zip(changes[::2], changes[1::2]) if name != "Unreleased"]
    places = [(name, re.findall(r"^- \*\*Version\*\*: " + NUMBER, read(name), re.M))
              for name in ("CLAUDE.md", "docs/development/state.md")]
    places.append(("cyrius.cyml", [found.replace("${file:VERSION}", version)
                                   for found in re.findall(r'^version = "(.*)"$', read("cyrius.cyml"), re.M)]))
    places.append(("CHANGELOG.md", [name for name, _ in numbered[:1]]))
    places += [(name, re.findall(r'^tag = "(.*)"$', block, re.M)) for name, block in manifests]
    for name, found in places:
        if found != [version]:
            wrong.append("%s: the version is %s, and VERSION says %s" % (name, ", ".join(found) or "missing", version))
    if numbered and not re.search(r"^[^#\s]", numbered[0][1], re.M):
        wrong.append("CHANGELOG.md: the section [%s] says nothing" % numbered[0][0])


def pins(wrong):
    """Holds the documents to the toolchain that is pinned. The changelog and the audits tell of others."""
    pin = re.search(r'^cyrius = "(.*)"$', read("cyrius.cyml"), re.M).group(1)
    for name in documents():
        for found in re.findall(r"Cyrius(?:\s+is)?\s+v?" + NUMBER, read(name)):
            if found != pin and name != "CHANGELOG.md" and not name.startswith("docs/audit/"):
                wrong.append("%s: Cyrius is %s, and cyrius.cyml pins %s" % (name, found, pin))


def comments(wrong):
    """How many functions src/ has. Attributes such as #must_use may stand between a function and its comment."""
    count, public = 0, 0
    for name in sorted(os.listdir(os.path.join(ROOT, "src"))):
        lines = read(os.path.join("src", name)).split("\n")
        for i, line in enumerate(lines):
            function = re.match(r"\s*(?:pub\s+)?fn\s+(\w+)", line)
            if not function:
                continue
            count += 1
            above, kept = i - 1, False
            while above >= 0 and re.match(r"\s*#(?!if|el|end|def)[a-z]", lines[above]):
                kept = kept or lines[above].strip() == "#must_use"
                above -= 1
            if function.group(1).startswith("vanaspati_") and name != "main.cyr":
                public += 1
                if not kept and not re.search(r"_(init|drop|error_set)$", function.group(1)):
                    wrong.append("src/%s:%d: %s is not #must_use" % (name, i + 1, function.group(1)))
            if above < 0 or not re.match(r"\s*# (?!──)\S", lines[above]):
                wrong.append("src/%s:%d: %s has no comment" % (name, i + 1, function.group(1)))
    modules = len(re.findall(r'^    "src/', read("cyrius.cyml"), re.M))
    state = read("docs/development/state.md").replace("\n  ", " ")
    for words in ("%d modules in `src/`" % modules, "All %d public functions" % public):
        if words not in state:
            wrong.append("docs/development/state.md: it does not say: " + words)
    return count


def projects(wrong, folder, manifests):
    """Makes the consumer's projects. How many programs they have."""
    programs = {}
    for name in documents():
        whole = [block for block in blocks(read(name), "cyrius") if "fn main()" in block]
        for k, block in enumerate(whole, 1):
            programs["%s-%d.cyr" % (os.path.splitext(name)[0].replace(os.sep, "-"), k)] = block
    manifest = dict(manifests).get("README.md", "")
    for name, block in manifests:
        if block != manifest:
            wrong.append("%s: its cyrius.cyml is not the README's" % name)
    manifest, places = re.subn(r"^git = .*\ntag = .*$", lambda _: 'path = "%s"' % ROOT, manifest, flags=re.M)
    if places != 1:
        wrong.append("README.md: no cyrius.cyml with the lines git and tag")
    if not programs:
        wrong.append("the documents: no whole program")
    pin = re.search(r'^cyrius = ".*"$', read("cyrius.cyml"), re.M).group(0)
    manifest += '\n[package]\nname = "consumer"\n%s\n' % pin
    for project, text in (("consumer", manifest), ("consumer-logging", manifest + '\n[deps]\nstdlib = ["sakshi"]\n')):
        os.makedirs(os.path.join(folder, project, "src"))
        for name, content in [("cyrius.cyml", text)] + [("src/" + name, block) for name, block in programs.items()]:
            with open(os.path.join(folder, project, name), "w") as file:
                file.write(content)
    return len(programs)


def main():
    wrong = []
    manifests = [(name, block) for name in documents() for block in blocks(read(name), "toml")
                 if "[deps.vanaspati]" in block]
    versions(wrong, manifests)
    pins(wrong)
    counts = links(wrong), projects(wrong, sys.argv[1], manifests), comments(wrong)
    print("".join(line + "\n" for line in wrong), end="")
    print("documents: %d links, %d programs, %d functions in src/, %d wrong" % (*counts, len(wrong)))
    return bool(wrong)


if __name__ == "__main__":
    sys.exit(main())
