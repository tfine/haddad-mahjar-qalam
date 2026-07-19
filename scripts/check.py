#!/usr/bin/env python3
"""Structural, link, EPUB, footnote, and reproducibility checks."""

from __future__ import annotations

import hashlib
import json
import re
import subprocess
import sys
import zipfile
from html.parser import HTMLParser
from pathlib import Path
from xml.etree import ElementTree as ET


ROOT = Path(__file__).resolve().parents[1]
CONTENT = ROOT / "content"
DIST = ROOT / "dist"
NOTE_RE = re.compile(r"\[\[FN:([^\]]+)\]\]")


class SiteParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.ids: list[str] = []
        self.hrefs: list[str] = []
        self.book_sections = 0
        self.note_refs = 0
        self.notes = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attributes = dict(attrs)
        if attributes.get("id"):
            self.ids.append(attributes["id"] or "")
        if tag == "a" and attributes.get("href"):
            self.hrefs.append(attributes["href"] or "")
        classes = set((attributes.get("class") or "").split())
        if tag == "section" and "book-section" in classes:
            self.book_sections += 1
        if tag == "sup" and (attributes.get("id") or "").startswith("ref-book-"):
            self.note_refs += 1
        if tag == "li" and (attributes.get("id") or "").startswith("note-book-"):
            self.notes += 1


def require(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check_sources() -> tuple[list[Path], dict[str, str]]:
    documents = sorted(CONTENT.glob("[0-9][0-9]_*.md"))
    require(len(documents) == 35, f"expected 35 canonical text sections, found {len(documents)}")
    combined = "\n".join(path.read_text(encoding="utf-8") for path in documents)
    stories = [int(value) for value in re.findall(r"^# (\d+)\. ", combined, re.MULTILINE)]
    require(stories == list(range(1, 33)), "story headings are not exactly 1 through 32")
    markers = NOTE_RE.findall(combined)
    require(len(markers) == 118, f"expected 118 footnote markers, found {len(markers)}")
    require(len(set(markers)) == 118, "footnote markers must be unique")
    notes = json.loads((CONTENT / "notes.json").read_text(encoding="utf-8"))
    require(set(markers) == set(notes), "footnote markers and definitions differ")
    campaign = json.loads((CONTENT / "campaign.json").read_text(encoding="utf-8"))
    require(len(campaign["demands"]) == 2, "campaign must retain exactly two demands")
    require("AI-assisted" in campaign["translation_notice"], "translation notice must disclose AI assistance")
    require(not re.search(r"\b(TODO|PLACEHOLDER|TBD)\b", combined, re.IGNORECASE), "placeholder text remains in source")
    return documents, notes


def check_site() -> None:
    site_path = DIST / "index.html"
    single_path = DIST / "hikayat-al-mahjar-single-page.html"
    require(site_path.exists() and single_path.exists(), "HTML outputs are missing")
    site = site_path.read_text(encoding="utf-8")
    single = single_path.read_text(encoding="utf-8")
    require(site != single, "single-page book must not duplicate the campaign page")
    require("[[FN:" not in site, "unresolved note marker in HTML")
    require("AI-assisted working translation" in site, "AI translation disclosure missing from HTML")
    require("A neutral academic committee for the sign." in site, "first demand missing")
    require("Add Haddad to the central sculpture." in site, "second demand missing")
    require("name in English and Arabic" in site, "bilingual Haddad inscription is not requested")
    require("need not correspond one-for-one" in site, "central roster is still presumed to match bench quotations")
    require("ample space for additional names" in site, "available sculpture space is not addressed")
    require("three other Pen League members" in site, "additional Pen League members are not considered")
    require("A widely reproduced 1920 Pen League group photograph" not in site, "photograph remains central to the campaign argument")
    require(site.count("Read the Arabic original") >= 2, "Arabic original is not linked from the reading surfaces")
    require("https://www.hindawi.org/books/97517380/" in site, "Arabic source-edition URL missing")
    require("https://github.com/tfine/haddad-mahjar-qalam" in site, "open-edition repository URL missing")
    require("media/abd-al-masih-haddad.jpg" in site, "Haddad portrait is missing near the campaign opening")
    require("media/al-qalam-revised-sign.webp" in site, "revised-sign image is missing near the campaign opening")
    require("The sign’s wording makes Haddad’s omission conspicuous." in site, "sign-slight analysis is missing")
    require("can read as a slight to Haddad’s foundational role" in site, "sign-slight interpretation is missing")
    require("assigns them to Lebanon or Syria" in site, "revised sign’s national classifications are not explained")
    require("compounds rather than resolves the problem" in site, "relationship between the sign change and Haddad’s omission is missing")
    require("independently administered" in site, "committee independence is not explicit")
    require("committee delivers its recommendations to NYC Parks" in site, "NYC Parks is not designated to receive the committee recommendations")
    require("consult the Washington Street Historical Society and Community Board 1" in site, "WSHS and Community Board 1 are not included through consultation")
    require("with copies to" not in site, "WSHS is still treated as a copied recipient")
    require("Department of Cultural Affairs" not in site, "Cultural Affairs is incorrectly assigned a role in the sign review")
    require("Please convene a neutral academic committee" not in site, "the Society is still presumed to administer the committee")
    require("should not be presumed to administer or control" not in site, "campaign unnecessarily excludes the Society from committee administration")
    require("names to add" not in site, "family-identification wording is inaccurately used as monument evidence")
    require("https://alqalamjourney.org/en/about_wshs" not in site, "unrelated family-identification page remains linked")
    require("https://alqalamjourney.org/en/send_in" not in site, "unrelated family-story form remains linked")
    require("mailto:wshsnyc@gmail.com" not in site, "WSHS email solicitation remains")
    require("submit it through the Society’s form" not in site, "stories form is still presented as the campaign delivery channel")
    require("Open the Society’s submission page" not in site, "stories form remains the campaign action button")
    require("delivery channel" not in site, "redundant form-delivery explanation remains")
    require("Poets in the Park" not in site, "disallowed Al Qalam subtitle remains in campaign copy")
    require("Send the request to the Washington Street Historical Society." not in site, "email-request section remains")
    require("Copy this request" not in site, "prewritten-request instruction remains")
    require("To the Washington Street Historical Society: I support" not in site, "prewritten request remains")
    require("Send the request to Al Qalam." not in site, "artwork must not be treated as the campaign addressee")
    parser = SiteParser()
    parser.feed(site)
    require(len(parser.ids) == len(set(parser.ids)), "duplicate HTML ids found")
    require(parser.book_sections == 35, f"expected 35 book sections, found {parser.book_sections}")
    require(parser.note_refs == 118 and parser.notes == 118, "HTML footnote/reference count must be 118")
    ids = set(parser.ids)
    for href in parser.hrefs:
        if href.startswith("#"):
            if href != "#":
                require(href[1:] in ids, f"broken fragment link: {href}")
        elif not re.match(r"^(https?:|mailto:)", href):
            target = (DIST / href).resolve()
            require(target.is_relative_to(DIST.resolve()), f"local link escapes dist: {href}")
            require(target.exists(), f"broken local link: {href}")

    require("[[FN:" not in single, "unresolved note marker in single-page book")
    require("AI-assisted working translation" in single, "AI translation disclosure missing from single-page book")
    require("Complete English working edition" in single, "single-page book lacks its edition identity")
    require("https://www.hindawi.org/books/97517380/" in single, "Arabic source-edition URL missing from single-page book")
    require("https://github.com/tfine/haddad-mahjar-qalam" in single, "repository URL missing from single-page book")
    require("A neutral academic committee for the sign." not in single, "campaign demand remains in single-page book")
    require("Add Haddad to the central sculpture." not in single, "monument demand remains in single-page book")
    require("The sign’s wording makes Haddad’s omission conspicuous." not in single, "sign argument remains in single-page book")
    require("Send the request to the Washington Street Historical Society." not in single, "campaign action remains in single-page book")
    require("media/abd-al-masih-haddad.jpg" not in single, "campaign portrait remains in single-page book")
    require("media/al-qalam-revised-sign.webp" not in single, "campaign sign image remains in single-page book")
    single_parser = SiteParser()
    single_parser.feed(single)
    require(len(single_parser.ids) == len(set(single_parser.ids)), "duplicate ids found in single-page book")
    require(single_parser.book_sections == 35, f"expected 35 single-page book sections, found {single_parser.book_sections}")
    require(single_parser.note_refs == 118 and single_parser.notes == 118, "single-page book footnote/reference count must be 118")
    single_ids = set(single_parser.ids)
    for href in single_parser.hrefs:
        if href.startswith("#"):
            if href != "#":
                require(href[1:] in single_ids, f"broken single-page fragment link: {href}")
        elif not re.match(r"^(https?:|mailto:)", href):
            target = (DIST / href).resolve()
            require(target.is_relative_to(DIST.resolve()), f"single-page local link escapes dist: {href}")
            require(target.exists(), f"broken single-page local link: {href}")


def check_txt(documents: list[Path]) -> None:
    complete = DIST / "txt" / "tales-of-the-mahjar-complete.txt"
    require(complete.exists(), "complete TXT is missing")
    text = complete.read_text(encoding="utf-8")
    require("Preface" in text and "32. By the Sweat of Your Brow" in text, "complete TXT lacks expected endpoints")
    require("[[FN:" not in text, "unresolved note marker in TXT")
    chapter_files = [path for path in (DIST / "txt").glob("*.txt") if path.name != complete.name]
    require(len(chapter_files) == len(documents), "per-section TXT count is wrong")
    with zipfile.ZipFile(DIST / "tales-of-the-mahjar-txt.zip") as archive:
        require(len(archive.namelist()) == 36, "TXT archive should contain 35 sections plus complete text")
        require(archive.testzip() is None, "TXT archive CRC failure")


def check_epub() -> None:
    path = DIST / "tales-of-the-mahjar.epub"
    require(path.exists(), "EPUB is missing")
    with zipfile.ZipFile(path) as archive:
        require(archive.namelist()[0] == "mimetype", "EPUB mimetype must be first")
        require(archive.getinfo("mimetype").compress_type == zipfile.ZIP_STORED, "EPUB mimetype must be uncompressed")
        require(archive.read("mimetype") == b"application/epub+zip", "EPUB mimetype value is wrong")
        require(archive.testzip() is None, "EPUB CRC failure")
        required = {"META-INF/container.xml", "OEBPS/content.opf", "OEBPS/nav.xhtml", "OEBPS/styles.css"}
        require(required.issubset(archive.namelist()), "EPUB structural files are missing")
        xhtml_names = sorted(name for name in archive.namelist() if re.fullmatch(r"OEBPS/chapter-\d+\.xhtml", name))
        require(len(xhtml_names) == 35, f"expected 35 EPUB chapters, found {len(xhtml_names)}")
        ET.fromstring(archive.read("META-INF/container.xml"))
        ET.fromstring(archive.read("OEBPS/content.opf"))
        ET.fromstring(archive.read("OEBPS/nav.xhtml"))
        note_count = 0
        reference_count = 0
        for name in xhtml_names:
            content = archive.read(name)
            require(b"[[FN:" not in content, f"unresolved marker in {name}")
            ET.fromstring(content)
            note_count += content.count(b'epub:type="footnote"')
            reference_count += content.count(b'epub:type="noteref"')
        require(note_count == 118 and reference_count == 118, "EPUB footnote/reference count must be 118")


def check_documents() -> None:
    for name in ("Al_Qalam_Sign_CB1_Presentation_Todd_Fine.pptx", "Al_Qalam_Sign_Text_Diff_CB1.pdf"):
        source = ROOT / "documents" / name
        output = DIST / "downloads" / name
        require(source.exists() and output.exists(), f"campaign document missing: {name}")
        require(sha(source) == sha(output), f"campaign document changed during copy: {name}")


def check_media() -> None:
    for name in ("abd-al-masih-haddad.jpg", "al-qalam-revised-sign.webp"):
        source = ROOT / "assets" / "images" / name
        output = DIST / "media" / name
        require(source.exists() and output.exists(), f"campaign image missing: {name}")
        require(sha(source) == sha(output), f"campaign image changed during copy: {name}")


def check_embed() -> None:
    fragment = DIST / "embed" / "book.html"
    toc_path = DIST / "embed" / "toc.json"
    require(fragment.exists() and toc_path.exists(), "embeddable reader files are missing")
    content = fragment.read_text(encoding="utf-8")
    require(content.count('class="book-section"') == 35, "embedded reader must contain 35 sections")
    require(content.count('class="note-back"') == 118, "embedded reader must contain 118 note backlinks")
    require("[[FN:" not in content, "unresolved note marker in embedded reader")
    toc = json.loads(toc_path.read_text(encoding="utf-8"))
    require(len(toc) == 35, "embedded reader TOC must contain 35 sections")
    require(toc[2]["title"] == "1. The Autocrat", "embedded reader TOC numbering is wrong")


def check_reproducibility() -> None:
    names = [
        "index.html",
        "hikayat-al-mahjar-single-page.html",
        "tales-of-the-mahjar.epub",
        "tales-of-the-mahjar-txt.zip",
        "manifest.json",
        "SHA256SUMS.txt",
    ]
    before = {name: sha(DIST / name) for name in names}
    subprocess.run([sys.executable, str(ROOT / "scripts" / "build.py")], check=True, cwd=ROOT, capture_output=True, text=True)
    after = {name: sha(DIST / name) for name in names}
    require(before == after, "build is not byte-for-byte reproducible")


def main() -> None:
    documents, _notes = check_sources()
    check_site()
    check_txt(documents)
    check_epub()
    check_documents()
    check_media()
    check_embed()
    check_reproducibility()
    print("PASS: sources, demands, disclosure, media, HTML, links, TXT, EPUB, documents, and reproducibility")


if __name__ == "__main__":
    main()
