#!/usr/bin/env python3
"""Run lightweight structural checks on a WHUT student PPTX."""

from __future__ import annotations

import argparse
import hashlib
import posixpath
import re
import sys
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

NS = {"a": "http://schemas.openxmlformats.org/drawingml/2006/main"}
REL_NS = {"r": "http://schemas.openxmlformats.org/package/2006/relationships"}
SUMMARY_WORDS = ("背景", "目标", "核心", "总览", "目录", "概述")
CLOSING_WORDS = ("总结", "结论", "展望", "行动", "致谢", "答疑")


def slide_number(name: str) -> int:
    match = re.search(r"slide(\d+)\.xml$", name)
    return int(match.group(1)) if match else 0


def extract_text(data: bytes) -> str:
    root = ET.fromstring(data)
    return "".join(node.text or "" for node in root.findall(".//a:t", NS))


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("pptx", type=Path)
    parser.add_argument(
        "--brand-image",
        type=Path,
        default=Path(__file__).resolve().parents[1] / "assets" / "whut-lockup.png",
        help="Exact WHUT logo-and-name image expected on every slide",
    )
    args = parser.parse_args()

    if not args.pptx.is_file():
        print(f"FAIL: file not found: {args.pptx}")
        return 2
    if not args.brand_image.is_file():
        print(f"FAIL: brand image not found: {args.brand_image}")
        return 2

    brand_hash = digest(args.brand_image.read_bytes())

    try:
        with zipfile.ZipFile(args.pptx) as deck:
            names = deck.namelist()
            slides = sorted(
                (n for n in names if re.fullmatch(r"ppt/slides/slide\d+\.xml", n)),
                key=slide_number,
            )
            if not slides:
                print("FAIL: no slides found")
                return 2

            texts = [extract_text(deck.read(slide)) for slide in slides]
            media_hashes = {
                name: digest(deck.read(name))
                for name in names
                if name.startswith("ppt/media/")
            }
            failures: list[str] = []
            for index, slide in enumerate(slides, start=1):
                rels = slide.replace("slides/", "slides/_rels/") + ".rels"
                if rels not in names:
                    failures.append(f"slide {index}: missing relationships; brand not embedded")
                    continue
                rel_root = ET.fromstring(deck.read(rels))
                targets = [
                    rel.attrib.get("Target", "")
                    for rel in rel_root.findall("r:Relationship", REL_NS)
                    if rel.attrib.get("Type", "").endswith("/image")
                ]
                linked_media = {
                    posixpath.normpath(
                        target
                        if target.startswith("/")
                        else posixpath.join(posixpath.dirname(slide), target)
                    ).lstrip("/")
                    for target in targets
                }
                if not any(media_hashes.get(name) == brand_hash for name in linked_media):
                    failures.append(
                        f"slide {index}: missing exact assets/whut-lockup.png brand image"
                    )

            if not any(word in texts[min(1, len(texts) - 1)] for word in SUMMARY_WORDS):
                failures.append("opening section lacks an obvious overview/background/goal signal")
            if not any(word in "".join(texts[-2:]) for word in CLOSING_WORDS):
                failures.append("closing section lacks an obvious summary/action/thanks signal")

    except (zipfile.BadZipFile, ET.ParseError, KeyError) as exc:
        print(f"FAIL: invalid or unreadable PPTX: {exc}")
        return 2

    if failures:
        print("FAIL")
        for failure in failures:
            print(f"- {failure}")
        return 1

    print(f"PASS: all {len(slides)} slides contain the exact WHUT logo-and-name image")
    print("NOTE: visually confirm that the lockup is clear, proportional, and on a dark field")
    return 0


if __name__ == "__main__":
    sys.exit(main())
