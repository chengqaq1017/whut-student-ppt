#!/usr/bin/env python3
"""Run lightweight structural checks on a student presentation PPTX."""

from __future__ import annotations

import argparse
import hashlib
import posixpath
import re
import struct
import sys
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

NS = {"a": "http://schemas.openxmlformats.org/drawingml/2006/main"}
P_NS = "http://schemas.openxmlformats.org/presentationml/2006/main"
OFFICE_REL_NS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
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


def png_dimensions(data: bytes) -> tuple[int, int]:
    """Read PNG dimensions without requiring an imaging dependency."""
    if (
        len(data) < 24
        or data[:8] != b"\x89PNG\r\n\x1a\n"
        or data[12:16] != b"IHDR"
    ):
        raise ValueError("brand image must be a valid PNG")
    return struct.unpack(">II", data[16:24])


def resolve_target(slide: str, target: str) -> str:
    """Resolve a slide relationship target to a path inside the PPTX package."""
    if target.startswith("/"):
        return posixpath.normpath(target).lstrip("/")
    return posixpath.normpath(posixpath.join(posixpath.dirname(slide), target))


def is_true(value: str | None) -> bool:
    return (value or "").lower() in {"1", "true", "yes", "on"}


def brand_pictures(
    slide_data: bytes,
    relationships: dict[str, str],
    media_hashes: dict[str, str],
    brand_hash: str,
    brand_ratio: float,
) -> list[tuple[tuple[int, int, int, int] | None, list[str]]]:
    """Return transform signatures and geometry issues for matching pictures."""
    root = ET.fromstring(slide_data)
    matches: list[tuple[tuple[int, int, int, int] | None, list[str]]] = []

    for picture in root.findall(f".//{{{P_NS}}}pic"):
        blip = picture.find(".//a:blip", NS)
        if blip is None:
            continue
        rel_id = blip.attrib.get(f"{{{OFFICE_REL_NS}}}embed")
        media_name = relationships.get(rel_id or "")
        if not media_name or media_hashes.get(media_name) != brand_hash:
            continue

        issues: list[str] = []
        src_rect = picture.find(".//a:srcRect", NS)
        if src_rect is not None and any(
            int(src_rect.attrib.get(side, "0")) != 0 for side in ("l", "t", "r", "b")
        ):
            issues.append("brand image is cropped")

        transform = picture.find(f"./{{{P_NS}}}spPr/a:xfrm", NS)
        signature: tuple[int, int, int, int] | None = None
        if transform is None:
            issues.append("brand image has no explicit position/size transform")
        else:
            if int(transform.attrib.get("rot", "0")) != 0:
                issues.append("brand image is rotated")
            if is_true(transform.attrib.get("flipH")) or is_true(
                transform.attrib.get("flipV")
            ):
                issues.append("brand image is flipped")
            offset = transform.find("a:off", NS)
            extent = transform.find("a:ext", NS)
            if offset is None or extent is None:
                issues.append("brand image position/size is incomplete")
            else:
                signature = (
                    int(offset.attrib["x"]),
                    int(offset.attrib["y"]),
                    int(extent.attrib["cx"]),
                    int(extent.attrib["cy"]),
                )
                display_ratio = signature[2] / signature[3]
                if abs(display_ratio - brand_ratio) / brand_ratio > 0.005:
                    issues.append(
                        "brand image aspect ratio differs from the source image"
                    )

        matches.append((signature, issues))

    return matches


def slide_size(data: bytes) -> tuple[int, int]:
    root = ET.fromstring(data)
    size = root.find(f"{{{P_NS}}}sldSz")
    if size is None:
        raise ValueError("presentation has no slide size")
    width = int(size.attrib["cx"])
    height = int(size.attrib["cy"])
    if width <= 0 or height <= 0:
        raise ValueError("presentation has an invalid slide size")
    return width, height


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("pptx", type=Path)
    parser.add_argument(
        "--brand-image",
        type=Path,
        help="Optional PNG that must appear once on every slide",
    )
    args = parser.parse_args()

    if not args.pptx.is_file():
        print(f"FAIL: file not found: {args.pptx}")
        return 2

    brand_hash: str | None = None
    brand_ratio: float | None = None
    if args.brand_image is not None:
        if not args.brand_image.is_file():
            print(f"FAIL: brand image not found: {args.brand_image}")
            return 2
        brand_data = args.brand_image.read_bytes()
        brand_hash = digest(brand_data)
        try:
            brand_width, brand_height = png_dimensions(brand_data)
        except ValueError as exc:
            print(f"FAIL: {exc}: {args.brand_image}")
            return 2
        brand_ratio = brand_width / brand_height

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
            if "ppt/presentation.xml" not in names:
                print("FAIL: presentation metadata is missing")
                return 2

            width, height = slide_size(deck.read("ppt/presentation.xml"))
            texts = [extract_text(deck.read(slide)) for slide in slides]
            failures: list[str] = []

            if brand_hash is not None and brand_ratio is not None:
                media_hashes = {
                    name: digest(deck.read(name))
                    for name in names
                    if name.startswith("ppt/media/")
                }
                expected_transform: tuple[int, int, int, int] | None = None
                expected_transform_slide: int | None = None
                for index, slide in enumerate(slides, start=1):
                    rels = slide.replace("slides/", "slides/_rels/") + ".rels"
                    relationships: dict[str, str] = {}
                    if rels in names:
                        rel_root = ET.fromstring(deck.read(rels))
                        relationships = {
                            rel.attrib.get("Id", ""): resolve_target(
                                slide, rel.attrib.get("Target", "")
                            )
                            for rel in rel_root.findall("r:Relationship", REL_NS)
                            if rel.attrib.get("Type", "").endswith("/image")
                        }
                    pictures = brand_pictures(
                        deck.read(slide),
                        relationships,
                        media_hashes,
                        brand_hash,
                        brand_ratio,
                    )
                    if not pictures:
                        failures.append(
                            f"slide {index}: specified brand image is not used"
                        )
                        continue
                    if len(pictures) > 1:
                        failures.append(
                            f"slide {index}: brand image is used more than once"
                        )

                    transform, issues = pictures[0]
                    failures.extend(f"slide {index}: {issue}" for issue in issues)
                    if transform is not None:
                        if expected_transform is None:
                            expected_transform = transform
                            expected_transform_slide = index
                        elif transform != expected_transform:
                            failures.append(
                                f"slide {index}: brand position/size differs from "
                                f"slide {expected_transform_slide}"
                            )

            opening_text = "".join(texts[: min(3, len(texts))])
            if not any(word in opening_text for word in SUMMARY_WORDS):
                failures.append(
                    "opening section lacks an obvious overview/background/goal signal"
                )
            if not any(word in "".join(texts[-2:]) for word in CLOSING_WORDS):
                failures.append(
                    "closing section lacks an obvious summary/action/thanks signal"
                )

    except (
        zipfile.BadZipFile,
        ET.ParseError,
        KeyError,
        ValueError,
        ZeroDivisionError,
    ) as exc:
        print(f"FAIL: invalid or unreadable PPTX: {exc}")
        return 2

    if failures:
        print("FAIL")
        for failure in failures:
            print(f"- {failure}")
        return 1

    ratio = width / height
    print(f"PASS: {len(slides)} slides; slide ratio {ratio:.3f}:1")
    if abs(ratio - (16 / 9)) > 0.01:
        print("NOTE: slide size is not 16:9; confirm that this is intentional")
    if args.brand_image is not None:
        print("PASS: the specified brand image is consistent across all slides")
    print("NOTE: render every slide to confirm layout, contrast, and readability")
    return 0


if __name__ == "__main__":
    sys.exit(main())
