#!/usr/bin/env python3
"""Build deterministic HTML, TXT, and EPUB editions from canonical Markdown."""

from __future__ import annotations

import argparse
import hashlib
import html
import json
import re
import shutil
import zipfile
from dataclasses import dataclass
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
CONTENT = ROOT / "content"
ASSETS = ROOT / "assets"
IMAGES = ASSETS / "images"
DOCUMENTS = ROOT / "documents"
DIST = ROOT / "dist"
TXT_DIR = DIST / "txt"
DOWNLOADS = DIST / "downloads"
EMBED_DIR = DIST / "embed"
MEDIA_DIR = DIST / "media"
NOTE_RE = re.compile(r"\[\[FN:([^\]]+)\]\]")
ITALIC_RE = re.compile(r"\*([^*\n]+)\*")
DOC_RE = re.compile(r"\d{2}_.+\.md$")
ZIP_TIME = (2026, 7, 18, 0, 0, 0)


@dataclass(frozen=True)
class Document:
    path: Path
    stem: str
    anchor: str
    title: str
    source: str
    note_keys: tuple[str, ...]


def slugify(value: str) -> str:
    value = value.lower().replace("ʿ", "").replace("ʾ", "")
    value = re.sub(r"[^a-z0-9]+", "-", value)
    return value.strip("-") or "section"


def title_from_markdown(source: str, fallback: str) -> str:
    match = re.search(r"^#\s+(.+)$", source, re.MULTILINE)
    return match.group(1).strip() if match else fallback


def load_documents() -> list[Document]:
    paths = sorted(path for path in CONTENT.glob("*.md") if DOC_RE.fullmatch(path.name))
    documents: list[Document] = []
    for path in paths:
        source = path.read_text(encoding="utf-8").strip()
        stem = re.sub(r"^\d{2}_", "", path.stem)
        title = title_from_markdown(source, stem.replace("_", " ").title())
        documents.append(
            Document(
                path=path,
                stem=stem,
                anchor="book-" + slugify(stem),
                title=title,
                source=source,
                note_keys=tuple(NOTE_RE.findall(source)),
            )
        )
    return documents


def assign_note_numbers(documents: list[Document]) -> dict[str, int]:
    ordered: dict[str, int] = {}
    for document in documents:
        for key in document.note_keys:
            if key not in ordered:
                ordered[key] = len(ordered) + 1
    return ordered


def render_text_fragment(value: str) -> str:
    escaped = html.escape(value, quote=False)
    return ITALIC_RE.sub(r"<em>\1</em>", escaped)


def render_inline(value: str, numbers: dict[str, int], doc_anchor: str, epub: bool = False) -> str:
    parts: list[str] = []
    cursor = 0
    for match in NOTE_RE.finditer(value):
        parts.append(render_text_fragment(value[cursor:match.start()]))
        key = match.group(1)
        number = numbers[key]
        reference_id = f"ref-{doc_anchor}-{number}"
        note_id = f"note-{doc_anchor}-{number}"
        epub_type = ' epub:type="noteref"' if epub else ""
        parts.append(
            f'<sup id="{reference_id}"><a href="#{note_id}"{epub_type} '
            f'aria-label="Footnote {number}">{number}</a></sup>'
        )
        cursor = match.end()
    parts.append(render_text_fragment(value[cursor:]))
    return "".join(parts)


def markdown_body(document: Document, numbers: dict[str, int], notes: dict[str, str], epub: bool = False) -> str:
    blocks = re.split(r"\n\s*\n", document.source)
    rendered: list[str] = []
    for block in blocks:
        lines = block.splitlines()
        if len(lines) == 1:
            heading = re.match(r"^(#{1,3})\s+(.+)$", lines[0])
            if heading:
                level = len(heading.group(1))
                rendered.append(f"<h{level}>{render_inline(heading.group(2), numbers, document.anchor, epub)}</h{level}>")
                continue
        body = "<br />\n".join(render_inline(line, numbers, document.anchor, epub) for line in lines)
        rendered.append(f"<p>{body}</p>")

    if document.note_keys:
        note_items: list[str] = []
        seen: set[str] = set()
        for key in document.note_keys:
            if key in seen:
                continue
            seen.add(key)
            number = numbers[key]
            note_id = f"note-{document.anchor}-{number}"
            reference_id = f"ref-{document.anchor}-{number}"
            epub_type = ' epub:type="footnote"' if epub else ""
            note_items.append(
                f'<li id="{note_id}" value="{number}"{epub_type}>'
                f'{render_text_fragment(notes[key])} '
                f'<a class="note-back" href="#{reference_id}" aria-label="Back to reference {number}">↩</a></li>'
            )
        rendered.append('<aside class="section-notes" aria-label="Notes"><h2>Notes</h2><ol>' + "".join(note_items) + "</ol></aside>")
    return "\n".join(rendered)


def section_html(document: Document, numbers: dict[str, int], notes: dict[str, str]) -> str:
    return (
        f'<section class="book-section" id="{document.anchor}" data-title="{html.escape(document.title, quote=True)}">\n'
        f'{markdown_body(document, numbers, notes)}\n</section>'
    )


def external_attrs(url: str) -> str:
    return ' target="_blank" rel="noopener noreferrer"' if url.startswith("http") else ""


def build_site(campaign: dict, documents: list[Document], numbers: dict[str, int], notes: dict[str, str]) -> str:
    css = (ASSETS / "site.css").read_text(encoding="utf-8")
    javascript = (ASSETS / "site.js").read_text(encoding="utf-8")
    demands = "\n".join(
        f'''<article class="demand">
          <div class="demand-number">{html.escape(item["number"])}</div>
          <h3>{html.escape(item["title"])}</h3>
          <p>{html.escape(item["text"])}</p>
        </article>'''
        for item in campaign["demands"]
    )
    process = "\n".join(
        f'''<article class="process-step">
          <div class="index">{index:02d}</div>
          <h3>{html.escape(item["title"])}</h3>
          <p>{html.escape(item["text"])}</p>
        </article>'''
        for index, item in enumerate(campaign["committee_standard"], 1)
    )
    evidence = "\n".join(
        f'''<article class="evidence-item">
          <div class="evidence-number">{html.escape(item["number"])}</div>
          <div class="evidence-label">{html.escape(item["label"])}</div>
          <p>{html.escape(item["text"])}</p>
          <a href="{html.escape(item["url"], quote=True)}"{external_attrs(item["url"])}>{html.escape(item["link_label"])}</a>
        </article>'''
        for item in campaign["evidence"]
    )
    toc = "\n".join(
        f'<li><a href="#{document.anchor}">{html.escape(document.title)}</a></li>'
        for document in documents
    )
    book = "\n".join(section_html(document, numbers, notes) for document in documents)
    facts = "".join(f"<span>{html.escape(fact)}</span>" for fact in campaign["hero"]["facts"])
    h = campaign["hero"]
    avail = campaign["availability_case"]
    visual = campaign["visual_record"]
    links = campaign["links"]
    first_title = html.escape(documents[0].title)

    return f'''<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <meta name="color-scheme" content="light" />
  <meta name="description" content="A campaign to add Abd al-Masih Haddad to Al Qalam, with a complete AI-assisted English translation of Tales of the Mahjar." />
  <link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'%3E%3Crect width='64' height='64' fill='%2311110f'/%3E%3Ctext x='32' y='45' text-anchor='middle' font-size='42' fill='white'%3EQ%3C/text%3E%3C/svg%3E" />
  <title>{html.escape(campaign["site_title"])}</title>
  <style>\n{css}\n</style>
</head>
<body>
  <a class="skip-link" href="#main">Skip to main content</a>
  <header class="site-header">
    <a class="brand" href="#top" aria-label="Washington Street Advocacy Group Qalam campaign">▐ WSAG <span>/ QALAM</span> ▌</a>
    <button class="menu-button" type="button" data-menu-button aria-expanded="false" aria-controls="site-navigation">Menu</button>
    <nav class="site-nav" id="site-navigation" data-navigation data-open="false" aria-label="Primary navigation">
      <a href="#campaign">The campaign</a>
      <a href="#evidence">Evidence</a>
      <a href="#downloads">Download</a>
      <a href="#read">Read</a>
    </nav>
  </header>

  <main id="main">
    <section class="hero" id="top">
      <div class="wrap hero-grid">
        <div>
          <p class="eyebrow">Al Qalam · Public history campaign</p>
          <h1 class="display">{html.escape(h["headline"])}</h1>
        </div>
        <div>
          <p class="hero-dek">{html.escape(h["dek"])}</p>
          <div class="hero-actions">
            <a class="button" href="#campaign">See the two demands</a>
            <a class="button button--quiet" href="#read">Read the book</a>
            <a class="button button--quiet" href="{html.escape(links["source"], quote=True)}" target="_blank" rel="noopener noreferrer">Read the Arabic original</a>
          </div>
        </div>
      </div>
      <div class="wrap hero-facts">{facts}</div>
    </section>

    <section class="visual-record" aria-labelledby="visual-record-title">
      <div class="wrap visual-grid">
        <figure class="media-figure media-figure--portrait">
          <a href="{html.escape(visual["portrait_source"], quote=True)}" target="_blank" rel="noopener noreferrer"><img src="media/abd-al-masih-haddad.jpg" width="166" height="222" alt="Portrait of ʿAbd al-Masīḥ Ḥaddād in a suit and tie" loading="eager" decoding="async" /></a>
          <figcaption>{html.escape(visual["portrait_caption"])} <a href="{html.escape(visual["portrait_source"], quote=True)}" target="_blank" rel="noopener noreferrer">Source.</a></figcaption>
        </figure>
        <div class="visual-copy">
          <p class="eyebrow">What the sign implies</p>
          <h2 class="section-title" id="visual-record-title">{html.escape(visual["title"])}</h2>
          <p>{html.escape(visual["roster_text"])}</p>
          <p>{html.escape(visual["formation_text"])}</p>
          <p class="source-note"><a href="downloads/Al_Qalam_Sign_Text_Diff_CB1.pdf">Read the complete original-and-revised sign comparison.</a></p>
        </div>
        <figure class="media-figure media-figure--sign">
          <a href="downloads/Al_Qalam_Sign_Text_Diff_CB1.pdf"><img src="media/al-qalam-revised-sign.webp" width="1170" height="1765" alt="The revised Al Qalam historical sign at Elizabeth H. Berger Plaza" loading="eager" decoding="async" /></a>
          <figcaption>{html.escape(visual["sign_caption"])}</figcaption>
        </figure>
      </div>
    </section>

    <section class="section" id="campaign">
      <div class="wrap">
        <div class="section-head">
          <div><p class="eyebrow">The campaign</p><h2 class="section-title">Two demands. One accurate public record.</h2></div>
          <p class="section-intro">Al Qalam should tell the history of New York’s first Arabic-speaking literary community through a transparent scholarly process—and represent a writer central to that history.</p>
        </div>
        <div class="demands">{demands}</div>
        <div class="section-head" style="margin: clamp(4rem,8vw,8rem) 0 0">
          <div><p class="eyebrow">Why the translation matters</p><h2 class="section-title">{html.escape(avail["title"])}</h2></div>
          <div><p class="section-intro">{html.escape(avail["text"])}</p><p class="source-note">{html.escape(campaign["translation_notice"])}</p></div>
        </div>
      </div>
    </section>

    <section class="section process" id="process">
      <div class="wrap">
        <div class="section-head">
          <div><p class="eyebrow">A standard for review</p><h2 class="section-title">Neutrality must be designed into the process.</h2></div>
          <p class="section-intro">The Community Board 1 briefing proposes a practical path: no single government, institution, or constituency should control the historical wording.</p>
        </div>
        <div class="process-grid">{process}</div>
      </div>
    </section>

    <section class="section" id="action">
      <div class="wrap action-grid">
        <div>
          <p class="eyebrow">Add your voice</p>
          <h2 class="section-title">Send the request to the Washington Street Historical Society.</h2>
          <p>Copy this request, edit it in your own voice, and email it to the Society through its general contact address.</p>
        </div>
        <div>
          <blockquote class="request-text" data-request-text>{html.escape(campaign["submission_request"])}</blockquote>
          <div class="action-buttons">
            <button class="button" type="button" data-copy-request>Copy the request</button>
            <a class="button button--quiet" href="{html.escape(links["wshs_contact"], quote=True)}">Email the Society</a>
          </div>
          <p class="copy-status" data-copy-status aria-live="polite"></p>
        </div>
      </div>
    </section>

    <section class="section" id="evidence">
      <div class="wrap">
        <div class="section-head">
          <div><p class="eyebrow">The record</p><h2 class="section-title">Evidence readers can inspect.</h2></div>
          <p class="section-intro">Scholarship, museum documentation, the monument’s current guide, the source book, and the documents prepared for Community Board 1 are linked directly.</p>
        </div>
        <div class="evidence-list">{evidence}</div>
        <p class="source-note">Linked institutions are cited as sources; citation does not imply endorsement of this campaign. The presentation and sign comparison document the campaign’s analysis and are not substitutes for independent peer review.</p>
      </div>
    </section>

    <section class="section downloads" id="downloads">
      <div class="wrap">
        <p class="eyebrow">Open edition</p>
        <h2 class="section-title">Take the text with you.</h2>
        <p class="source-note source-note--on-dark">The original Arabic text is available in the <a href="{html.escape(links["source"], quote=True)}" target="_blank" rel="noopener noreferrer">Hindawi Foundation digital edition</a>.</p>
        <div class="download-grid">
          <a class="download-link" href="txt/tales-of-the-mahjar-complete.txt" download><small>UTF-8 · TXT</small><strong>Complete text</strong></a>
          <a class="download-link" href="tales-of-the-mahjar-txt.zip" download><small>ZIP · 35 sections + complete</small><strong>Chapter TXT archive</strong></a>
          <a class="download-link" href="tales-of-the-mahjar.epub" download><small>EPUB 3</small><strong>E-reader edition</strong></a>
          <a class="download-link" href="hikayat-al-mahjar-single-page.html" download><small>Self-contained HTML</small><strong>Single-page edition</strong></a>
        </div>
      </div>
    </section>

    <section class="reader" id="read">
      <div class="reader-toolbar" aria-label="Reader controls">
        <button class="tool-button label" type="button" data-open-contents>Contents</button>
        <div class="current-chapter" data-current-chapter>{first_title}</div>
        <div class="reader-tools" aria-label="Text size">
          <button class="tool-button" type="button" data-font-smaller aria-label="Decrease text size">A−</button>
          <button class="tool-button" type="button" data-font-larger aria-label="Increase text size">A+</button>
        </div>
        <div class="reading-progress" aria-hidden="true"><span data-reading-progress></span></div>
      </div>
      <div class="reader-prose">
        <aside class="request-text" aria-label="Translation notice"><strong>Edition notice.</strong> {html.escape(campaign["translation_notice"])} <a href="{html.escape(links["source"], quote=True)}" target="_blank" rel="noopener noreferrer">Read the Arabic original.</a></aside>
        {book}
      </div>
      <nav class="reader-pager" aria-label="Chapter navigation">
        <a href="#" data-previous-chapter hidden></a>
        <a href="#{documents[1].anchor}" data-next-chapter>{html.escape(documents[1].title)} →</a>
      </nav>
    </section>
  </main>

  <dialog id="reader-contents" aria-labelledby="contents-title">
    <div class="dialog-head"><h2 id="contents-title">Contents</h2><button class="tool-button" type="button" data-close-contents aria-label="Close contents">×</button></div>
    <ul class="toc-list">{toc}</ul>
  </dialog>

  <footer class="site-footer">
    <p>ʿAbd al-Masīḥ Ḥaddād, <em>Ḥikāyāt al-Mahjar</em> (New York, 1921). AI-assisted English working edition, 2026.</p>
    <p><a href="{html.escape(links["wsag"], quote=True)}" target="_blank" rel="noopener noreferrer">washingtonstreet.group</a></p>
  </footer>
  <script>\n{javascript}\n</script>
</body>
</html>
'''


def build_single_page_book(campaign: dict, documents: list[Document], numbers: dict[str, int], notes: dict[str, str]) -> str:
    """Build a self-contained, book-first HTML edition without campaign material."""
    css = (ASSETS / "book.css").read_text(encoding="utf-8")
    toc = "\n".join(
        f'<li><a href="#{document.anchor}">{html.escape(document.title)}</a></li>'
        for document in documents
    )
    book = "\n".join(section_html(document, numbers, notes) for document in documents)
    links = campaign["links"]

    return f'''<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <meta name="color-scheme" content="light" />
  <meta name="description" content="A complete AI-assisted English working translation of ʿAbd al-Masīḥ Ḥaddād’s Tales of the Mahjar, with introduction and critical notes." />
  <link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'%3E%3Crect width='64' height='64' fill='%231d1b18'/%3E%3Ctext x='32' y='45' text-anchor='middle' font-size='42' fill='%23fffaf0'%3EḤ%3C/text%3E%3C/svg%3E" />
  <title>{html.escape(campaign["book_title"])} — {html.escape(campaign["author"])}</title>
  <style>\n{css}\n</style>
</head>
<body>
  <a class="skip-link" href="#book">Skip to the book</a>
  <header class="edition-bar">
    <a class="edition-name" href="#{documents[0].anchor}">
      <strong>{html.escape(campaign["book_title"])}</strong>
      <span>Complete English working edition</span>
    </a>
    <nav class="edition-resources" aria-label="Edition resources">
      <a href="{html.escape(links["source"], quote=True)}" target="_blank" rel="noopener noreferrer">Arabic original</a>
      <a href="{html.escape(links["repository"], quote=True)}" target="_blank" rel="noopener noreferrer">GitHub</a>
      <a href="tales-of-the-mahjar.epub" download>EPUB</a>
      <a href="txt/tales-of-the-mahjar-complete.txt" download>TXT</a>
    </nav>
  </header>

  <main class="reading-shell" id="main">
    <nav class="desktop-contents" aria-labelledby="desktop-contents-title">
      <h2 id="desktop-contents-title">Contents</h2>
      <ol>{toc}</ol>
    </nav>

    <div class="reading-column">
      <details class="mobile-contents">
        <summary>Contents · 35 sections</summary>
        <nav aria-label="Contents"><ol>{toc}</ol></nav>
      </details>

      <aside class="edition-notice" aria-label="Translation notice">
        <strong>Edition notice.</strong> {html.escape(campaign["translation_notice"])}
        <a href="{html.escape(links["source"], quote=True)}" target="_blank" rel="noopener noreferrer">Read the Arabic original.</a>
        <a href="{html.escape(links["repository"], quote=True)}" target="_blank" rel="noopener noreferrer">View the edition source and revision history.</a>
      </aside>

      <article class="book" id="book">
        {book}
      </article>
    </div>
  </main>

  <footer class="edition-footer">
    <p>ʿAbd al-Masīḥ Ḥaddād, <em>Ḥikāyāt al-Mahjar</em> (New York, 1921). AI-assisted English working edition, 2026.</p>
  </footer>
</body>
</html>
'''


def plain_inline(value: str, numbers: dict[str, int]) -> str:
    value = ITALIC_RE.sub(r"\1", value)
    return NOTE_RE.sub(lambda match: f"[{numbers[match.group(1)]}]", value)


def plain_document(document: Document, numbers: dict[str, int], notes: dict[str, str], include_notes: bool) -> str:
    lines: list[str] = []
    for line in document.source.splitlines():
        line = re.sub(r"^#{1,3}\s+", "", line)
        lines.append(plain_inline(line, numbers).rstrip())
    if include_notes and document.note_keys:
        lines.extend(["", "NOTES", ""])
        seen: set[str] = set()
        for key in document.note_keys:
            if key not in seen:
                seen.add(key)
                lines.append(f"[{numbers[key]}] {notes[key]}")
    return "\n".join(lines).strip() + "\n"


def write_txt(documents: list[Document], numbers: dict[str, int], notes: dict[str, str]) -> None:
    TXT_DIR.mkdir(parents=True, exist_ok=True)
    complete_parts = [
        "TALES OF THE MAHJAR\nḤikāyāt al-Mahjar\nʿAbd al-Masīḥ Ḥaddād\n",
        "AI-assisted English working edition, 2026. See the edition notice in the front matter.\n",
    ]
    for document in documents:
        text = plain_document(document, numbers, notes, include_notes=True)
        (TXT_DIR / f"{document.path.stem}.txt").write_text(text, encoding="utf-8", newline="\n")
        complete_parts.append(text)
    (TXT_DIR / "tales-of-the-mahjar-complete.txt").write_text("\n\n".join(complete_parts), encoding="utf-8", newline="\n")


def write_embed(documents: list[Document], numbers: dict[str, int], notes: dict[str, str]) -> None:
    """Write host-neutral fragments for a site-native reader."""
    EMBED_DIR.mkdir(parents=True, exist_ok=True)
    fragment = "\n".join(section_html(document, numbers, notes) for document in documents) + "\n"
    (EMBED_DIR / "book.html").write_text(fragment, encoding="utf-8", newline="\n")
    toc = [{"title": document.title, "anchor": document.anchor} for document in documents]
    (EMBED_DIR / "toc.json").write_text(
        json.dumps(toc, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )


def zip_write(archive: zipfile.ZipFile, name: str, data: bytes | str, compression: int = zipfile.ZIP_DEFLATED) -> None:
    payload = data.encode("utf-8") if isinstance(data, str) else data
    info = zipfile.ZipInfo(name, ZIP_TIME)
    info.compress_type = compression
    info.external_attr = 0o100644 << 16
    archive.writestr(info, payload)


def build_txt_archive() -> None:
    output = DIST / "tales-of-the-mahjar-txt.zip"
    with zipfile.ZipFile(output, "w") as archive:
        for path in sorted(TXT_DIR.glob("*.txt")):
            zip_write(archive, path.name, path.read_bytes())


def build_epub(campaign: dict, documents: list[Document], numbers: dict[str, int], notes: dict[str, str]) -> None:
    epub_path = DIST / "tales-of-the-mahjar.epub"
    nav_items: list[str] = []
    manifest_items: list[str] = []
    spine_items: list[str] = []
    chapters: list[tuple[str, str]] = []
    for index, document in enumerate(documents, 1):
        file_name = f"chapter-{index:02d}.xhtml"
        item_id = f"chapter-{index:02d}"
        nav_items.append(f'<li><a href="{file_name}">{html.escape(document.title)}</a></li>')
        manifest_items.append(f'<item id="{item_id}" href="{file_name}" media-type="application/xhtml+xml"/>')
        spine_items.append(f'<itemref idref="{item_id}"/>')
        body = markdown_body(document, numbers, notes, epub=True)
        chapters.append((file_name, f'''<?xml version="1.0" encoding="utf-8"?>
<!DOCTYPE html>
<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" lang="en" xml:lang="en">
<head><meta charset="utf-8"/><title>{html.escape(document.title)}</title><link rel="stylesheet" type="text/css" href="styles.css"/></head>
<body><section id="{document.anchor}">{body}</section></body>
</html>'''))

    container = '''<?xml version="1.0" encoding="UTF-8"?>
<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">
  <rootfiles><rootfile full-path="OEBPS/content.opf" media-type="application/oebps-package+xml"/></rootfiles>
</container>'''
    nav = f'''<?xml version="1.0" encoding="utf-8"?>
<!DOCTYPE html>
<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" lang="en" xml:lang="en">
<head><meta charset="utf-8"/><title>Contents</title><style>ol{{list-style:none;padding-left:0}}</style></head>
<body><nav epub:type="toc" id="toc"><h1>Contents</h1><ol>{''.join(nav_items)}</ol></nav></body>
</html>'''
    opf = f'''<?xml version="1.0" encoding="utf-8"?>
<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="book-id" xml:lang="en">
  <metadata xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:dcterms="http://purl.org/dc/terms/">
    <dc:identifier id="book-id">{html.escape(campaign["identifier"])}</dc:identifier>
    <dc:title>Tales of the Mahjar</dc:title>
    <dc:creator>ʿAbd al-Masīḥ Ḥaddād</dc:creator>
    <dc:language>en</dc:language>
    <dc:date>{campaign["edition_date"]}</dc:date>
    <dc:description>Complete AI-assisted English working translation with introduction and critical notes.</dc:description>
    <meta property="dcterms:modified">2026-07-18T00:00:00Z</meta>
  </metadata>
  <manifest><item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/><item id="css" href="styles.css" media-type="text/css"/>{''.join(manifest_items)}</manifest>
  <spine>{''.join(spine_items)}</spine>
</package>'''
    epub_css = "body{max-width:42em;margin:5%;font-family:serif;line-height:1.55}h1,h2,h3{line-height:1.15}p{margin:0 0 1em}sup a{text-decoration:none}.section-notes{border-top:1px solid #777;margin-top:3em;font-size:.85em}"
    with zipfile.ZipFile(epub_path, "w") as archive:
        zip_write(archive, "mimetype", "application/epub+zip", zipfile.ZIP_STORED)
        zip_write(archive, "META-INF/container.xml", container)
        zip_write(archive, "OEBPS/content.opf", opf)
        zip_write(archive, "OEBPS/nav.xhtml", nav)
        zip_write(archive, "OEBPS/styles.css", epub_css)
        for file_name, chapter in chapters:
            zip_write(archive, "OEBPS/" + file_name, chapter)


def copy_documents() -> None:
    DOWNLOADS.mkdir(parents=True, exist_ok=True)
    for name in ("Al_Qalam_Sign_CB1_Presentation_Todd_Fine.pptx", "Al_Qalam_Sign_Text_Diff_CB1.pdf"):
        shutil.copyfile(DOCUMENTS / name, DOWNLOADS / name)


def copy_media() -> None:
    MEDIA_DIR.mkdir(parents=True, exist_ok=True)
    for name in ("abd-al-masih-haddad.jpg", "al-qalam-revised-sign.webp"):
        shutil.copyfile(IMAGES / name, MEDIA_DIR / name)


def write_manifest(campaign: dict, documents: list[Document], numbers: dict[str, int]) -> None:
    artifacts = [
        "index.html",
        "hikayat-al-mahjar-single-page.html",
        "tales-of-the-mahjar.epub",
        "tales-of-the-mahjar-txt.zip",
        "txt/tales-of-the-mahjar-complete.txt",
        "embed/book.html",
        "embed/toc.json",
        "media/abd-al-masih-haddad.jpg",
        "media/al-qalam-revised-sign.webp",
        "downloads/Al_Qalam_Sign_CB1_Presentation_Todd_Fine.pptx",
        "downloads/Al_Qalam_Sign_Text_Diff_CB1.pdf",
    ]
    manifest = {
        "title": campaign["book_title"],
        "author": campaign["author"],
        "edition_date": campaign["edition_date"],
        "document_count": len(documents),
        "story_count": 32,
        "note_count": len(numbers),
        "translation": "AI-assisted working translation; see edition notice",
        "artifacts": artifacts,
    }
    (DIST / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    checksum_lines: list[str] = []
    for path in sorted(path for path in DIST.rglob("*") if path.is_file() and path.name != "SHA256SUMS.txt"):
        checksum_lines.append(f"{hashlib.sha256(path.read_bytes()).hexdigest()}  {path.relative_to(DIST).as_posix()}")
    (DIST / "SHA256SUMS.txt").write_text("\n".join(checksum_lines) + "\n", encoding="utf-8", newline="\n")


def clean() -> None:
    if DIST.exists() and DIST.resolve() == (ROOT / "dist").resolve():
        shutil.rmtree(DIST)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--clean", action="store_true", help="Remove generated files before rebuilding")
    args = parser.parse_args()
    if args.clean:
        clean()
    DIST.mkdir(parents=True, exist_ok=True)
    campaign = json.loads((CONTENT / "campaign.json").read_text(encoding="utf-8"))
    notes = json.loads((CONTENT / "notes.json").read_text(encoding="utf-8"))
    documents = load_documents()
    numbers = assign_note_numbers(documents)
    missing = sorted(set(numbers) - set(notes))
    if missing:
        raise SystemExit("Missing note definitions: " + ", ".join(missing))

    site = build_site(campaign, documents, numbers, notes)
    single_page_book = build_single_page_book(campaign, documents, numbers, notes)
    (DIST / "index.html").write_text(site, encoding="utf-8", newline="\n")
    (DIST / "hikayat-al-mahjar-single-page.html").write_text(single_page_book, encoding="utf-8", newline="\n")
    write_txt(documents, numbers, notes)
    write_embed(documents, numbers, notes)
    build_txt_archive()
    build_epub(campaign, documents, numbers, notes)
    copy_documents()
    copy_media()
    write_manifest(campaign, documents, numbers)
    print(f"Built {len(documents)} text sections and {len(numbers)} notes in {DIST}")


if __name__ == "__main__":
    main()
