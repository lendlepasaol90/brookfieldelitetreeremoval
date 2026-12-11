# Brookfield Elite Tree Removal — brookfieldelitetreeremoval.com

Static website (HTML, CSS, vanilla JS). No runtime dependencies. The published site is the
repository root; pages are generated from `_build/`.

## Deploying (Cloudflare Pages, same setup as earlier projects)
Framework preset **None**, build command **(empty)**, output directory **/**, production branch **main**.
Add the custom domain `brookfieldelitetreeremoval.com` under the Pages project. `_headers`, `robots.txt`, `sitemap.xml`
and `404.html` are at the root. Any static host works.

## Editing content
- Page text lives in `_build/content/*.txt` (simple markup: `## heading`, `- list`, `?? FAQ question`, `@img key`).
- Site settings, service list, service areas and image alt text live in `_build/site.json`.
- Rebuild with `python3 _build/build.py` (needs Python 3 and Pillow). It rewrites every page, `sitemap.xml` and `robots.txt` and prints word counts.

## Before launch
1. **Phone number** — set `phone` (display) and `phone_tel` (e.g. `+12625550100`) in `_build/site.json`, update the Phone line in `_build/content/contact.txt`, rebuild. Until then the site shows "Phone Number Coming Soon" and Call Now links to the contact page.
2. **Form endpoint** — set `FORM_ENDPOINT` at the top of `assets/js/main.js` to a URL that accepts a multipart POST (Formspree, Basin, a Pages Function, etc.). Until then the forms validate but do **not** deliver submissions and tell the visitor so.
3. **Logo and favicon** — replace the dashed `.logo-mark` placeholder in the header/footer (see `header()` in `_build/build.py`) and add favicon files. None are included.
4. **Credentials** — the About page deliberately lists no licences, insurance, certifications or years in business. Add verified details in `_build/content/about.txt`.

## Images
`assets/img/` holds WebP photos licensed from Envato Elements (1600px and `-800` variants). Each site uses its own set.
