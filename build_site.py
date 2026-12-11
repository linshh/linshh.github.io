"""Render editable content into the existing GitHub Pages HTML."""
import argparse
import json
import re
import shutil
from collections import defaultdict
from html import escape
from pathlib import Path
from urllib.parse import quote, urlsplit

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


def research_study(study):
    url = study['url'].strip()
    parsed = urlsplit(url)
    if parsed.scheme not in ('http', 'https') or not parsed.hostname or re.search(r'\s', url):
        raise ValueError(f'Invalid research link: {url}')
    href = escape(url)
    title = escape(study['title'], quote=False)
    journal = escape(study['journal'], quote=False)
    description = escape(study['description'], quote=False)
    citation_text = escape(study['citation'], quote=False)
    image = (study.get('image') or '').strip()
    visual = '<div class="paper-visual" aria-hidden="true"></div>'
    if image:
        image_src = quote(image, safe='/%')
        image_alt = escape((study.get('image_alt') or '').strip() or study['title'])
        visual = (
            f'<div class="paper-visual"><a href="{image_src}">'
            f'<img src="{image_src}" alt="{image_alt}" decoding="async"></a></div>'
        )
    return '\r\n'.join((
        '<article class="research-paper">',
        visual,
        '<div>',
        f'<p class="paper-meta">{journal} · {int(study["year"])}</p>',
        f'<h2><a href="{href}">{title}</a></h2>',
        f'<p>{description}</p>',
        f'<p class="paper-citation">{citation_text}</p>',
        f'<p><a href="{href}">Read more about this study →</a></p>',
        '</div>',
        '</article>',
    ))


def render_cv(cv):
    def education_entry(entry):
        period = escape(entry['period'], quote=False)
        degree = escape(entry['degree'].strip(), quote=False)
        subject = escape((entry.get('field_of_study') or '').strip(), quote=False)
        institution = escape(entry['institution'].strip(), quote=False)
        qualification = ', '.join(filter(None, (degree, subject)))
        heading = f'<strong>{qualification}</strong>, {institution}' if qualification else institution
        return f'<article><span>{period}</span><h3>{heading}</h3></article>'

    def editorial_entry(entry):
        role = escape(entry['role'], quote=False)
        journal = escape(entry['journal'], quote=False)
        period = escape(entry['period'], quote=False)
        return (
            '<p class="editorial-appointment">'
            f'<strong class="service-label">{role}</strong> · <em>{journal}</em> ({period})</p>'
        )

    fields = {
        name: ''.join(f'<li>{escape(item, quote=False)}</li>' for item in cv.get(name) or [])
        for name in ('appointments', 'awards', 'grants')
    }
    fields['education'] = ''.join(education_entry(entry) for entry in cv.get('education') or [])
    fields['editorial_roles'] = ''.join(editorial_entry(entry) for entry in cv.get('editorial_roles') or [])
    fields['review_journals'] = ''.join(
        f'<li><em>{escape(journal, quote=False)}</em></li>' for journal in cv.get('review_journals') or []
    )
    return render('contact.html', fields)


def publication_order(paper):
    published = (paper.get('publication_date') or '').strip()
    return (not published, published)


def build(output, homepage_views=None):
    bio = read_json('home-content.json')['bio']
    papers = read_json('publications-content.json')['papers']
    groups = defaultdict(list)
    for paper in papers:
        year = int(paper['year'])
        groups[year].append(paper)

    sections = []
    for year, entries in sorted(groups.items(), reverse=True):
        items = ''.join(citation(paper) for paper in sorted(entries, key=publication_order, reverse=True))
        sections.append(f'<section><h2>{year}</h2><ul class="papers">{items}</ul></section>')
    lead_count = sum(bool(paper.get('roles')) for paper in papers)
    views_footer = ''
    if homepage_views is not None:
        views_footer = (
            '<footer><div class="wrap">'
            f'<small>Total homepage views: {homepage_views:,}</small>'
            '</div></footer>'
        )
    pages = {
        'index.html': render('index.html', {'bio': bio, 'homepage_views': views_footer}),
        'publications.html': render('publications.html', {
            'paper_count': f'<u>{len(papers)}</u>',
            'lead_count': f'<u>{lead_count}</u>',
            'papers': ''.join(sections),
        }),
        'research.html': render('research.html', {
            'studies': ''.join(
                research_study(study) for study in read_json('research-content.json').get('studies') or []
            ),
        }),
        'contact.html': render_cv(read_json('cv-content.json')),
    }
    output.mkdir(parents=True, exist_ok=True)
    for filename in PUBLIC_FILES:
        if filename in pages:
            (output / filename).write_bytes(pages[filename])
        else:
            shutil.copyfile(ROOT / filename, output / filename)
    for verification in ROOT.glob('google*.html'):
        shutil.copyfile(verification, output / verification.name)
    research_images = ROOT / 'research-images'
    if research_images.is_dir():
        shutil.copytree(research_images, output / research_images.name, dirs_exist_ok=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path, help='Directory for the generated site')
    parser.add_argument('--homepage-views', type=int, help='Total homepage page views')
    args = parser.parse_args()
    if args.homepage_views is not None and args.homepage_views < 0:
        parser.error('--homepage-views must be nonnegative')
    build(args.output, args.homepage_views)
