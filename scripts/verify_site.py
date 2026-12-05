#!/usr/bin/env python3
"""Perform deterministic checks on a generated deployment."""

from __future__ import annotations

import json
import pathlib
import sys


def fail(message: str) -> None:
    raise SystemExit(f"verification failed: {message}")


def main() -> int:
    root = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "dist")
    required = [
        root / "index.html",
        root / "read" / "index.html",
        root / "assets" / "app.js",
        root / "assets" / "reader.js",
        root / "assets" / "styles.css",
        root / "vendor" / "pdfjs" / "web" / "viewer.html",
        root / "catalog.json",
        root / ".nojekyll",
    ]
    missing = [str(path.relative_to(root)) for path in required if not path.exists()]
    if missing:
        fail(f"missing files: {', '.join(missing)}")

    catalog = json.loads((root / "catalog.json").read_text(encoding="utf-8"))
    if catalog.get("schemaVersion") != 1:
        fail("unsupported catalog schema")
    if len(catalog.get("works", [])) != 22:
        fail("expected exactly twenty-two available works")
    review_statuses = {work["id"]: work.get("reviewStatus") for work in catalog["works"]}
    expected_review_statuses = {
        "alford-greek-testament": "ready",
        "howson-companions-st-paul": "ready",
        "schaff-popular-commentary-new-testament": "ready",
        "conybeare-howson-life-epistles-st-paul": "ready",
        "neander-general-history-christian-religion": "ready",
        "wordsworth-church-history": "ready",
        "jfb-commentary-whole-bible": "ready",
        "wesley-explanatory-notes": "ready",
        "vincent-word-studies-new-testament": "ready",
        "keil-delitzsch-old-testament-commentary": "ready",
        "lange-commentary-holy-scriptures": "ready",
        "ramsay-st-paul-traveller": "ready",
        "augustine-on-the-trinity": "ready",
        "luther-commentary-galatians": "ready",
        "bruce-training-twelve": "ready",
        "eusebius-preparation-gospel": "ready",
        "gill-exposition-whole-bible": "ready",
        "barnes-notes-whole-bible": "ready",
        "mackintosh-notes-pentateuch": "ready",
        "scofield-reference-notes": "ready",
        "calvin-commentaries": "ready",
        "govett-revelation": "ready",
    }
    if review_statuses != expected_review_statuses:
        fail(f"unexpected review statuses: {review_statuses}")
    for work in catalog["works"]:
        if work["reviewStatus"] == "ready":
            if "reviewDiscussionUrl" not in work:
                fail(f"review discussion missing for {work['id']}")
            if not work["reviewDiscussionUrl"].startswith(
                "https://github.com/Church-Life-Apps/digitized-works/discussions/"
            ):
                fail(f"invalid review discussion URL for {work['id']}")
        elif "reviewDiscussionUrl" in work:
            fail(f"non-reviewable work has a review discussion: {work['id']}")
    planned_works = catalog.get("plannedWorks", [])
    if len(planned_works) != 0:
        fail(f"expected 0 upcoming works, found {len(planned_works)}")
    if len({work["id"] for work in planned_works}) != 0:
        fail("upcoming work IDs must be unique")
    skipped_works = catalog.get("skippedWorks", [])
    if len(skipped_works) < 7:
        fail(f"expected at least 7 skipped works, found {len(skipped_works)}")
    for work in skipped_works:
        if not work.get("skipReason") or not work.get("title"):
            fail(f"skipped work missing title or reason: {work.get('id')}")
    if {w["id"] for w in skipped_works} & {w["id"] for w in planned_works}:
        fail("a work is both planned and skipped")
    unreleased = [work for work in planned_works if work.get("projectStatus") == "in-progress"]
    if len(unreleased) > 1:
        fail(f"the serial queue works one book at a time, found {[work['id'] for work in unreleased]}")
    for work in planned_works:
        if work.get("projectStatus") not in (None, "in-progress"):
            fail(f"invalid projectStatus for {work['id']}")
    documents = [document for work in catalog["works"] for document in work["documents"]]
    if len(documents) != 163:
        fail("expected one hundred sixty-three available PDFs")
    alford_documents = next(
        work["documents"] for work in catalog["works"] if work["id"] == "alford-greek-testament"
    )
    alford_print_sizes = [
        document["asset"] for document in alford_documents if "print-ready" in document["asset"]
    ]
    if alford_print_sizes or len(alford_documents) != 4:
        fail(f"Alford should list only the four letter-size PDFs: {alford_documents}")
    for document in documents:
        path = root / document["pdf"]
        if not path.exists():
            fail(f"catalog PDF missing: {document['pdf']}")
        if path.stat().st_size != document["bytes"]:
            fail(f"catalog size mismatch: {document['pdf']}")
        if document["pages"] < 1 or len(document["sha256"]) != 64:
            fail(f"invalid verification metadata: {document['pdf']}")

    if "FRESHNESS_LIMIT_MS = 12 * 60 * 60 * 1000" not in (root / "assets" / "app.js").read_text():
        fail("home-page freshness guard missing")
    if "FRESHNESS_LIMIT_MS = 12 * 60 * 60 * 1000" not in (root / "assets" / "reader.js").read_text():
        fail("reader freshness guard missing")
    print(f"verified {len(catalog['works'])} works and {len(documents)} PDFs")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
