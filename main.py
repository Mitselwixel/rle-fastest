import os
import sys

# Two-digit counts as bytes, built once; one-digit counts are appended as a
# raw byte and longer counts fall back to str().
_TWO = [str(i).encode() for i in range(100)]


def _plain(s, out):
    """Append the run-length encoding of s to bytearray out.

    A tight per-byte loop: for the run lengths these inputs mostly hold
    (one to a few letters) this beats groupby, finditer and re.sub, and it
    needs no imports beyond what the interpreter already loaded.
    """
    ap = out.append
    ex = out.extend
    two = _TWO
    prev = 0
    cnt = 0
    for c in s:
        if c == prev:
            cnt += 1
        else:
            if cnt:
                ap(prev)
                if cnt < 10:
                    ap(cnt + 48)
                elif cnt < 100:
                    ex(two[cnt])
                else:
                    ex(str(cnt).encode())
            prev = c
            cnt = 1
    if cnt:
        ap(prev)
        if cnt < 10:
            ap(cnt + 48)
        elif cnt < 100:
            ex(two[cnt])
        else:
            ex(str(cnt).encode())


def _count(out, c, cnt):
    out.append(c)
    if cnt < 10:
        out.append(cnt + 48)
    elif cnt < 100:
        out.extend(_TWO[cnt])
    else:
        out.extend(str(cnt).encode())


_CHUNKS = {}


def _run_end(s, pos, c):
    """End index of the run of byte c that covers pos, skipping in chunks."""
    end = pos
    for size in (4096, 1024, 256, 64, 16):
        chunk = _CHUNKS.get((c, size))
        if chunk is None:
            chunk = _CHUNKS[(c, size)] = bytes([c]) * size
        while s[end:end + size] == chunk:
            end += size
    n = len(s)
    while end < n and s[end] == c:
        end += 1
    return end


def _long_runs(s, out):
    """Encode when much of the line sits in very long runs.

    bytes.find locates every run of 32+ identical letters in C, one scan
    per letter; the short stretches between those runs go through the
    plain loop, so no byte of a long run is visited from Python.
    """
    intervals = []
    for c in range(97, 123):
        pat = bytes([c]) * 32
        pos = s.find(pat)
        while pos != -1:
            # find reports the first match at or after the search start,
            # and the search always resumes past a whole run, so pos is
            # exactly where this run begins.
            end = _run_end(s, pos + 32, c)
            intervals.append((pos, end, c))
            pos = s.find(pat, end)
    intervals.sort()
    at = 0
    for start, end, c in intervals:
        if start > at:
            _plain(s[at:start], out)
        _count(out, c, end - start)
        at = end
    if at < len(s):
        _plain(s[at:], out)


def _alternating(s):
    """Encode a line whose runs are (almost) all length one.

    Interleave every letter with '1' through slice assignment, then let
    one regex pass collapse the few longer runs that remain.
    """
    import re

    n = len(s)
    buf = bytearray(2 * n)
    buf[0::2] = s
    buf[1::2] = b"1" * n
    pat = re.compile(rb"(?P<x>[a-z])1(?:(?P=x)1)+")
    return pat.sub(
        lambda m: m.group(1) + str(len(m.group(0)) // 2).encode(),
        bytes(buf),
    )


def encode(s):
    n = len(s)
    if n == 0:
        return b""
    if n > 20000:
        # A very long first run: skip it in chunks, plain-loop the rest.
        if s[:4096] == bytes([s[0]]) * 4096:
            out = bytearray()
            end = _run_end(s, 4096, s[0])
            _count(out, s[0], end)
            if end < n:
                _plain(s[end:], out)
            return bytes(out)
        # No equal neighbours in the first 512 bytes: runs of length one
        # dominate, so the interleave path wins despite importing re.
        head = s[:512]
        x = int.from_bytes(head, "big")
        if b"\0" not in (x ^ (x >> 8)).to_bytes(512, "big"):
            return _alternating(s)
        # Sample every 1024th byte; enough confirmed long runs in the
        # sample means long runs hold a real share of the line.
        sample = s[::1024]
        need = max(3, len(sample) // 50)
        confirmed = 0
        chunks = {}
        for i in range(len(sample) - 1):
            if sample[i] == sample[i + 1]:
                pos = i * 1024
                c = s[pos]
                chunk = chunks.get(c)
                if chunk is None:
                    chunk = chunks[c] = bytes([c]) * 64
                if s[pos:pos + 64] == chunk:
                    confirmed += 1
                    if confirmed >= need:
                        out = bytearray()
                        _long_runs(s, out)
                        return bytes(out)
    out = bytearray()
    _plain(s, out)
    return bytes(out)


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    name = None
    try:
        for entry in os.listdir(in_dir):
            if entry.endswith(".in"):
                name = entry
                break
    except OSError:
        name = None
    if name is None:
        data = sys.stdin.buffer.read()
        sys.stdout.buffer.write(encode(data.rstrip(b"\r\n")) + b"\n")
        return
    with open(os.path.join(in_dir, name), "rb") as f:
        data = f.read()
    result = encode(data.rstrip(b"\r\n"))
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, name[:-3] + ".out"), "wb") as f:
        f.write(result + b"\n")


if __name__ == "__main__":
    main()
