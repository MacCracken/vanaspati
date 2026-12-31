#!/usr/bin/env python3
"""The truth rows: exact answers for every function of vanaspati, and the code that puts the questions to it.

    python3 scripts/truth/gen.py                  write tests/golden/rows.bin and tests/golden_calls.cyr
    python3 scripts/truth/gen.py --check          write the rows, and fail unless the calls and the rows' digest are current
    python3 scripts/truth/gen.py --rows 4000 --seed 7 --out build/sweep.bin        a longer run, for once
    python3 scripts/truth/gen.py --set weather    one set alone

A set is the core, whose files are those above, or a bridge, [lib.<x>] in cyrius.cyml: tests/golden/<x>.bin,
tests/golden_<x>_calls.cyr and <x>_digest.txt here, from the definitions in <x>.py. So the core's suite needs no partner.

A row is i64 words: the function, how many words of arguments and of answers, the arguments (an f64 as its bits; an
array as its length and its elements), and for each answer the f64s next below and above the exact value and the nearest,
or an integer three times. Each answer is worked at two precisions, which must agree.
"""
import argparse
import hashlib
import importlib
import multiprocessing
import os
import re
import struct
import sys
import tomllib

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)

import model  # noqa: E402
import mp  # noqa: E402

ROWS = 240
with open(os.path.join(ROOT, "cyrius.cyml"), "rb") as file:
    MANIFEST = tomllib.load(file)
BRIDGES = [x for x, table in MANIFEST["lib"].items() if isinstance(table, dict)]
for bridge in BRIDGES:
    importlib.import_module(bridge)                                  # its definitions join model.FNS
# The public functions that have no truth rows, by name: a new function is either defined in model.py or put here. They
# are the enums' names, the JSON of enums and records, and what the last list holds: buffers and errors, presets, the
# drawing records, and what only puts another function's numbers in a grid. tests/*.tcyr cover them.
ENUMS = """
growth_stage photosynthesis_pathway season soil_type root_type pollination_method dispersal_method allocation_strategy
mortality_cause litter_type som_pool respiration_component leaf_habit successional_stage pft_type stomatal_behavior
phenological_event herbivory_type fire_strategy mycorrhizal_type allelopathic_potency vegetative_method
""".split()
RECORDS = """
growth_model height_curve soil_water water_fluxes root_system seed_profile biomass_pool soil_carbon som_fluxes som_budget
pft_params soil_nitrogen nitrogen_fluxes growth_visualization root_visualization ecosystem_map seasonal_color
""".split()
OTHER = [e + end for e in ENUMS for end in ("_name", "_to_json", "_from_json")]
OTHER += [r + end for r in RECORDS for end in ("_to_json", "_from_json")]
OTHER += """
buf_init buf_drop log_init error_init error_drop error_set error_name error_display
growth_model_oak growth_model_bamboo growth_model_grass height_curve_oak height_curve_bamboo
root_system_oak root_system_grass root_system_mangrove
seed_profile_dandelion seed_profile_maple seed_profile_acorn seed_profile_coconut
biomass_pool_oak biomass_pool_bamboo biomass_pool_grass pft_params_from_type
growth_visualization_init growth_visualization_drop growth_visualization_clone growth_visualization_eq
growth_visualization_from_model
root_visualization_init root_visualization_drop root_visualization_clone root_visualization_eq
root_visualization_from_root_system
ecosystem_map_init ecosystem_map_drop ecosystem_map_clone ecosystem_map_eq ecosystem_map_uniform
seasonal_color_at_day seasonal_color_eq
soil_grid_update
""".split()


def read(*path):
    with open(os.path.join(ROOT, *path)) as file:
        return file.read()


def files(which):
    """A set's calls, rows and digest."""
    if not which:
        return "tests/golden_calls.cyr", "tests/golden/rows.bin", "scripts/truth/digest.txt"
    return "tests/golden_%s_calls.cyr" % which, "tests/golden/%s.bin" % which, "scripts/truth/%s_digest.txt" % which


def records(text, prefix=""):
    """struct: how many words, for each whose fields are a word each."""
    found = {}
    for name, body in re.findall(r"^struct (%s\w+) \{(.*?)\}" % prefix, text, re.M | re.S):
        fields = [f.partition(":")[2].strip() for f in re.sub(r"#.*", "", body).split(";") if f.strip()]
        if prefix or all(f in ("f64", "i64", "") for f in fields):
            found[name] = len(fields)
    return found


def signatures(which=""):
    """name: (parameters, what it returns, whether it writes to a struct it is given), and struct: how many words."""
    fns, structs, named = {}, {}, []
    core = [read(m) for m in MANIFEST["lib"]["modules"]]
    for text in core:
        structs.update(records(text, "Vanaspati"))
    if which:
        for partner in MANIFEST["features"][which]:
            structs.update(records(read("lib", partner + ".cyr")))
    for text in [read(m) for m in MANIFEST["lib"][which]["modules"]] if which else core:
        structs.update(records(text, "Vanaspati"))
        # The private functions that write to the struct they are given first: who hands one on to them writes to it too.
        helpers = [f for f, p, body in re.findall(r"^fn (_vanaspati_\w+)\((\w+): \*Vanaspati\w+(?:,[^)]*)?\)[^{]*\{(.*?)^\}",
                                                  text, re.M | re.S) if re.search(r"\b%s\.\w+ = " % p, body)]
        for m in re.finditer(r"^fn vanaspati_(\w+)\(([^)]*)\)(?:: ([^{]+))? \{(.*?)^\}", text, re.M | re.S):
            params = [tuple((p.strip() + ":").split(":")[:2]) for p in m[2].replace("\n", " ").split(",") if p.strip()]
            params = [(n.strip(), t.strip()) for n, t in params]
            writes = any(t.startswith("*") and (re.search(r"\b%s\.\w+ = " % n, m[4])
                                                or any("%s(%s," % (f, n) in m[4] for f in helpers)) for n, t in params)
            fns[m[1]] = (params, (m[3] or "i64").strip(), writes)
        code = re.sub(r'"(?:\\.|[^"\\\n])*"|#[ \t#].*$', "", text, flags=re.M)              # no strings and comments
        named += re.findall(r"\bfn\s+vanaspati_(\w+)", code)
    unread = [n for n in named if n not in fns]
    if unread:
        raise SystemExit("no signature is read of %s: a public function begins a line with `fn vanaspati_`, and its brace "
                         "closes on a line of its own" % unread)
    return fns, structs


def calls(fns, structs, names, which=""):
    out = ["# %s — generated by scripts/truth/gen.py from the signatures in src/; not edited by hand."
           % os.path.basename(files(which)[0]),
           "# Each puts a truth row's arguments, the words at `w`, to one function and writes its answers, words, at `out`.",
           "", "#must_use", "fn _golden_f(w, i): f64 {", "    var x: f64 = 0.0;", "    store64(&x, load64(w + 8 * i));",
           "    return x;", "}", "", "fn _golden_put(out, i, x: f64): i64 {", "    store64(out + 8 * i, load64(&x));",
           "    return 0;", "}", "",
           "# The `n` words of a struct after the call. A field the function leaves alone may hold -0.0, which is 0.0 here.",
           "fn _golden_state(out, w, n): i64 {", "    var i = 0;", "    while (i < n) {", "        var x = load64(w + 8 * i);",
           "        if (x == 0x8000000000000000) { x = 0; }", "        store64(out + 8 * i, x);", "        i = i + 1;", "    }",
           "    return 0;", "}", ""]
    if which and any(n in model.BY_HAND for n in names):
        out[2:2] = ["# %s has the calls whose arguments are no plain words." % by_hand(which)]
    for i, name in enumerate(names):
        if name in model.BY_HAND:
            if "\nfn _golden_%s(w, out): i64 {\n" % name not in read(by_hand(which)):
                raise SystemExit("%s: no fn _golden_%s(w, out): i64" % (by_hand(which), name))
            continue
        params, ret, changes = fns[name]
        body, args, at, states, shift, k = [], [], 0, [], "", 0
        while k < len(params):
            p, t = params[k]
            where = "%s%d" % (shift, at)
            if t == "f64":
                args.append("_golden_f(w, %s)" % where)
                at += 1
            elif t.startswith("*"):
                args.append("w + 8 * (%s)" % where if shift else "w + %d" % (8 * at))
                states.append((at, structs[t[1:]]))
                at += structs[t[1:]]
            elif k + 1 < len(params) and params[k + 1][0] == "n":
                args += ["w + %d" % (8 * at + 8), "load64(w + %d)" % (8 * at)]
                body.append("    var n = load64(w + %d);" % (8 * at))
                shift, at, k = "n + ", at + 1, k + 1
            else:
                word = "load64(w + 8 * (%s))" % where if shift else "load64(w + %d)" % (8 * at)
                args.append(word + " != 0" if t == "bool" else word)
                at += 1
            k += 1
        call = "vanaspati_%s(%s)" % (name, ", ".join(args))
        if ret.startswith("("):
            count = ret.count(",") + 1
            body.append("    var %s = %s;" % (", ".join("r%d" % j for j in range(count)), call))
            body += ["    _golden_put(out, %d, r%d);" % (j, j) for j in range(count)]
        elif ret.startswith("Vanaspati"):
            count = structs[ret]
            body += ["    var r: %s = %s;" % (ret, call), "    memcpy(out, &r, %d);" % (8 * count)]
        elif ret == "f64":
            count = 1
            body += ["    var r: f64 = %s;" % call, "    _golden_put(out, 0, r);"]
        else:
            count = 1
            body.append("    store64(out, %s);" % call)
        if changes:
            for start, size in states:
                body.append("    _golden_state(out + %d, w + %d, %d);" % (8 * count, 8 * start, size))
                count += size
        for j, line in enumerate(body):
            if len(line) > 120:
                cut = line.rfind("), ", 0, 117) + 2
                deep = line[:cut].count("(") - line[:cut].count(")")  # as cyrius fmt indents it
                body[j] = line[:cut] + "\n" + " " * (4 + 2 * deep) + line[cut + 1:]
        out += ["fn _golden_%s(w, out): i64 {" % name] + body + ["    return %d;" % count, "}", ""]
    out += ["# Calls function `id`. Returns how many answers it wrote.", "fn golden_call(id, w, out): i64 {", "    match id {"]
    out += ["        %d => { return _golden_%s(w, out); }" % (i, n) for i, n in enumerate(names)]
    out += ["        _ => { return 0; }", "    }", "    return 0;", "}", "", "#must_use", "#pure",
            "fn golden_name(id): cstring {", "    match id {"]
    out += ['        %d => { return "%s"; }' % (i, n) for i, n in enumerate(names)]
    out += ['        _ => { return ""; }', "    }", '    return "";', "}", "", "#must_use", "#pure", "fn golden_count(): i64 {",
            "    return %d;" % len(names), "}", ""]
    return "\n".join(out)


def by_hand(which):
    return "tests/%s_by_hand.cyr" % which


def answer(name, row):
    got = []
    # Either holds mp.CUT bits of what is left when an f64 cancels to a trace of the least one, 2^2100 times smaller.
    for prec in (6800, 7600):
        mp.PREC[0] = prec
        args = [[mp.R(v) for v in x] if isinstance(x, list) else mp.R(x) if isinstance(x, float) else x for x in row]
        a = model.FNS[name][0](*args)
        words = []
        for v in a if isinstance(a, list) else [a]:
            words += [v] * 3 if isinstance(v, int) else [mp.bits(x) for x in mp.enclose(v)]
        got.append(words)
    if got[0] != got[1]:
        raise ValueError("%s%r: the two precisions disagree" % (name, tuple(row)))
    return got[0]


def work(job):
    i, name, count, seed = job
    mp.PREC[0] = 500                       # what rows are drawn with, whatever this process has done before
    out = []
    for row in model.rows(name, count, seed):
        words = []
        for x in row:
            for v in [len(x)] + x if isinstance(x, list) else [x]:
                words.append(mp.bits_raw(v) if isinstance(v, float) else v)
        a = answer(name, row)
        out.append(struct.pack("<%dq" % (3 + len(words) + len(a)), i, len(words), len(a) // 3, *words, *a))
    return b"".join(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--rows", type=int, default=ROWS)
    ap.add_argument("--seed", default="")
    ap.add_argument("--out")
    ap.add_argument("--only", help="a regular expression on the functions' names")
    ap.add_argument("--set", help="core, or a bridge's name")
    o = ap.parse_args()
    if o.set not in (None, "core", *BRIDGES):
        raise SystemExit("no set %s: core, %s" % (o.set, ", ".join(BRIDGES)))
    read_of = {which: signatures(which) for which in ("", *BRIDGES)}
    every = [n for fns, _ in read_of.values() for n in fns]
    missing = [n for n in every if n not in model.FNS and n not in OTHER]
    extra = [n for n in [*model.FNS, *OTHER] if n not in every]
    twice = [n for n in OTHER if n in model.FNS or OTHER.count(n) > 1] + [n for n in every if every.count(n) > 1]
    if missing or extra or twice:
        raise SystemExit("no truth for %s; no function for %s; listed twice %s" % (missing, extra, twice))
    for which, (fns, structs) in read_of.items():
        if o.set in (None, which or "core"):
            one(o, which, fns, structs)


def one(o, which, fns, structs):
    """Writes a set's rows, and its calls and digest, or holds those to what is there."""
    names = [n for n in fns if n in model.FNS]
    jobs = [(i, n, o.rows if model.FNS[n][1] else 1, o.seed) for i, n in enumerate(names) if not o.only or re.search(o.only, n)]
    with multiprocessing.Pool(max(1, (os.cpu_count() or 2) // 2)) as pool:
        data = b"".join(pool.map(work, jobs, chunksize=1))
    text = calls(fns, structs, names, which)
    digest = "%s  %d functions, %d rows each\n" % (hashlib.sha256(data).hexdigest(), len(names), o.rows)
    calls_at, path, digest_at = files(which)
    if o.out:
        path = "_".join([os.path.splitext(o.out)[0]] + ([which] if which else [])) + os.path.splitext(o.out)[1]
    path = os.path.join(ROOT, path)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as file:
        file.write(data)
    if o.check:
        if read(calls_at) != text or read(digest_at) != digest:
            raise SystemExit("%s or %s is not current: run scripts/truth/gen.py" % (calls_at, digest_at))
        print("truth rows of %s: current, %s" % (which or "the core", digest.split("  ")[1]), end="")
        return
    if not o.out:
        for name, content in ((calls_at, text), (digest_at, digest)):
            with open(os.path.join(ROOT, name), "w") as file:
                file.write(content)
    print("truth rows: wrote %s, %d bytes, %s" % (os.path.relpath(path, ROOT), len(data), digest.split("  ")[1]), end="")


if __name__ == "__main__":
    main()
