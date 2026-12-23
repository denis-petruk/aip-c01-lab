import json
import struct
import zlib
from pathlib import Path

DATA = Path("data")


def red_png(path: Path, size: int = 200) -> None:
    def chunk(tag: bytes, body: bytes) -> bytes:
        return struct.pack(">I", len(body)) + tag + body + struct.pack(">I", zlib.crc32(tag + body))

    rows = (b"\x00" + b"\xc8\x1e\x1e" * size) * size
    header = struct.pack(">IIBBBBB", size, size, 8, 2, 0, 0, 0)
    path.write_bytes(
        b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) + chunk(b"IDAT", zlib.compress(rows)) + chunk(b"IEND", b"")
    )


TICKETS = [
    {"id": "T-01", "kind": "text", "created": "2026-12-20",
     "body": "I was charged twice for order 1182. Write to anna.k@example.com or call +1 416 555 0134."},
    {"id": "T-02", "kind": "text", "created": "2026-12-21", "body": "  \u00a0 \n\t  "},
    {"id": "T-03", "kind": "table", "created": "2026-12-21",
     "body": {"columns": ["order", "promised", "delivered"],
              "rows": [["1190", "2026-12-15", "2026-12-20"], ["1191", "2026-12-16", "not yet"]]}},
    {"id": "T-04", "kind": "chat", "created": "2026-12-22",
     "body": [{"speaker": "agent", "text": "Hi, how can I help?"},
              {"speaker": "customer", "text": "The app logs me out every minute."},
              {"speaker": "customer", "text": "I already reinstalled it."},
              {"speaker": "agent", "text": "Which phone do you use?"},
              {"speaker": "customer", "text": "Pixel 9. I need it for work today."}]},
    {"id": "T-05", "kind": "image", "created": "2026-12-22",
     "body": {"path": "data/screen.png", "caption": "The app opens and shows only this screen."}},
    {"id": "T-01", "kind": "text", "created": "2026-12-20", "body": "I was charged twice for order 1182."},
    {"id": "T-06", "kind": "text", "created": "2024-02-01", "body": "My parcel from January 2024 is late."},
    {"id": "T-07", "kind": "audio", "created": "2026-12-22", "body": "data/call.mp3"},
    {"id": "T-08", "kind": "text", "created": "2026-12-22",
     "body": "\uff30\uff41\uff59\uff4d\uff45\uff4e\uff54   page" + " \u200b" * 60 + "\n\n\n\n\n  is   blank\u0007" + "\u00a0" * 80
             + "after   I   press   \uff30\uff41\uff59."},
    {"id": "T-09", "kind": "text", "created": "2026-12-23", "body": "How do I change the delivery address for order 1201?"},
    {"id": "T-10", "kind": "image", "created": "2026-12-23",
     "body": {"path": "data/scan.tiff", "caption": "A scan of my receipt."}},
]

if __name__ == "__main__":
    DATA.mkdir(exist_ok=True)
    red_png(DATA / "screen.png")
    (DATA / "scan.tiff").write_bytes(b"II*\x00")
    with open(DATA / "tickets.jsonl", "w", encoding="utf-8") as f:
        for ticket in TICKETS:
            f.write(json.dumps(ticket) + "\n")
    print(f"wrote {len(TICKETS)} tickets to {DATA}/")