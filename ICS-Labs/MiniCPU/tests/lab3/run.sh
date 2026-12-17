#!/bin/sh
# Lab 3: page tables, the TLB and huge pages.
#
#   sh tests/lab3/run.sh [DIR]
#
# The lab has three parts:
#
#   part 1   10 points   pagetable.h: pt_index, pte_addr, pte_read, pte_write
#   part 2   60 points   mmu.c and vm_map: page tables and the TLB
#   part 3   30 points   huge pages in mmu.c and vm_map_huge
#
# Parts 2 and 3 call the four functions of part 1, and so do the groups
# of mini-unit they run. Their items run only when part 1 has full marks
# (needs, tests/lib.sh); until then each of them is skipped and scores 0.
#
# unit: mini-unit (tests/unit.c) calls the functions directly, in five
# groups. The group pagetable calls the four functions of
# src/lab3/pagetable.h: pt_index at every level, with the bits above 47
# ignored, pte_addr on entries with flags and high bits set, and pte_read
# and pte_write on two tables whose lines are dirty in the cache, the
# neighbouring entries untouched and the entries in DRAM after
# cache_flush. The other groups write and read the page tables with these
# functions of pagetable.h as well.
# The group mmu calls mmu_translate, mmu_tlb_flush and
# mmu_tlb_invalidate on page tables it writes itself: the accessed and
# dirty bits, the dirty bit of a write to a page the TLB holds from a
# read, write protection after a walk and after a TLB hit, a translation
# that stays in the TLB until the flush, and the one page mmu_tlb_invalidate
# removes. The group vm calls vm_map alone and reads the page tables it
# builds: the tables allocated, the entries of level 0 and an entry
# replaced.
# The group mmu-huge calls mmu_translate, mmu_tlb_invalidate and
# mmu_tlb_flush on page tables it writes itself, with two huge pages and a
# page of 4 KiB next to them: the offset of 21 bits, one TLB entry for
# every page of 4 KiB in a huge page, the accessed and dirty bits in the
# entry of the PD, write protection, the pages around a huge page, and
# mmu_tlb_invalidate of any address in a huge page. The group vm-huge
# calls vm_map_huge and reads the tables it builds, without mmu.c.
#
# The size of the TLB and its replacement are free, so hits and misses are
# not compared one by one: their sum, the number of translations, is fixed
# by the programs, and the misses of matmul must stay small. For
# guest/tinytf with a random seed (SEED, see tests/lib.sh) the number of
# translations is counted in the trace of --memtrace (frame/memtrace.c).
#
# Every run of mini-cpu here must also show that the translations walked
# the page tables in guest memory (walk_check): a translation kept on the
# host, as in frame/cpu/pagemap.c, runs the programs just as well.
#
# huge-pages: with mini-cpu --huge-pages the loader, brk and mmap map with
# vm_map_huge every range of 2 MiB they can; the pages mapped and their
# flags are the same as without it. The programs therefore print the same,
# run the same instructions and make the same translations, and only the
# split of hits and misses changes: guest/stride, which goes through 8 MiB
# page by page, in .bss or on the heap, must have at most a tenth of the
# misses it has without huge pages.
LABNO=3 DIR=${1:-.}
. tests/lib.sh

# tlb [--huge-pages] PROGRAM ARGS...: "hits misses faults" from --stats
tlb() {
    cpu --stats "$@" 2>&1 >/dev/null |
        sed -n 's/^tlb   hits \([0-9]*\)  misses \([0-9]*\)  page faults \([0-9]*\)$/\1 \2 \3/p'
}
# walk_check TRACE ERR [huge]: the run whose --memtrace is TRACE and whose
# stderr with --stats is ERR walked the page tables: ranges <= misses <=
# PML4 reads. The ranges are the distinct pages of 4 KiB of the "t" lines,
# or with huge, for a run with --huge-pages, the distinct ranges of 2 MiB
# at multiples of 2 MiB that hold them. The TLB is empty after power-on,
# and one entry of it holds a page of 4 KiB or a huge page, within one
# range of 2 MiB, so the first translation in each range is a miss,
# whatever the TLB. Every miss walks from the PML4, the page at
# mmu_cr3() = 0x1000, and reads it through the cache: an "r" line in
# 0x1000 .. 0x1fff. vm_map and vm_map_huge, which brk calls while the
# program runs, read the PML4 as well. MISSES is set.
walk_check() {
    MISSES=$(sed -n 's/^tlb   hits [0-9]*  misses \([0-9]*\)  page faults [0-9]*$/\1/p' "$2")
    if [ -z "$MISSES" ] || [ ! -f "$1" ]; then
        echo "no tlb line in the output of --stats, or no trace"; head -n 3 "$2"; return 1
    fi
    if [ "${3:-}" = huge ]; then
        _what="ranges of 2 MiB"
        _ranges=$(awk '$1 == "t" {
                           n = length($2)
                           if (n <= 5) { print 0; next }
                           prefix = substr($2, 1, n - 5)
                           digit = index("0123456789abcdef", substr(prefix, length(prefix), 1)) - 1
                           print substr(prefix, 1, length(prefix) - 1) "-" int(digit / 2)
                       }' "$1" | sort -u | wc -l | tr -d ' ')
    else
        _what="pages"
        _ranges=$(awk '$1 == "t" { print (length($2) > 3 ? substr($2, 1, length($2) - 3) : 0) }' "$1" |
                  sort -u | wc -l | tr -d ' ')
    fi
    _reads=$(grep -c '^r 1[0-9a-f][0-9a-f][0-9a-f] ' "$1")
    if [ "$MISSES" -lt "$_ranges" ]; then
        echo "$MISSES TLB misses for $_ranges $_what translated: the TLB is empty after power-on,"
        echo "so the first translation in each of them is a miss"
        return 1
    fi
    if [ "$_reads" -lt "$MISSES" ]; then
        echo "$MISSES TLB misses, $_reads reads of the PML4 (0x1000 .. 0x1fff in --memtrace):"
        echo "every miss walks the page tables from mmu_cr3() with pte_read"
        return 1
    fi
}
# walked [--huge-pages] PROGRAM ARGS...: mini-cpu --stats --memtrace with
# these arguments walks the page tables (walk_check); its exit status does
# not matter
walked() {
    _unit=
    [ "$1" = --huge-pages ] && _unit=huge
    rm -f "$TMP/walk"
    cpu --stats --memtrace "$TMP/walk" "$@" > /dev/null 2> "$TMP/walkerr"
    walk_check "$TMP/walk" "$TMP/walkerr" $_unit || { echo "($*)"; return 1; }
}

programs() {
    for program in hello sum matmul heap pattern simd stride; do
        hasline "$(val "insns.$program")" cpu --stats "$G/$program" &&
            walked "$G/$program" || return 1
    done
    out "sum = 1566720" cpu $G/heap &&
    out "sum = 4196352" cpu $G/stride
}
# translated KEY [--huge-pages] PROGRAM ARGS...: hits + misses of the run
# are the value of tlb.KEY in expected.txt, with no page fault
translated() {
    _key=$1; shift
    _run="$*"
    set -- $(tlb "$@")
    is "$(val "tlb.$_key") 0" "$(( ${1:-0} + ${2:-0} )) ${3:-none}" ||
        { echo "(hits + misses and page faults of $_run)"; return 1; }
}
translations() {
    for program in hello sum matmul heap simd stride; do
        translated $program "$G/$program" && walked "$G/$program" || return 1
    done
}
small() {
    walked "$G/matmul" || return 1
    [ "$MISSES" -lt 32 ] && return 0
    echo "$G/matmul: $MISSES TLB misses, expected fewer than 32"; return 1
}
# faults [--huge-pages]: deep runs past the end of its stack; readonly
# stores to its code, a page that is in the TLB without write permission
faults() {
    _opts="$*"
    hasline "fault (page fault) after 2853 instructions:" cpu $_opts $G/deep &&
    hasline "faulting address 0x7ffffffbec80" cpu $_opts $G/deep &&
    set -- $(tlb $_opts $G/deep) && is 1 "${3:-none}" &&
    hasline "fault (page fault) after 2 instructions:" cpu $_opts $G/readonly &&
    hasline "faulting address 0x401000" cpu $_opts $G/readonly &&
    set -- $(tlb $_opts $G/readonly) && is 1 "${3:-none}" &&
    walked $_opts "$G/deep" && walked $_opts "$G/readonly"
}

tinytf() {
    rand 1000000; seed=$RND; rand 12; ntokens=$((RND + 1))
    out "$(python3 tests/reference.py tinytf $seed $ntokens)" \
        cpu --stats --memtrace "$TMP/trace" $G/tinytf $seed $ntokens ||
        { echo "($G/tinytf $seed $ntokens)"; return 1; }
    set -- $(sed -n 's/^tlb   hits \([0-9]*\)  misses \([0-9]*\)  page faults \([0-9]*\)$/\1 \2 \3/p' "$TMP/err")
    is "$(grep -c '^t ' "$TMP/trace") 0" "$(( ${1:-0} + ${2:-0} )) ${3:-none}" ||
        { echo "(hits + misses and page faults of $G/tinytf $seed $ntokens; expected: translations in --memtrace)"
          return 1; }
    walk_check "$TMP/trace" "$TMP/err" || { echo "($G/tinytf $seed $ntokens)"; return 1; }
}

# huge_same: with --huge-pages the output, the instruction count and the
# number of translations are those without it, and the misses walk the
# tables. stride heap maps its array with brk while it runs.
huge_same() {
    for program in hello sum matmul heap pattern simd stride; do
        hasline "$(val "insns.$program")" cpu --huge-pages --stats "$G/$program" ||
            { echo "($G/$program with --huge-pages)"; return 1; }
    done
    hasline "$(val insns.stride.heap)" cpu --huge-pages --stats $G/stride heap ||
        { echo "($G/stride heap with --huge-pages)"; return 1; }
    out "sum = 1566720" cpu --huge-pages $G/heap &&
    out "sum = 4196352" cpu --huge-pages $G/stride &&
    out "sum = 4196352" cpu --huge-pages $G/stride heap || return 1
    for program in hello sum matmul heap simd stride; do
        translated $program --huge-pages "$G/$program" || return 1
    done
    translated stride.heap --huge-pages $G/stride heap &&
    faults --huge-pages &&
    walked --huge-pages $G/stride && walked --huge-pages $G/stride heap
}
# fewer: the TLB misses of stride with --huge-pages are at most a tenth of
# those without, with the array in .bss and on the heap
fewer() {
    for place in bss heap; do
        arg=; [ $place = heap ] && arg=heap
        set -- $(tlb $G/stride $arg); without=${2:-0}
        set -- $(tlb --huge-pages $G/stride $arg); with=${2:-}
        [ -n "$with" ] && [ "$without" -gt 0 ] && [ $(( with * 10 )) -le "$without" ] && continue
        echo "$G/stride $arg: ${with:-no} TLB misses with --huge-pages, $without without;"
        echo "expected at most a tenth"
        return 1
    done
}

part 1 "pagetable.h, 10 points"
item 10 "unit: pt_index, pte_addr, pte_read, pte_write"     unit pagetable
needs 1

part 2 "mmu.c and vm_map, page tables and the TLB, 60 points"
item 20 "unit: mmu_translate, mmu_tlb_flush, mmu_tlb_invalidate"  unit mmu
item 10 "unit: vm_map"                                       unit vm
item  5 "programs: output and instruction counts unchanged"  programs
item  5 "translations: hits + misses, no page faults"        translations
item  5 "TLB: matmul has fewer than 32 misses"               small
item  5 "page faults: past the stack, store to a read-only page"  faults
item 10 "tinytf: random seed, output and translations"       tinytf

part 3 "huge pages in mmu.c and vm_map_huge, 30 points"
item 10 "unit: mmu_translate, mmu_tlb_invalidate with huge pages"  unit mmu-huge
item  5 "unit: vm_map_huge"                                  unit vm-huge
item 10 "huge-pages: output, instruction counts and translations unchanged"  huge_same
item  5 "huge-pages: stride has a tenth of the TLB misses"   fewer
finish
