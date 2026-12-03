# Shuheng Lin academic homepage

Update the About Me section, publication list, Research, and Short CV with [Pages CMS](https://app.pagescms.org/), using the GitHub account with write access to this repository. Select the repository and its `main` branch. In **论文列表**, expand an existing entry to edit it or add a new entry and save. Publications are grouped by year, so within any given year they appear in the order shown in the editor. Each publication counts once toward the lead-author total when at least one author role is selected.

Pages CMS commits edits to `main`. The **Publish academic homepage** workflow builds the site and deploys it to GitHub Pages. The repository's Pages source is **GitHub Actions**. The HTML source contains the page structure, and the editable text comes from the content JSON files.

To preview locally, run `python3 build_site.py _site`, then `python3 -m http.server --directory _site` and open <http://localhost:8000/>.
