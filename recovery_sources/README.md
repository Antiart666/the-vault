# The Vault – recovery workspace

This branch is an isolated recovery workspace based on the current `main` branch. It is not production and must not be merged automatically.

## Safety rules

- Do not merge this branch into `main` until each source has been compared with the archived Blogger export and the current published page.
- Do not overwrite generated HTML pages directly. The site generator rebuilds pages from source files.
- Files in `articles/` have priority over `Manus/Artiklar`; a same-title source can replace the existing article on the next generation.
- Preserve title, paragraph order, headings, links, images, captions, and publication notes.
- Resolve conflicting versions explicitly; never choose a version based only on word count.
- Test the generator in isolation and compare HTML, navigation, categories, and search index before a review PR.

## Source inventory

The working archive contains a separate Blogger Markdown export and a separate file inventory. The ZIP snapshot is incomplete compared with the inventory, so current GitHub `main` remains the reference for files missing from that snapshot.

## Current status

- `articles/Filmtips till Halloween.txt` is the only restored article source currently added in this branch.
- It was reconstructed from `2009-10-08_Filmtips_till_Halloween.md`; the export metadata was removed and a `Titel:` line was added for the generator. The title now matches the Blogger heading exactly.
- The body contains 498 words under the comparison script's consistent tokenization method. Different word counters may report a slightly different total.
- A parser smoke test with the available local project snapshot produced one article entry with 76 non-empty paragraph lines. A full generation using the current `main` checkout and visual inspection is still pending.
- Seven other Blogger originals have been compared against current HTML, but have not yet been added as generator sources.
- The comparison and version-conflict findings are recorded in `priority_assessment.md`.
- Temporary copies of existing legacy HTML backups were removed from this branch; the originals on `main` were not touched.
- No generated HTML has been added or changed. No changes have been made to `main` or to Vercel production.
