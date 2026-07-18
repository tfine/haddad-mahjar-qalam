# Integration into washingtonstreet.group

`dist/index.html` is a self-contained document: its CSS and JavaScript are inline, and it has no runtime dependencies. The current Astro/Tina host uses `/qalam` for the native campaign route and `/qalam/read` for the shared-layout reader. The standalone HTML remains a downloadable edition.

For integration into an existing layout:

- retain the campaign’s two demands verbatim unless the campaign itself changes;
- retain the AI-assisted working-translation notice wherever the book is presented or downloaded;
- preserve the evidence links and the disclaimer that linked institutions are sources, not campaign endorsers;
- replace the standalone header and footer with the host site’s shared components;
- keep the generated anchor IDs (`campaign`, `evidence`, `read`, and `downloads`) so existing links continue to work;
- copy the complete asset set below and update relative paths only if the host changes its asset base.

| Source | Suggested campaign URL |
| --- | --- |
| Native Astro campaign | `/qalam/` |
| Native Astro reader using `dist/embed/` | `/qalam/read/` |
| `dist/hikayat-al-mahjar-single-page.html` | `/assets/qalam/hikayat-al-mahjar-single-page.html` |
| `dist/tales-of-the-mahjar.epub` | `/assets/qalam/tales-of-the-mahjar.epub` |
| `dist/tales-of-the-mahjar-txt.zip` | `/assets/qalam/tales-of-the-mahjar-txt.zip` |
| `dist/txt/` | `/assets/qalam/txt/` |
| `dist/media/` | `/assets/qalam/media/` |
| `dist/downloads/Al_Qalam_Sign_Text_Diff_CB1.pdf` | `/assets/qalam/Al_Qalam_Sign_Text_Diff_CB1.pdf` |
| `dist/downloads/Al_Qalam_Sign_CB1_Presentation_Todd_Fine.pptx` | `/assets/qalam/Al_Qalam_Sign_CB1_Presentation_Todd_Fine.pptx` |

Add “Qalam” to the host site’s Campaigns index and address the campaign’s primary action to the Washington Street Historical Society through its general contact email. The Society’s Al Qalam About page contains the phrase “names to add” and points to a general story form, but does not establish a formal sculpture-roster process. Cite the About page only as evidence, not as the campaign’s delivery channel. The PPTX is dated for the July 21, 2026 Community Board 1 committee meeting and should be described as “prepared for” that meeting until it has taken place.

The HTML deliberately follows the visual grammar of washingtonstreet.group—white ground, black serif display type, uppercase sans-serif navigation, thin rules, and a restrained ochre accent—without depending on its private stylesheets.
