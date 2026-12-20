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

No canonical article source has been added to `articles/` by this recovery branch. Draft transcriptions were removed because they had not yet been verified character-for-character against the source archive. No production files are changed by this branch.