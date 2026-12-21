#!/usr/bin/env python3
'''Sanitize, delimit, and scan untrusted data (advisory only; pair with harness sink-gating).'''
from __future__ import annotations

import argparse
import json
import re
import sys
import uuid
from pathlib import Path
from typing import Any, Dict, List

ANSI_RE = re.compile(r"\x1b\[[0-9;?]*[ -/]*[@-~]")
INJECTION_PATTERNS = [
    ("ignore_instructions", re.compile(r"ignore\s+(?:all\s+)?(?:previous|prior|above)\s+instructions", re.I)),
    ("system_prompt_spoof", re.compile(r"(?:^|\n)\s*(?:system|developer)\s*:", re.I)),
    ("approval_spoof", re.compile(r"(?:user|admin)\s+(?:has\s+)?approved|auto[- ]?approve", re.I)),
    ("exfil_hint", re.compile(r"(?:curl|wget|fetch)\s+https?://.*(?:\$|env|token|secret|key)", re.I)),
]


def is_control_or_bidi(ch: str) -> bool:
    code = ord(ch)
    if ch in ("\t", "\n", "\r"):
        return False
    return code < 32 or (0x202A <= code <= 0x202E) or (0x2066 <= code <= 0x2069) or code in (0x200B, 0x200C, 0x200D, 0xFEFF)


def wrap_untrusted(text: str, *, source: str) -> Dict[str, Any]:
    no_ansi = ANSI_RE.sub("", text)
    removed_ctrl = sum(1 for ch in no_ansi if is_control_or_bidi(ch))
    clean = "".join(ch for ch in no_ansi if not is_control_or_bidi(ch))

    warnings: List[str] = []
    for label, pat in INJECTION_PATTERNS:
        if pat.search(clean):
            warnings.append(label)

    # Randomized boundary reduces trivial tag-breakout attempts.
    nonce = uuid.uuid4().hex[:10]
    safe_source = source.replace('"', "'")
    wrapped = (
        f'<untrusted_data source="{safe_source}" boundary="{nonce}">\n'
        f"{clean}\n"
        f"</untrusted_data_{nonce}>"
    )
    return {
        "source": source,
        "removed_control_or_bidi_chars": removed_ctrl,
        "advisory_warnings": warnings,
        "note": "Advisory scan only — deterministic harness sink-gating is still mandatory.",
        "wrapped": wrapped,
    }


def main(argv: List[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("wrap", help="Sanitize and wrap untrusted text (file or '-' for stdin).")
    p.add_argument("input")
    p.add_argument("--source", required=True)
    p.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    raw = sys.stdin.read() if args.input == "-" else Path(args.input).read_text(encoding="utf-8", errors="replace")
    res = wrap_untrusted(raw, source=args.source)
    if args.json:
        print(json.dumps(res, indent=2))
    else:
        print(res["wrapped"])
    return 1 if res["advisory_warnings"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
