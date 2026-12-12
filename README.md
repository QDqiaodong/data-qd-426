# Live instrument text gateway

`python3 -B transcode.py` starts a trusted loopback TCP gateway on port 7700. Each instrument sends ASCII lines ending in LF, at most 8192 bytes. Oversized frames close that channel. Each connection holds its own unfinished Unicode scalar. The shared policy starts at generation 0 in UTF-8.

- `FEED e282` submits hex bytes. Replies contain `OK`, the remaining byte count and zero or more generation/code-point pairs. Invalid data rejects the entire request and preserves prior input.
- `SWITCH 0 latin-1` changes the encoding only if the expected generation matches. Supported values are `utf-8`, `utf-16-le` and `latin-1`. A pending character retains its original policy. New characters use the policy sampled once for this feed.
- `END` checks for incomplete input without consuming it. Disconnecting clears the prefix.

Python 3.11 standard library. The synthetic demo splits a euro sign across a live switch, rejects an invalid continuation, then returns `OK 0 0/20AC 1/00E9` on the original channel.

```sh
python3 -B -m unittest -v
python3 -B demo.py
```
