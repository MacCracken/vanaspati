#!/usr/bin/env bash
# vanaspati — every check, in under four minutes on three cores; logs in build/gates/, which is made anew.
#
#   bash scripts/gates.sh
#
# In order: the lock, against the tags too, which takes a network or cyrius's cache of them; the truth rows and the
# example's text, made again and held to the committed digests; the build, the bundles and the documents; a project that
# depends on vanaspati as the README says, whose programs are built with logging and without, one for each bridge as its
# guide says, the bundles in one program, and the examples, on x86_64, aarch64 (qemu) and as PE (wine); the suites on
# those three, with
# bounds checks and with logging, each held to x86_64's output byte for byte and to the counts in
# docs/development/state.md, with fmt, lint and docs beside them; a sweep of other rows on the three targets, other
# values of VANASPATI_LOG, fuzzing and coverage, and the counts of answers that state.md gives; then, alone, the benches.
#
# - It verifies and never repairs: a stale generated file or bundle fails, and stays as it was.
# - No Rust is compiled or run, and rust-old/ is not read.
# - A step passes when it came to its end, exited 0 and printed what it has to, with no warning from the compiler.
# - `cyrius test` ends every process that its test left behind. Under wine the wineserver, which all wine programs
#   share, can be one of them, and then the others stop where they are and exit 0. So one wine program waits until the
#   gate ends, on a server that no test started. A `cyrius test --win` outside the gate can still end the server: a
#   suite that exits 0 under wine and prints no summary is run again, twice at most, and is named. On the other targets
#   it fails. A suite whose summary counts a failure is never run again.
set -u
cd "$(dirname "$0")/.." || exit 2
OUT=build/gates
rm -rf "$OUT"
mkdir -p "$OUT"/{elf,bounds,logging,aarch64,pe} || exit 2
export WINEDEBUG=-all WINEDLLOVERRIDES="winedbg.exe=d;${WINEDLLOVERRIDES:-}" # a crash ends, and waits for no debugger
for v in $(compgen -e); do # the gate builds what the manifest says, and logs at the default level
    case $v in CYRIUS_HOME) ;; CYRIUS_* | VANASPATI_*) unset "$v" ;; esac
done
ulimit -c 0
shopt -s nullglob
PY="python3 -B"
CORES=$(nproc)
MANY=$((CORES / 2 > 1 ? CORES / 2 : 1))
FEW=$((CORES / 5 > 1 ? CORES / 5 : 1))
: > "$OUT/failed.txt" # what failed, a line each: a file, since a step beside others runs in a shell of its own
declare -A BESIDE=()  # the process of each step that runs beside others, and its name
WARNING='warn(ing)?:' # how the compiler and the cyrius command begin a warning
# But for one: `cyrius test`, bench, fuzz and coverage keep what a program does not use, whatever cyrius.cyml says, and
# then the compiler remarks on the size of the tables in lib/pravash.cyr. `cyrius build` leaves them out.
REMARK='^warning: large static data \([0-9]+ bytes\)'
warned() { # warned <log> : it has a warning, other than that remark
    grep -vE "$REMARK" "$1" | grep -qiE "$WARNING"
}
T0=$(date +%s)

for tool in cyrius python3 qemu-aarch64 wine; do
    command -v "$tool" > /dev/null || { echo "gates.sh: $tool is required"; exit 2; }
done
fail() { # fail <what> [its log [the pattern of the lines to show]]
    local shown=""
    echo "$1" >> "$OUT/failed.txt" || kill "$$" # with no room to note it, the gate ends here
    if [ -n "${2:-}" ] && [ -s "$2" ]; then
        shown=$(grep -v '^note' "$2" | grep -iE "${3:-}" | tail -12 | sed 's/^/    | /')
    fi
    printf 'FAILED  %s\n%s' "$1" "${shown:+$shown$'\n'}"
}
run() { # run <name> <pattern that its output must have> <command...>
    local name=$1 want=$2 log=$OUT/$1.txt start rc
    shift 2
    start=$(date +%s)
    timeout -k 5 600 "$@" > "$log" 2>&1 & # waited for, so that Ctrl-C need not wait
    wait $!
    rc=$?
    if [ "$rc" -ne 0 ]; then
        fail "$name (exit $rc)" "$log"
    elif warned "$log"; then
        fail "$name (a warning)" "$log" "$WARNING"
    elif ! grep -qE "$want" "$log"; then
        fail "$name (nothing matches /$want/)" "$log"
    else
        echo "ok      $name: $(grep -E "$want" "$log" | tail -1 | sed 's/^ *//') ($(($(date +%s) - start)) s)"
    fi
}
beside() { # beside <command...> : starts one of the functions here beside what runs, for settle to wait for
    "$@" &
    BESIDE[$!]=${*:1:2}
}
end() { # ends a process, unless it is the gate, and all that it started
    local under child
    under=$(pgrep -P "$1")
    [ "$1" = "$$" ] || kill "$1" 2> /dev/null
    for child in $under; do end "$child"; done
}
trap 'trap - INT; end $$; exit 130' INT # Ctrl-C: what runs beside would go on by itself
settle() { # waits for all that beside started; one that did not come to its end, such as a killed one, fails
    local job
    for job in "${!BESIDE[@]}"; do
        wait "$job" || fail "${BESIDE[$job]} (it stopped with exit $?)"
    done
    BESIDE=()
}
answers() { # a program's log without what the compiler says, the log events and the line endings of Windows
    tr -d '\r' < "$1" | grep -vE '^(note|=== cyrius|compile|OK \()|^ +(note|hint|PASS):|^\[[0-9]+\] \[[A-Z]+\] '"|$REMARK"
}
stop() {
    [ -s "$OUT/failed.txt" ] || return
    printf '\n%d failed:\n' "$(wc -l < "$OUT/failed.txt")"
    sed 's/^/  /' "$OUT/failed.txt"
    exit 1
}

hold() { # keeps a wine program waiting, and so the wineserver, until the gate ends; another when that one was ended
    while kill -0 "$$" 2> /dev/null; do
        tail --pid="$$" -f /dev/null | wine cmd
        sleep 0.1
    done
}
hold > /dev/null 2>&1 &

echo "vanaspati $(cat VERSION) at $(git rev-parse --short HEAD 2> /dev/null), $(cyrius version 2>&1 | head -1)"

# ── The lock, first: a build writes lib/ again, and would repair what a later check should find ─────────────────────
run deps 'exactly what the tags resolve' cyrius deps --locked
run deps-bridges 'exactly what the tags resolve' cyrius deps --locked --features bridges
stop
BRIDGES=$(sed -nE 's/^\[lib\.([a-z]+)\]$/\1/p' cyrius.cyml) # each is src/<name>.cyr and dist/vanaspati-<name>.cyr

# ── The truth: rows made again by MPFR, the same as when they were committed ────────────────────────────────────────
beside run truth 'current' $PY scripts/truth/gen.py --check
beside run arithmetic 'current' $PY scripts/truth/num.py --check
beside run wide-arithmetic 'current' $PY scripts/truth/wide.py --check
beside run example-text 'current' $PY scripts/truth/example.py --check
beside run drawing-rows 'current' $PY scripts/truth/drawing.py --check
beside run sweep-rows 'rows' $PY scripts/truth/gen.py --rows 400 --seed gates --out build/sweep.bin
settle
stop

# ── The build, the bundle, the documents and a consumer's project ───────────────────────────────────────────────────
diff <(sed -n '/^modules = \[/,/^\]/s/^ *"\(.*\)",*$/\1/p' cyrius.cyml) \
    <(sed -n 's/^include "\(src\/.*\)"$/\1/p' src/vanaspati.cyr) > "$OUT/modules.txt" \
    || fail "modules (src/vanaspati.cyr does not include cyrius.cyml's modules in their order)" "$OUT/modules.txt"
diff <(sed -n 's/^include "\(src\/.*\)"$/\1/p' src/vanaspati.cyr | sort) \
    <(find src -name '*.cyr' ! -name main.cyr ! -name vanaspati.cyr | sort | grep -vxF "$(printf 'src/%s.cyr\n' $BRIDGES)") \
    > "$OUT/files.txt" || fail "modules (a file in src/ is no module and no bridge)" "$OUT/files.txt"
run build 'OK \(' cyrius build src/main.cyr build/vanaspati
run runs '^vanaspati ready$' ./build/vanaspati
# A bridge's bundle is compiled alone here, and so uses names that nothing defines: tests/bundles.cyr shows that the
# partner and the core have them all. The core's may use none.
timeout -k 5 600 cyrius distlib --check > "$OUT/bundles.txt" 2>&1 || fail "bundles (exit $?)" "$OUT/bundles.txt"
for b in '' $BRIDGES; do
    grep -qx "  current: dist/vanaspati${b:+-$b}.cyr" "$OUT/bundles.txt" \
        || fail "bundles (dist/vanaspati${b:+-$b}.cyr is not current)" "$OUT/bundles.txt"
done
if sed '/current: dist\/vanaspati\.cyr$/q' "$OUT/bundles.txt" | grep -qiE "undefined|$WARNING"; then
    fail "bundles (the core's uses a name nothing defines)" "$OUT/bundles.txt"
fi
echo "ok      bundles: $(tail -1 "$OUT/bundles.txt" | sed 's/^ *//')"
run documents '^documents: .*, 0 wrong$' $PY scripts/docs.py "$OUT"
for project in consumer consumer-logging; do
    cat > "$OUT/$project/src/level.cyr" << 'END'
include "lib/vanaspati.cyr"

alloc_init();
#ifdef VANASPATI_LOGGING
print_num(vanaspati_log_init());
println(" is the level");
#endif
var rate: f64 = vanaspati_photosynthesis_rate(20.0, 0.05, 800.0);
print_num(load64(&rate));
println(" is the rate");
sys_exit_group(0);
END
done
for project in "$OUT"/consumer*/; do
    project=$(basename "$project")
    run "$project-deps" '^[1-9] deps resolved$' env -C "$OUT/$project" cyrius deps
done
for b in $BRIDGES; do
    for f in tests/"$b".{t,b,f}cyr tests/golden_"$b".tcyr; do
        [ -f "$f" ] || fail "bridges ($f is missing)"
    done
    [ -d "$OUT/consumer-$b" ] || fail "documents (docs/guides/bridges.md has no manifest and program for $b alone)"
done
consumers() { # consumers <elf|aarch64|pe> : on one target, the programs of the consumer's projects, and the examples
    local flag=() how=() project define e name want
    case $1 in
        aarch64) flag=(--aarch64) how=(qemu-aarch64) ;;
        pe) flag=(--win) how=(wine) ;;
    esac
    for project in "$OUT"/consumer*/; do
        project=$(basename "$project")
        define=()
        [ "$project" != consumer-logging ] || define=(-D VANASPATI_LOGGING)
        for e in "$OUT/$project"/src/*.cyr; do
            name=$(basename "$e" .cyr)
            case $project/$name in
                consumer/level) want=' is the rate' ;;
                consumer-logging/level) want='^5 is the level' ;;
                *) want='^ready' ;;
            esac
            run "$project-$name-$1-build" 'OK \(' env -C "$OUT/$project" cyrius build "${flag[@]}" "${define[@]}" \
                "src/$name.cyr" "build/$name-$1"
            run "$project-$name-$1" "$want" env VANASPATI_LOG=vanaspati=trace "${how[@]}" "$OUT/$project/build/$name-$1"
        done
    done
    for define in '' '-D VANASPATI_LOGGING'; do # no quotes: none, or two words
        name=bundles${define:+-logging}-$1
        run "$name-build" 'OK \(' cyrius build "${flag[@]}" $define tests/bundles.cyr "$OUT/$name"
        run "$name" "^the bundles: " "${how[@]}" "$OUT/$name"
    done
    for e in docs/examples/*.cyr; do
        name=$(basename "$e" .cyr)
        run "example-$name-$1-build" 'OK \(' cyrius build "${flag[@]}" "$e" "$OUT/$name-$1"
        run "example-$name-$1" '.' "${how[@]}" "$OUT/$name-$1"
        diff <(tr -d '\r' < "$OUT/example-$name-$1.txt") "docs/examples/$name.expected" > "$OUT/example-$name-$1.diff" \
            || fail "example-$name-$1 (not docs/examples/$name.expected)" "$OUT/example-$name-$1.diff"
    done
}
for t in elf aarch64 pe; do beside consumers "$t"; done
settle
for log in "$OUT"/bundles{,-logging}-{elf,aarch64,pe}.txt; do
    diff <(answers "$OUT/bundles-elf.txt") <(answers "$log") > "${log%.txt}.diff" \
        || fail "$(basename "$log" .txt) (its output is not x86_64's)" "${log%.txt}.diff"
done
stop

# ── The suites ──────────────────────────────────────────────────────────────────────────────────────────────────────
one() { # one <folder> <suite> <flag...> : the suite's log and its exit code; under wine again when it lost its output
    local folder=$1 suite=$2 log=build/gates/$1/$(basename "$2" .tcyr).txt tries=0 rc
    shift 2
    while :; do
        timeout -k 5 300 cyrius test "$@" "$suite" > "$log" 2>&1
        rc=$?
        [ "$folder" = pe ] && grep -q 'no assert summary on stdout' "$log" && [ "$tries" -lt 2 ] || break
        tries=$((tries + 1))
        echo "$suite" >> build/gates/lost.txt
    done
    echo "$rc" > "${log%.txt}.rc"
}
export -f one
: > "$OUT/lost.txt"
suites() { # suites <folder> <how many at once> <flag...> : the slowest first
    local folder=$1 at_once=$2
    shift 2
    printf '%s\0' tests/{golden,flush}.tcyr $(ls -S tests/*.tcyr | grep -vE '/(golden|flush)\.tcyr') \
        | xargs -0 -P "$at_once" -I{} bash -c 'one "$@"' _ "$folder" {} "$@" \
        || fail "suites on $folder (xargs: exit $?)"
}
read -r SUITES ASSERTIONS < <(tr '\n' ' ' < docs/development/state.md \
    | sed -nE 's/.*[^0-9]([0-9]+) suites with ([0-9,]+) assertions.*/\1 \2/p' | tr -d ,)
judged=0
judge() { # judge <folder> : every suite exited 0 and printed one summary, a good one, and what it prints on x86_64
    local passed=0 files=0 good=0 suite log rc summary n
    for suite in tests/*.tcyr; do
        log=$OUT/$1/$(basename "$suite" .tcyr).txt
        rc=$(cat "${log%.txt}.rc" 2> /dev/null || echo unknown)
        summary=$(cat "$log" 2> /dev/null | tr -d '\r' | grep -E '^[0-9]+ passed, [0-9]+ failed')
        n=0
        [[ $summary =~ ^([1-9][0-9]*)\ passed,\ 0\ failed\ \(([0-9]+)\ total\)$ ]] \
            && [ "${BASH_REMATCH[1]}" = "${BASH_REMATCH[2]}" ] && n=${BASH_REMATCH[1]}
        files=$((files + 1))
        passed=$((passed + n))
        if [ "$rc" != 0 ]; then
            fail "$suite on $1 (exit $rc)" "$log"
        elif [ "$n" -eq 0 ]; then
            fail "$suite on $1 (not one summary, with none failed)" "$log" '[0-9]+ passed'
        elif warned "$log"; then
            fail "$suite on $1 (a warning)" "$log" "$WARNING"
        elif ! diff <(answers "$OUT/elf/$(basename "$log")") <(answers "$log") > "${log%.txt}.diff"; then
            fail "$suite on $1 (its output is not x86_64's)" "${log%.txt}.diff"
        else
            good=$((good + 1))
        fi
    done
    if [ "$good" -ne "$files" ]; then
        echo "        suites on $1: $((files - good)) of $files failed"
    elif [ "$files $passed" != "$SUITES $ASSERTIONS" ]; then
        fail "suites on $1 ($passed assertions in $files files, not the ${ASSERTIONS:-?} in ${SUITES:-?} of state.md)"
    else
        echo "ok      suites on $1: $passed assertions in $files files, as state.md says"
    fi
    judged=$((judged + 1))
}
form() { # form <file> : a line for each of fmt, lint and, in src/, doc that refuses it
    local out
    cyrius fmt --check "$1" > /dev/null 2>&1 || echo "fmt $1"
    cyrius lint "$1" 2>&1 | grep -q '^0 warnings' || echo "lint $1"
    case $1 in src/*)
        out=$(cyrius doc --check "$1" 2>&1) || echo "doc $1"
        ! grep -qE '[1-9][0-9]* undocumented' <<< "$out" || echo "doc $1: $(grep 'undocumented: ' <<< "$out")" ;;
    esac
    return 0
}
export -f form
forms() { # every source file's form
    find src tests docs/examples -name '*.*cyr' -type f -print0 \
        | xargs -0 -P "$FEW" -I{} bash -c 'form "$1"' _ {} > "$OUT/form.txt" || fail "form (xargs: exit $?)"
}
start=$(date +%s)
beside suites elf "$MANY" # beside, so that Ctrl-C finds them
settle
beside suites pe "$FEW" --win
beside suites bounds "$FEW" --bounds
beside suites logging "$FEW" -D VANASPATI_LOGGING
beside suites aarch64 "$FEW" --aarch64
beside forms
settle
for folder in elf bounds logging aarch64 pe; do judge "$folder"; done
[ "$judged" -eq 5 ] || fail "suites ($judged of the 5 runs were judged)"
lost=$(xargs < "$OUT/lost.txt")
echo "        suites: $(($(date +%s) - start)) s${lost:+; wine lost an output of $lost and ran it again}"
if [ -s "$OUT/form.txt" ]; then fail "form" "$OUT/form.txt"; else echo "ok      form: fmt, lint and docs"; fi
run vet ' 0 missing' cyrius vet src/main.cyr
for suite in golden $(printf 'golden_%s ' $BRIDGES); do
    beside run "sweep-$suite-elf" ' 0 failed ' cyrius test -D VANASPATI_SWEEP "tests/$suite.tcyr"
    beside run "sweep-$suite-aarch64" ' 0 failed ' cyrius test --aarch64 -D VANASPATI_SWEEP "tests/$suite.tcyr"
    beside run "sweep-$suite-pe" ' 0 failed ' cyrius test --win -D VANASPATI_SWEEP "tests/$suite.tcyr"
done
for b in $BRIDGES; do # their events there too: tests/logging.tcyr, which every target runs, has the core's alone
    beside run "events-$b-aarch64" ' 0 failed ' cyrius test --aarch64 -D VANASPATI_LOGGING "tests/$b.tcyr"
    beside run "events-$b-pe" ' 0 failed ' cyrius test --win -D VANASPATI_LOGGING "tests/$b.tcyr"
done
beside run logging-off ' 0 failed ' env VANASPATI_LOG=off cyrius test tests/logging.tcyr
beside run logging-refused ' 0 failed ' env VANASPATI_LOG=loud cyrius test tests/logging.tcyr
beside run fuzz ' 0 problems$' cyrius fuzz --poison=ab --bounds
beside run coverage 'Functions executed' cyrius coverage --exec --min 100
settle
for log in "$OUT"/sweep-*-{aarch64,pe}.txt; do
    diff <(answers "${log%-*}-elf.txt") <(answers "$log") > "${log%.txt}.diff" \
        || fail "$(basename "$log" .txt) (its output is not x86_64's)" "${log%.txt}.diff"
done
for pair in 'elf/golden*:golden answers' 'sweep-*-elf:in the sweep'; do
    n=$(cat "$OUT"/${pair%%:*}.txt | sed -nE 's/^in all ([0-9]+) answers, not the nearest f64: ([0-9]+)$/\1 \2/p' \
        | awk '{ all += $1; far += $2 } END { print all + 0, far + 0 }')
    echo "        ${n% *} ${pair#*:}, ${n#* } of them not the nearest f64"
    tr -d , < docs/development/state.md | grep -qE "(^|[^0-9])${n% *} ${pair#*:}" \
        || fail "state.md (not the ${n% *} ${pair#*:})"
done

# ── Alone ───────────────────────────────────────────────────────────────────────────────────────────────────────────
run bench '^=== [1-9][0-9]* passed, 0 failed ===$' cyrius bench

stop
echo "every check passed, in $(($(date +%s) - T0)) s"
