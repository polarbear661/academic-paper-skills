#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Losslessly audit or standardize Office core author metadata (dc:creator & cp:lastModifiedBy)
across .docx, .xlsx, and .pptx files without altering any content, styles, or formatting.
"""
from __future__ import annotations

import argparse
import os
import sys
import tempfile
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

OFFICE_EXTS = {".docx", ".xlsx", ".pptx"}
NS = {
    "cp": "http://schemas.openxmlformats.org/package/2006/metadata/core-properties",
    "dc": "http://purl.org/dc/elements/1.1/",
    "dcterms": "http://purl.org/dc/terms/",
    "dcmitype": "http://purl.org/dc/dcmitype/",
    "xsi": "http://www.w3.org/2001/XMLSchema-instance",
}
for prefix, uri in NS.items():
    ET.register_namespace(prefix, uri)


def collect_targets(paths: list[Path], recursive: bool) -> list[Path]:
    files: list[Path] = []
    for p in paths:
        if p.is_file() and p.suffix.lower() in OFFICE_EXTS:
            files.append(p)
        elif p.is_dir():
            iterator = p.rglob("*") if recursive else p.glob("*")
            for item in sorted(iterator):
                if item.is_file() and item.suffix.lower() in OFFICE_EXTS and not item.name.startswith("~$"):
                    files.append(item)
    return sorted(set(files))


def read_ooxml_author(path: Path) -> tuple[str, str]:
    with zipfile.ZipFile(path, "r") as zin:
        if "docProps/core.xml" not in zin.namelist():
            return "(no core.xml)", "(no core.xml)"
        root = ET.fromstring(zin.read("docProps/core.xml"))
        c = root.findtext("dc:creator", default="", namespaces=NS)
        m = root.findtext("cp:lastModifiedBy", default="", namespaces=NS)
        return c, m


def patch_ooxml_author(path: Path, author: str) -> tuple[str, str]:
    old_creator = ""
    with zipfile.ZipFile(path, "r") as zin:
        if "docProps/core.xml" not in zin.namelist():
            return "(no core.xml)", author
        root = ET.fromstring(zin.read("docProps/core.xml"))
        el_c = root.find("dc:creator", NS)
        if el_c is not None:
            old_creator = el_c.text or ""
            el_c.text = author
        else:
            el_c = ET.SubElement(root, f"{{{NS['dc']}}}creator")
            el_c.text = author
        el_m = root.find("cp:lastModifiedBy", NS)
        if el_m is not None:
            el_m.text = author
        else:
            el_m = ET.SubElement(root, f"{{{NS['cp']}}}lastModifiedBy")
            el_m.text = author
        new_core = ET.tostring(root, encoding="utf-8", xml_declaration=True)

        fd, tmp_name = tempfile.mkstemp(suffix=path.suffix, dir=str(path.parent))
        os.close(fd)
        tmp_path = Path(tmp_name)
        with zipfile.ZipFile(tmp_path, "w", compression=zipfile.ZIP_DEFLATED) as zout:
            for item in zin.infolist():
                if item.filename == "docProps/core.xml":
                    zout.writestr(item, new_core)
                else:
                    zout.writestr(item, zin.read(item.filename))
    try:
        os.replace(tmp_path, path)
    finally:
        if tmp_path.exists():
            tmp_path.unlink()
    return old_creator, author


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit or standardize Office (.docx/.xlsx/.pptx) author metadata.")
    parser.add_argument("--paths", nargs="+", type=Path, required=True, help="Files or directories to scan.")
    parser.add_argument("--author", help="Target creator & lastModifiedBy value to write.")
    parser.add_argument("--check-only", action="store_true", help="Only inspect metadata without modifying files.")
    parser.add_argument("--recursive", action="store_true", help="Recursively scan subdirectories.")
    args = parser.parse_args()

    targets = collect_targets(args.paths, recursive=args.recursive)
    if not targets:
        print("No Office files found.")
        return 0

    if args.check_only or not args.author:
        print(f"Auditing Office metadata across {len(targets)} files:")
        for p in targets:
            c, m = read_ooxml_author(p)
            print(f"  {p.name:60s} | creator='{c}' | lastModifiedBy='{m}'")
        return 0

    print(f"Updating Office author metadata -> '{args.author}' across {len(targets)} files:")
    for p in targets:
        old_c, new_c = patch_ooxml_author(p, args.author)
        print(f"  {p.name:60s} | '{old_c}' -> '{new_c}'")

    failures = 0
    for p in targets:
        c, m = read_ooxml_author(p)
        if c != "(no core.xml)" and (c != args.author or m != args.author):
            print(f"  [FAIL] {p.name}: creator='{c}', lastModifiedBy='{m}'")
            failures += 1

    print(f"\nVERIFIED {len(targets)} files: failures={failures}")
    return 1 if failures > 0 else 0


if __name__ == "__main__":
    sys.exit(main())
