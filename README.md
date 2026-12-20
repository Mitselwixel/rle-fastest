# Fastest Run-Length Encoder

[![make.fun · u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58](https://make.fun/badge/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58.svg)](https://make.fun/bounty/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58?utm_source=github&utm_medium=readme&utm_campaign=u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58)
[![rank](https://make.fun/badge/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58/Mitselwixel/rle-fastest/rank.svg)](https://make.fun/bounty/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58)
[![reward](https://make.fun/badge/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58/Mitselwixel/rle-fastest/reward.svg)](https://make.fun/bounty/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58?utm_source=github&utm_medium=readme&utm_campaign=u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58)

Entry for the make.fun bounty "Fastest Run-Length Encoder"
(https://make.fun/bounty/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58).

`main.py` (Python 3.13, standard library only) reads the single `.in` file
from `MAKEFUN_INPUT_DIR` (default `/input`), strips its line end, and writes
the run-length encoding of the lowercase line to the matching `.out` file in
`MAKEFUN_OUTPUT_DIR` (default `/output`): every maximal run of the same
letter becomes that letter followed by the run's decimal length, so `aaabbc`
becomes `a3b2c1`. With no input file present it falls back to stdin/stdout.

The encoder picks a strategy from a cheap look at the line, after local
benchmarks on synthetic lines shaped like the large tests (alternating
letters, random lines over 2/3/26 letters, short runs of 1-10, short runs
mixed with very long ones, one 900,000-letter run):

- Most lines: a tight per-byte loop appending to a bytearray, with one-digit
  counts appended as raw bytes and a prebuilt table for two-digit counts.
  This beat `itertools.groupby`, `re.finditer`, `re.sub` with a callback and
  a big-int run-boundary mask on every mixed case, and needs no imports.
- A first run of 4,096+ identical letters is skipped in C-level chunk
  comparisons, then the rest goes through the plain loop.
- No equal neighbours in the first 512 bytes (runs of length one dominate):
  letters are interleaved with `1` by slice assignment and one regex pass
  collapses any longer runs.
- Enough confirmed long runs in a stride-1024 sample: `bytes.find` locates
  every run of 32+ identical letters (one C scan per letter), chunk
  comparisons find each run's end, and only the short stretches between
  long runs go through the plain loop.

Correctness was checked against a naive reference encoder on the public
examples, empty/one-letter lines, runs of 10,000 and 900,000, and randomized
lines across all strategies above.
