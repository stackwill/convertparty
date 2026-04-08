from __future__ import annotations

from convertparty.vendor.qrcodegen import QrCode


def _padded_table(qr: QrCode, pad: int) -> list[list[bool]]:
    table = [list(row) for row in qr.modules]
    size = qr.size
    table = [[False] * size for _ in range(pad)] + table + [[False] * size for _ in range(pad)]
    return [[False] * pad + row + [False] * pad for row in table]


def _qr_to_text(qr: QrCode, zoom: int = 2, pad: int = 2) -> str:
    table = _padded_table(qr, pad)

    rows: list[str] = []
    if zoom == 1:
        if len(table) % 2:
            table.append([False] * len(table[0]))
        for y in range(0, len(table), 2):
            row = ""
            for x in range(len(table[y])):
                value = 2 if table[y][x] else 0
                value += 1 if table[y + 1][x] else 0
                row += " ▄▀█"[value]
            rows.append(row)
    else:
        for src_row in table:
            row = "".join("██" if cell else "  " for cell in src_row)
            rows.append(row)
    return "\n".join(rows)


def _qr_to_ansi(qr: QrCode, pad: int = 2) -> str:
    table = _padded_table(qr, pad)
    light = "\033[48;2;240;240;178m"
    dark = "\033[48;2;0;0;0m"
    reset = "\033[0m"
    rows: list[str] = []
    for src_row in table:
        parts: list[str] = []
        current = ""
        run = 0
        for cell in src_row:
            target = dark if cell else light
            if target == current:
                run += 1
                continue
            if current:
                parts.append(current + ("  " * run))
            current = target
            run = 1
        if current:
            parts.append(current + ("  " * run))
        rows.append("".join(parts) + reset)
    return "\n".join(rows)


def qr_text(url: str, *, ansi: bool = False) -> str:
    qr = QrCode.encode_binary(url.encode("utf-8"))
    if ansi:
        return _qr_to_ansi(qr, pad=2)
    return _qr_to_text(qr, zoom=2, pad=2)
