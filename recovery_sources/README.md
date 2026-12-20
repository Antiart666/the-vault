# The Vault – recovery workspace

This branch is an isolated recovery workspace based on the current `main` branch.

## Safety rules

- Do not merge this branch into `main` until each source has been compared with the archived Blogger export and the current published page.
- Do not overwrite generated HTML pages directly. The site generator rebuilds pages from source files.
- Do not place unverified transcriptions in `articles/`; that directory has priority in the generator and could silently replace current article content.
- Preserve title, paragraph order, headings, links, images, captions, and publication notes when preparing a source.
- Resolve conflicting versions explicitly; never choose a version based only on word count.
- Run a clean generation and compare the resulting pages, navigation, and archive index before opening a pull request.

## Source inventory

The working archive contains a separate Blogger Markdown export and a separate file inventory. The ZIP snapshot is incomplete compared with the inventory, so the current GitHub `main` branch remains the source for files missing from that snapshot.

## Current status

One canonical source has now been added to `articles/`: `Filmtips till Halloween.txt`. It was transcribed from the exact Blogger Markdown export `2009-10-08_Filmtips_till_Halloween.md`, with only the export metadata removed and a `Titel:` line added for the generator. The source body is 501 words. A parser smoke test using the available local project snapshot produced one article entry with 76 paragraph elements and preserved the first and final paragraphs. The live `main` generator has been inspected and uses the same source-file parsing approach; a full clean build against the current `main` checkout is still pending. No generated HTML has been added or changed by this branch.