#!/usr/bin/env python3
"""Matnni QEMU monitor 'sendkey' buyruqlariga aylantiradi (VM'ga klaviatura orqali yozish).
   python3 sendkeys.py "matn" [--enter] | docker exec -i deviceguard-win bash -c '...'"""
import sys

PLAIN = {" ": "spc", "-": "minus", "=": "equal", "[": "bracket_left", "]": "bracket_right",
         ";": "semicolon", "'": "apostrophe", "`": "grave_accent", "\\": "backslash", ",": "comma",
         ".": "dot", "/": "slash", "\n": "ret", "\t": "tab"}
SHIFT = {"!": "1", "@": "2", "#": "3", "$": "4", "%": "5", "^": "6", "&": "7", "*": "8", "(": "9",
         ")": "0", "_": "minus", "+": "equal", "{": "bracket_left", "}": "bracket_right",
         ":": "semicolon", '"': "apostrophe", "~": "grave_accent", "|": "backslash", "<": "comma",
         ">": "dot", "?": "slash"}


def key(ch: str) -> str:
    if ch.isalpha() and ch.isascii():
        return f"shift-{ch.lower()}" if ch.isupper() else ch
    if ch.isdigit():
        return ch
    if ch in PLAIN:
        return PLAIN[ch]
    if ch in SHIFT:
        return f"shift-{SHIFT[ch]}"
    raise ValueError(f"belgi qo'llab-quvvatlanmaydi: {ch!r}")


if __name__ == "__main__":
    for raw in sys.argv[1:]:
        if raw.startswith("@"):          # @meta_l-r kabi maxsus tugmalar
            print(f"sendkey {raw[1:]}")
            continue
        for ch in raw:
            print(f"sendkey {key(ch)}")
