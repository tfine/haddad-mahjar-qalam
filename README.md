# Haddad, *Tales of the Mahjar*, and the Qalam campaign

This standalone repository publishes a complete AI-assisted English working translation of ʿAbd al-Masīḥ Ḥaddād’s 1921 *Ḥikāyāt al-Mahjar* and a documentary campaign for a more complete Al Qalam monument.

The campaign has exactly two demands:

1. Establish an independently administered neutral academic committee to review the historical sign, name Haddad, and provide a balanced account of the community’s overlapping Ottoman Syrian, Lebanese, Syrian, Palestinian, Arab, and American contexts. The Washington Street Historical Society may participate, while the committee delivers its recommendations to NYC Parks.
2. Add Haddad to the central Al Qalam sculpture and evaluate other omitted Pen League members through the same transparent scholarly process.

The requested process would treat the July 2026 wording as interim, publish the committee’s source memorandum and draft, invite public review, and deliver the recommendations to NYC Parks—with copies to the Society, the Department of Cultural Affairs, and Community Board 1—before fabrication.

## Translation notice

This is an AI-assisted working translation prepared from the Arabic text and supplied with editorial notes. AI translation is not perfect, and this edition does not claim the authority of a peer-reviewed critical edition. Corrections are welcome; substantive revisions should be documented in git.

The repository suggests—without claiming to prove—that lack of an English translation may have made Haddad easier to overlook. The publication removes that access barrier so readers can evaluate his preface and all thirty-two stories directly.

## Build

The generator uses only the Python standard library.

```sh
make build
make check
make serve
```

`make check` validates story order, all 118 notes, campaign wording, internal links, local downloads, EPUB structure, archive integrity, and byte-for-byte reproducibility.

## Generated artifacts

| Artifact | Path |
| --- | --- |
| Campaign and full reader | `dist/index.html` |
| Self-contained single-page edition | `dist/hikayat-al-mahjar-single-page.html` |
| EPUB 3 | `dist/tales-of-the-mahjar.epub` |
| Complete UTF-8 text | `dist/txt/tales-of-the-mahjar-complete.txt` |
| Per-section TXT archive | `dist/tales-of-the-mahjar-txt.zip` |
| Community Board 1 presentation | `dist/downloads/Al_Qalam_Sign_CB1_Presentation_Todd_Fine.pptx` |
| Original/revised sign comparison | `dist/downloads/Al_Qalam_Sign_Text_Diff_CB1.pdf` |
| Build inventory and checksums | `dist/manifest.json`, `dist/SHA256SUMS.txt` |
| Host-site reader fragment | `dist/embed/book.html`, `dist/embed/toc.json` |
| Campaign portrait and revised-sign evidence | `dist/media/abd-al-masih-haddad.jpg`, `dist/media/al-qalam-revised-sign.webp` |

## Repository layout

- `content/` — canonical Markdown translation, notes, and campaign copy
- `documents/` — source campaign documents supplied for publication
- `assets/` — source CSS and JavaScript plus credited campaign images
- `scripts/build.py` — deterministic multi-format generator
- `scripts/check.py` — structural and reproducibility audit
- `dist/embed/` — generated host-neutral reader fragment and contents metadata for Astro integration
- `design/concepts/` — accepted visual concepts used to establish the editorial direction
- `docs/INTEGRATION.md` — incorporation notes for `washingtonstreet.group`
- `dist/` — generated, deployable output

Edit canonical text in `content/`; do not hand-edit generated files in `dist/`.

## Evidence and source policy

The site distinguishes among peer-reviewed scholarship, museum/archive documentation, official monument material, the source book, and campaign-prepared documents. Linking an institution does not imply that institution’s endorsement.

Key sources include:

- the [current Al Qalam guide](https://alqalamjourney.org/en/themes/al-qalam-poets-in-the-park) and its [official page inviting names to add](https://alqalamjourney.org/en/send_in);
- Benjamin Smith’s peer-reviewed study in [*Mashriq & Mahjar*](https://lebanesestudies.ojs.chass.ncsu.edu/index.php/mashriq/article/view/247);
- a [public-domain copy of the widely reproduced 1920 Pen League group photograph](https://commons.wikimedia.org/wiki/File:Algunos_miembros_de_Al-Rabita_al-Qalamiyya.jpg);
- the Arab American National Museum’s [Pen League digital collection](https://aanm.contentdm.oclc.org/digital/collection/p16806coll19), one of several institutional presentations of the League; and
- the [Safahat/Hindawi contributor portrait of Haddad](https://www.safahat.org/contributors/63616315/) and the revised-sign image reproduced in the Community Board 1 presentation; and
- the Hindawi Foundation’s [Arabic digital edition](https://www.hindawi.org/books/97517380/).

## Licensing

See `LICENSE.md`. In brief: Haddad’s 1921 Arabic source is public domain; the translation and editorial material are offered under CC BY 4.0; build code is MIT licensed.
