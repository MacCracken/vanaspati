#!/usr/bin/env bash
# vanaspati — every check, in about a minute and a half on 16 cores; logs in build/gates/.
#
#   bash scripts/gates.sh
#
# In order: the lock; the truth rows and the example's text, made again and held to the committed digests; the build, the
# bundle, what a consumer of it sees, and the documents' links and programs; the suites on x86_64, with bounds checks,
# with logging, on aarch64 (qemu) and as PE (wine), each held to x86_64's output byte for byte, with fmt, lint and docs
# beside them; a sweep of other rows on the three targets, fuzzing and coverage; then, alone, the benches.
#
# - It verifies and never repairs: a stale generated file or bundle fails, and stays as it was.
# - No Rust is compiled or run, and rust-old/ is not read.
# - A wine run can lose its output and still exit 0, more often the more of them run at once. So two run at a time, and
#   one that exits 0 and prints no summary at all is run again, twice at most, and the count is printed. A test that
#   fails is never run again.
set -u
cd "$(dirname "$0")/.." || exit 2
OUT=build/gates
mkdir -p "$OUT"/{elf,bounds,logging,aarch64,pe}
export WINEDEBUG=-all
for v in $(compgen -e); do # the gate builds what the manifest says
    case $v in CYRIUS_HOME) ;; CYRIUS_*) unset "$v" ;; esac
done
ulimit -c 0
shopt -s nullglob
PY="python3 -B"
CORES=$(nproc)
MANY=$((CORES / 2 > 1 ? CORES / 2 : 1))
FEW=$((CORES / 5 > 1 ? CORES / 5 : 1))
: > "$OUT/failed.txt" # what failed, a line each: a file, since a step beside others runs in a shell of its own
T0=$(date +%s)

for tool in cyrius python3 qemu-aarch64 wine; do
    command -v "$tool" > /dev/null || { echo "gates.sh: $tool is required"; exit 2; }
done
fail() { # fail <what> [its log]
    echo "$1" >> "$OUT/failed.txt"
    echo "FAILED  $1"
    if [ -n "${2:-}" ] && [ -s "$2" ]; then grep -v '^note' "$2" | tail -12 | sed 's/^/    | /'; fi
}
run() { # run <name> <pattern that its output must have> <command...>
    local name=$1 want=$2 log=$OUT/$1.txt start rc
    shift 2
    start=$(date +%s)
    timeout -k 5 600 "$@" > "$log" 2>&1
    rc=$?
    if [ "$rc" -ne 0 ]; then
        fail "$name (exit $rc)" "$log"
    elif ! grep -qE "$want" "$log"; then
        fail "$name (nothing matches /$want/)" "$log"
    else
        echo "ok      $name: $(grep -E "$want" "$log" | tail -1 | sed 's/^ *//') ($(($(date +%s) - start)) s)"
    fi
}
quiet() { # quiet <name> : its log has no warning
    if grep -qi 'warning' "$OUT/$1.txt"; then fail "$1 (a warning)" "$OUT/$1.txt"; fi
}
stop() {
    [ -s "$OUT/failed.txt" ] || return
    printf '\n%d failed:\n' "$(wc -l < "$OUT/failed.txt")"
    sed 's/^/  /' "$OUT/failed.txt"
    exit 1
}

echo "vanaspati $(cat VERSION) at $(git rev-parse --short HEAD 2> /dev/null), $(cyrius version 2>&1 | head -1)"

# ── The lock, first: a build writes lib/ again, and would repair what a later check should find ─────────────────────
run deps 'exactly what the tags resolve' cyrius deps --locked
stop

# ── The truth: rows made again by MPFR, the same as when they were committed ────────────────────────────────────────
run truth 'current' $PY scripts/truth/gen.py --check &
run arithmetic 'current' $PY scripts/truth/num.py --check &
run example-text 'current' $PY scripts/truth/example.py --check &
run sweep-rows 'rows' $PY scripts/truth/gen.py --rows 400 --seed gates --out build/sweep.bin &
wait
stop

# ── The build, the bundle and its consumers ─────────────────────────────────────────────────────────────────────────
diff <(sed -n '/^modules = \[/,/^\]/s/^ *"\(.*\)",*$/\1/p' cyrius.cyml) \
    <(sed -n 's/^include "\(src\/.*\)"$/\1/p' src/vanaspati.cyr) > "$OUT/modules.txt" \
    || fail "modules (src/vanaspati.cyr does not include cyrius.cyml's modules in their order)" "$OUT/modules.txt"
run build 'OK \(' cyrius build src/main.cyr build/vanaspati
quiet build
run runs '^vanaspati ready$' ./build/vanaspati
run bundle 'current: dist/vanaspati.cyr' cyrius distlib --check
quiet bundle
if grep -q 'undefined' "$OUT/bundle.txt"; then fail "bundle (it uses a name nothing defines)" "$OUT/bundle.txt"; fi
cat > "$OUT/consumer.cyr" << 'END'
include "dist/vanaspati.cyr"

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
target() { # target <elf|aarch64|pe> : sets flag and how
    case $1 in
        elf) flag=() how=() ;;
        aarch64) flag=(--aarch64) how=(qemu-aarch64) ;;
        pe) flag=(--win) how=(wine) ;;
    esac
}
for t in elf aarch64 pe; do
    target "$t"
    run "consumer-$t-build" 'OK \(' cyrius build "${flag[@]}" "$OUT/consumer.cyr" "$OUT/consumer-$t"
    quiet "consumer-$t-build"
    run "consumer-$t" ' is the rate' "${how[@]}" "$OUT/consumer-$t"
    run "consumer-$t-logging-build" 'OK \(' cyrius build "${flag[@]}" -D VANASPATI_LOGGING "$OUT/consumer.cyr" \
        "$OUT/consumer-$t-logging"
    run "consumer-$t-logging" '^5 is the level' env VANASPATI_LOG=vanaspati=trace "${how[@]}" "$OUT/consumer-$t-logging"
    for e in docs/examples/*.cyr; do
        name=$(basename "$e" .cyr)
        run "example-$name-$t-build" 'OK \(' cyrius build "${flag[@]}" "$e" "$OUT/$name-$t"
        quiet "example-$name-$t-build"
        run "example-$name-$t" '.' "${how[@]}" "$OUT/$name-$t"
        diff <(tr -d '\r' < "$OUT/example-$name-$t.txt") "docs/examples/$name.expected" > "$OUT/example-$name-$t.diff" \
            || fail "example-$name-$t (not docs/examples/$name.expected)" "$OUT/example-$name-$t.diff"
    done
done
run documents ' 0 lead nowhere, [1-9]' $PY scripts/docs.py "$OUT"
for e in "$OUT"/doc-*.cyr; do
    name=$(basename "$e" .cyr)
    run "$name-build" 'OK \(' cyrius build "$e" "$OUT/$name"
    quiet "$name-build"
    run "$name" '^ready$' "$OUT/$name"
done
stop

# ── The suites ──────────────────────────────────────────────────────────────────────────────────────────────────────
one() { # one <folder> <suite> <flag...> : the suite's log; again when it exits 0 with no summary at all
    local log=build/gates/$1/$(basename "$2" .tcyr).txt suite=$2 tries=0
    shift 2
    while :; do
        timeout -k 5 300 cyrius test "$@" "$suite" > "$log" 2>&1
        grep -q 'no assert summary on stdout' "$log" && [ "$tries" -lt 2 ] || break
        tries=$((tries + 1))
        echo "$suite" >> build/gates/lost.txt
    done
}
export -f one
: > "$OUT/lost.txt"
suites() { # suites <folder> <how many at once> <flag...>
    local folder=$1 at_once=$2
    shift 2
    printf '%s\0' tests/golden.tcyr $(ls -S tests/*.tcyr | grep -v golden.tcyr) | xargs -0 -P "$at_once" -I{} bash -c 'one "$@"' _ "$folder" {} "$@"
}
answers() { # a suite's log without what the compiler says, the log events and the line endings of Windows
    tr -d '\r' < "$1" | grep -vE '^(note|=== cyrius|compile|OK \()|^ +(note|PASS|FAIL):|^\[[0-9]+\] \[[A-Z]+\] '
}
judge() { # judge <folder> : every suite passed, printed a summary, and said what it says on x86_64
    local passed=0 n files=0 log
    for suite in tests/*.tcyr; do
        log=$OUT/$1/$(basename "$suite" .tcyr).txt
        files=$((files + 1))
        n=$(tr -d '\r' < "$log" | sed -n 's/^\([1-9][0-9]*\) passed, 0 failed (\1 total)$/\1/p')
        if [ -z "$n" ]; then
            fail "$suite on $1" "$log"
        else
            passed=$((passed + n))
            [ "$1" = elf ] || diff <(answers "$OUT/elf/$(basename "$log")") <(answers "$log") > "$log.diff" \
                || fail "$suite on $1 (its output is not x86_64's)" "$log.diff"
        fi
    done
    echo "ok      suites on $1: $passed assertions in $files files"
}
form() { # form <file> : formatted, no lint, and in src/ every function documented; a line for each refusal
    local out
    cyrius fmt --check "$1" > /dev/null 2>&1 || echo "fmt $1"
    cyrius lint "$1" 2>&1 | grep -q '^0 warnings' || echo "lint $1"
    case $1 in src/*)
        out=$(cyrius doc --check "$1" 2>&1) || echo "doc $1"
        if grep -qE '[1-9][0-9]* undocumented' <<< "$out"; then echo "doc $1: $(grep 'undocumented: ' <<< "$out")"; fi ;;
    esac
}
export -f form
start=$(date +%s)
suites elf "$MANY"
suites pe 2 --win &
suites bounds "$FEW" --bounds &
suites logging "$FEW" -D VANASPATI_LOGGING &
suites aarch64 "$FEW" --aarch64 &
find src tests docs/examples -name '*.*cyr' -type f -print0 | xargs -0 -P "$FEW" -I{} bash -c 'form {}' > "$OUT/form.txt" &
wait
for folder in elf bounds logging aarch64 pe; do judge "$folder"; done
echo "ok      suites: $(($(date +%s) - start)) s; wine lost $(wc -l < "$OUT/lost.txt") outputs, whose suites ran again"
[ -s "$OUT/form.txt" ] && fail "form" "$OUT/form.txt" || echo "ok      form: fmt, lint and docs"
run vet ' 0 missing' cyrius vet src/main.cyr
run sweep-elf ' 0 failed ' cyrius test -D VANASPATI_SWEEP tests/golden.tcyr &
run sweep-aarch64 ' 0 failed ' cyrius test --aarch64 -D VANASPATI_SWEEP tests/golden.tcyr &
run sweep-pe ' 0 failed ' cyrius test --win -D VANASPATI_SWEEP tests/golden.tcyr &
run fuzz ' 0 problems$' cyrius fuzz --poison=ab --bounds &
run coverage 'Functions executed' cyrius coverage --exec --min 80 &
wait
for t in aarch64 pe; do
    diff <(answers "$OUT/sweep-elf.txt") <(answers "$OUT/sweep-$t.txt") > "$OUT/sweep-$t.diff" \
        || fail "sweep-$t (its output is not x86_64's)" "$OUT/sweep-$t.diff"
done
grep '^in all' "$OUT/sweep-elf.txt"

# ── Alone ───────────────────────────────────────────────────────────────────────────────────────────────────────────
run bench '^=== [1-9][0-9]* passed, 0 failed ===$' cyrius bench

stop
echo "every check passed, in $(($(date +%s) - T0)) s"
