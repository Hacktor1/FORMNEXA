"""Bounded structural checks only. Never invoke an EDA tool, loader or device."""
import re


def valid_hex(data: bytes) -> bool:
    eof = content = False
    for line in data.splitlines():
        if eof or not re.fullmatch(rb":[0-9a-fA-F]{10,520}", line) or len(line) % 2 == 0:
            return False
        record = bytes.fromhex(line[1:].decode("ascii"))
        size, kind = record[0], record[3]
        if len(record) != size + 5 or sum(record) % 256:
            return False
        if kind == 0:
            if size == 0 or int.from_bytes(record[1:3], "big") + size > 65536:
                return False
            content = True
        elif record[1:3] != b"\x00\x00" or size != {1: 0, 2: 2, 3: 4, 4: 2, 5: 4}.get(kind):
            return False
        eof = kind == 1
    return eof and content


def valid_board(data: bytes, fmt: str = "kicad_pcb") -> bool:
    try:
        text = data.decode("utf-8-sig").strip()
    except UnicodeDecodeError:
        return False
    headers = {
        "kicad_pcb": r"^\(kicad_pcb\s+\(version\s+[0-9]{8}\)",
        "kicad_sch": r"^\(kicad_sch\s+\(version\s+[0-9]{8}\)",
        "kicad_mod": r'^\(footprint\s+"[^"\r\n]{1,200}"\s+\(version\s+[0-9]{8}\)',
    }
    if fmt not in headers or not re.match(headers[fmt], text):
        return False
    marker = {"kicad_pcb": "(layers", "kicad_sch": "(lib_symbols", "kicad_mod": "(layer"}[fmt]
    depth = 0
    quoted = escaped = section = False
    for i, char in enumerate(text):
        if ord(char) < 32 and char not in "\t\r\n":
            return False
        if escaped:
            escaped = False
        elif quoted and char == "\\":
            escaped = True
        elif char == '"':
            quoted = not quoted
        elif not quoted and char == "(":
            if depth == 1 and text.startswith(marker, i):
                end = i + len(marker)
                section |= end < len(text) and (text[end].isspace() or text[end] == ")")
            depth += 1
            if depth > 128:
                return False
        elif not quoted and char == ")":
            depth -= 1
            if depth <= 0 and i != len(text)-1:
                return False
    return depth == 0 and section and not quoted
