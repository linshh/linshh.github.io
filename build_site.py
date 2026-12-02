"""Render editable content into the existing GitHub Pages HTML."""
import argparse
import json
import re
import shutil
from collections import defaultdict
from html import escape
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parent
PUBLIC_FILES = ('index.html', 'publications.html', 'contact.html', 'research.html',
                'portrait.jpg', 'styles.css', 'robots.txt', 'sitemap.xml')


def read_json(filename):
    return json.loads((ROOT / filename).read_text(encoding='utf-8'))


def citation(paper):
    authors = escape(paper['authors'], quote=False)
    authors = re.sub(r'(?<![\w.])(?:S\. Lin|Lin, S\.)(?!\w)',
                     lambda match: f'<strong>{match[0]}</strong>', authors)
    separator = '.' if paper.get('year_punctuation') == '.' else ':'
    title = escape(paper['title'].strip(), quote=False)
    journal = escape(paper['journal'].strip(), quote=False)
    details = (paper.get('details') or '').strip()
    if details:
        journal += f', {escape(details, quote=False)}'
    title = title if title.endswith(('.', '?', '!')) else f'{title}.'
    journal = journal if journal.endswith('.') else f'{journal}.'
    result = f"{authors} ({paper['year']}){separator} {title} {journal}"
    doi = (paper.get('doi') or '').strip().removeprefix('https://doi.org/')
    if doi:
        if not re.fullmatch(r'10\.\d{4,9}/\S+', doi):
            raise ValueError(f'Invalid DOI for {paper["title"]}: {doi}')
        url = quote(doi, safe='/')
        result += f' <a class="doi" href="https://doi.org/{url}">{escape(doi, quote=False)}</a>'
    return f'<li>{result}</li>'


def render(filename, fields):
    page = (ROOT / filename).read_bytes().decode('utf-8')
    for name, value in fields.items():
        pattern = rf'<!-- CMS:{name}:start -->.*?<!-- CMS:{name}:end -->'
        page, count = re.subn(pattern, lambda _: value, page, flags=re.S)
        if count != 1:
            raise ValueError(f'Expected one {name} region in {filename}, found {count}')
    return page.encode('utf-8')


def build(output):
    bio = read_json('home-content.json')['bio']
    papers = read_json('publications-content.json')['papers']
    groups = defaultdict(list)
    for paper in papers:
        year = int(paper['year'])
        groups[year].append(citation(paper))

    sections = []
    for year, entries in sorted(groups.items(), reverse=True):
        sections.append(f'<section><h2>{year}</h2><ul class="papers">{"".join(entries)}</ul></section>')
    lead_count = sum(bool(paper.get('roles')) for paper in papers)
    pages = {
        'index.html': render('index.html', {'bio': bio}),
        'publications.html': render('publications.html', {
            'paper_count': f'<u>{len(papers)}</u>',
            'lead_count': f'<u>{lead_count}</u>',
            'papers': ''.join(sections),
        }),
    }
    output.mkdir(parents=True, exist_ok=True)
    for filename in PUBLIC_FILES:
        if filename in pages:
            (output / filename).write_bytes(pages[filename])
        else:
            shutil.copyfile(ROOT / filename, output / filename)
    for verification in ROOT.glob('google*.html'):
        shutil.copyfile(verification, output / verification.name)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path, help='Directory for the generated site')
    build(parser.parse_args().output)
