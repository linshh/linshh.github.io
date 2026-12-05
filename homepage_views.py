"""Print cumulative views for both homepage URLs and archive confirmed counts."""

import json
import os
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


ANALYTICS_START = datetime(2026, 12, 4, 17, 4, tzinfo=timezone.utc)
STATE_URL = 'https://linshh.github.io/homepage-view-count.json'

QUERY = """
query HomepageViews($account: String!, $site: String!, $start: Time!, $end: Time!) {
  viewer {
    accounts(filter: {accountTag: $account}) {
      root: rumPageloadEventsAdaptiveGroups(
        limit: 1
        filter: {siteTag: $site, requestPath: "/", datetime_geq: $start, datetime_lt: $end}
      ) { count }
      index: rumPageloadEventsAdaptiveGroups(
        limit: 1
        filter: {siteTag: $site, requestPath: "/index.html", datetime_geq: $start, datetime_lt: $end}
      ) { count }
    }
  }
}
"""


def homepage_views(token, start, end):
    if start == end:
        return 0
    variables = {
        'account': 'eaa7ebb7545b94856d6852b51fa04319',
        'site': '4b03627e5f3a4f4b81d3b88a297b8f1f',
        'start': start.isoformat().replace('+00:00', 'Z'),
        'end': end.isoformat().replace('+00:00', 'Z'),
    }
    request = Request(
        'https://api.cloudflare.com/client/v4/graphql',
        data=json.dumps({'query': QUERY, 'variables': variables}).encode('utf-8'),
        headers={'Authorization': f'Bearer {token}', 'Content-Type': 'application/json'},
    )
    with urlopen(request, timeout=30) as response:
        payload = json.load(response)

    if payload.get('errors'):
        raise ValueError(payload['errors'][0]['message'])
    account, = payload['data']['viewer']['accounts']
    return sum(group['count'] for page in ('root', 'index') for group in account[page])


def read_archive(now):
    # Bypass cached Pages responses so a new deployment sees the latest checkpoint.
    url = f'{STATE_URL}?build={os.environ.get("GITHUB_RUN_ID", "local")}-{int(now.timestamp())}'
    try:
        with urlopen(url, timeout=30) as response:
            state = json.load(response)
    except HTTPError as error:
        if error.code == 404:
            return ANALYTICS_START, 0
        raise
    through = datetime.fromisoformat(state['through'])
    count = state['count']
    if not ANALYTICS_START <= through <= now or type(count) is not int or count < 0:
        raise ValueError('Invalid homepage view archive')
    return through, count


def update_archive(token, output, now):
    through, archived = read_archive(now)
    if now - through > timedelta(days=30):
        raise ValueError('The homepage view archive is outside the 30-day recovery window')

    # Leave recent traffic unarchived so late events can be included on subsequent runs.
    cutoff = max(through, now.replace(hour=0, minute=0, second=0) - timedelta(days=2))
    archived += homepage_views(token, through, cutoff)
    total = archived + homepage_views(token, cutoff, now)
    output.write_text(json.dumps({'through': cutoff.isoformat(), 'count': archived}) + '\n',
                      encoding='utf-8')
    return total


if __name__ == '__main__':
    try:
        now = datetime.now(timezone.utc).replace(microsecond=0)
        print(update_archive(os.environ['CLOUDFLARE_ANALYTICS_TOKEN'], Path(sys.argv[1]), now))
    except (URLError, KeyError, TypeError, ValueError) as error:
        raise SystemExit(f'Could not update homepage views: {error}') from None
