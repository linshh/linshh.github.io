# Shuheng Lin academic homepage

Update the About Me section, publication list, Research, and Short CV with [Pages CMS](https://app.pagescms.org/), using the GitHub account with write access to this repository. Select the repository and its `main` branch. In **论文列表**, expand an existing entry to edit it or add a new entry and save. Within each publication year, entries with no publication date appear first, followed by dated entries from newest to oldest. Entries with identical dates retain their order in the editor. Enter dates as YYYY-MM-DD, or YYYY-MM when only the month is known. Each publication counts once toward the lead-author total when at least one author role is selected.

Pages CMS commits edits to `main`. The **Publish academic homepage** workflow builds the site and deploys it to GitHub Pages. The repository's Pages source is **GitHub Actions**. The HTML source contains the page structure, and the editable text comes from the content JSON files.

To preview locally, run `python3 build_site.py _site`, then `python3 -m http.server --directory _site` and open <http://localhost:8000/>.
