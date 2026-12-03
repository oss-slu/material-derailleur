#!/usr/bin/env python3
"""Combine the two editable JSON manuscripts and their brief cover notes."""

import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def read(name):
    return json.loads((HERE / name).read_text(encoding="utf-8"))


def main():
    product = read("product_manuscript.json")
    community = read("community_manuscript.json")
    cover = {
        "filename": "Strategy_Cover_Notes",
        "title": "Strategy Cover Notes",
        "subtitle": "Material Derailleur | BWorks",
        "date": "December 3, 2026",
        "author": "Prepared for Mathew Shereni • Open Source with SLU",
        "revision": "Version 1.0",
        "pages": [read("product_cover_note.json"), read("community_cover_note.json")],
    }
    combined = {"documents": [product, community, cover]}
    target = HERE / "manuscripts.json"
    target.write_text(json.dumps(combined, ensure_ascii=False, indent=4) + "\n", encoding="utf-8")
    print(f"Combined {len(combined['documents'])} documents: {target}")


if __name__ == "__main__":
    main()
