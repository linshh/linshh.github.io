"""Print the current 30-day view count for the two homepage URLs."""

import json
import os
from datetime import datetime, timedelta, timezone
from urllib.error import URLError
from urllib.request import Request, urlopen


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


def homepage_views(token):
    end = datetime.now(timezone.utc).replace(microsecond=0)
    variables = {
        'account': 'eaa7ebb7545b94856d6852b51fa04319',
        'site': '4b03627e5f3a4f4b81d3b88a297b8f1f',
        'start': (end - timedelta(days=30)).isoformat().replace('+00:00', 'Z'),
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


if __name__ == '__main__':
    try:
        print(homepage_views(os.environ['CLOUDFLARE_ANALYTICS_TOKEN']))
    except (URLError, KeyError, TypeError, ValueError) as error:
        raise SystemExit(f'Could not update homepage views: {error}') from None
