from __future__ import annotations

from convertparty.vendor.qrcodegen import QrCode


def _qr_to_text(qr: QrCode, zoom: int = 2, pad: int = 2) -> str:
    table = qr.modules
    size = qr.size
    table = [[False] * size] * pad + table + [[False] * size] * pad
    table = [[False] * pad + row + [False] * pad for row in table]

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


def qr_text(url: str) -> str:
    qr = QrCode.encode_binary(url.encode("utf-8"))
    return _qr_to_text(qr, zoom=2, pad=2)
