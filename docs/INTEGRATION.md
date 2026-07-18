# Integration into washingtonstreet.group

`dist/index.html` is a self-contained document: its CSS and JavaScript are inline, and it has no runtime dependencies. It can be published unchanged as a campaign microsite or used as the source for a new campaign route such as `/campaigns/qalam` (with `/qalam` retained as a short redirect if desired).

For integration into an existing layout:

- retain the campaign’s two demands verbatim unless the campaign itself changes;
- retain the AI-assisted working-translation notice wherever the book is presented or downloaded;
- preserve the evidence links and the disclaimer that linked institutions are sources, not campaign endorsers;
- replace the standalone header and footer with the host site’s shared components;
- keep the generated anchor IDs (`campaign`, `evidence`, `read`, and `downloads`) so existing links continue to work;
- copy the complete asset set below and update relative paths only if the host changes its asset base.

| Source | Suggested campaign URL |
| --- | --- |
| `dist/index.html` | `/campaigns/qalam/` |
| `dist/hikayat-al-mahjar-single-page.html` | `/campaigns/qalam/hikayat-al-mahjar.html` |
| `dist/tales-of-the-mahjar.epub` | `/campaigns/qalam/downloads/tales-of-the-mahjar.epub` |
| `dist/tales-of-the-mahjar-txt.zip` | `/campaigns/qalam/downloads/tales-of-the-mahjar-txt.zip` |
| `dist/txt/` | `/campaigns/qalam/text/` |
| `dist/downloads/Al_Qalam_Sign_Text_Diff_CB1.pdf` | `/campaigns/qalam/documents/al-qalam-sign-text-diff.pdf` |
| `dist/downloads/Al_Qalam_Sign_CB1_Presentation_Todd_Fine.pptx` | `/campaigns/qalam/documents/al-qalam-cb1-presentation.pptx` |

Add “Qalam” to the host site’s Campaigns index and point the campaign’s primary action to the official Al Qalam submission page. The PPTX is dated for the July 21, 2026 Community Board 1 committee meeting and should be described as “prepared for” that meeting until it has taken place.

The HTML deliberately follows the visual grammar of washingtonstreet.group—white ground, black serif display type, uppercase sans-serif navigation, thin rules, and a restrained ochre accent—without depending on its private stylesheets.
