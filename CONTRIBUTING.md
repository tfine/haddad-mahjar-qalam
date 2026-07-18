# Contributing

The canonical text lives in `content/`. Generated files in `dist/` should never be edited by hand.

1. Edit the relevant Markdown file or `content/campaign.json`.
2. Run `make check`.
3. Review `dist/index.html` locally with `make serve`.
4. Commit both canonical and generated files so the repository can be incorporated into a static site without requiring a build service.

Corrections to translation or annotation should identify the Arabic phrase at issue and, where possible, cite a source. Campaign evidence should use stable institutional or scholarly sources and avoid implying endorsement by those sources.
