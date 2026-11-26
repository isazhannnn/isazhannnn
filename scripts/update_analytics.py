"""Refresh public GitHub data without third-party analytics services."""
import json
import subprocess
from collections import Counter
from datetime import datetime, timezone
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
USER = 'isazhannnn'
def api(endpoint):
    return json.loads(subprocess.check_output(['gh', 'api', endpoint], encoding='utf-8'))

repos = []
page = 1
while True:
    batch = api(f'users/{USER}/repos?per_page=100&page={page}')
    repos.extend(batch)
    if len(batch) < 100:
        break
    page += 1
projects = [r for r in repos if not r['fork'] and r['name'] != USER]
languages = Counter()
for repo in projects:
    languages.update(api(f'repos/{USER}/{repo["name"]}/languages'))
query = '''query { user(login:"isazhannnn") { contributionsCollection { contributionCalendar { totalContributions weeks { contributionDays { date contributionCount color } } } } } }'''
response = json.loads(subprocess.check_output(['gh', 'api', 'graphql', '-f', 'query='+query], encoding='utf-8'))
calendar = response['data']['user']['contributionsCollection']['contributionCalendar']
total = sum(languages.values())
stamp = datetime.now(timezone.utc).strftime('%Y-%m-%d')
body = f'<text x="32" y="36" fill="#70e8b1" font-size="13">PUBLIC GITHUB / {stamp} UTC</text><text x="32" y="81" fill="#eef5f2" font-size="30">{calendar["totalContributions"]} contributions</text><text x="32" y="111" fill="#9baab2" font-size="14">GitHub contribution calendar · rolling year · public data</text>'
for col, week in enumerate(calendar['weeks']):
    for row, day in enumerate(week['contributionDays']):
        # GitHub weeks begin on Sunday; retain weekday alignment in partial weeks.
        weekday = (datetime.fromisoformat(day['date']).weekday()+1)%7
        color = '#1c292b' if day['contributionCount'] == 0 else day['color']
        body += f'<rect x="{32+col*21}" y="{135+weekday*13}" width="16" height="9" rx="2" fill="{color}"><title>{day["date"]}: {day["contributionCount"]} contributions</title></rect>'
svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 248" width="1200" height="248" role="img"><title>Real GitHub contribution calendar, updated {stamp}</title><rect x=".5" y=".5" width="1199" height="247" rx="16" fill="#0c1016" stroke="#29343d"/><g font-family="Consolas,monospace">{body}</g></svg>'
(ROOT/'assets/activity.svg').write_text(svg, encoding='utf-8')
lines = [f'![Real GitHub contributions over the last year](assets/activity.svg)', '', f'Updated **{stamp} UTC** from the GitHub API. Public repositories only.', '', '| Repositories | Stars received | Forks received |', '| :--- | :--- | :--- |', f'| {len(repos)} public | {sum(r["stargazers_count"] for r in repos)} | {sum(r["forks_count"] for r in repos)} |', '', '**Most used languages** · share of bytes across public, owned, non-fork project repositories:', '']
for language, size in languages.most_common(5):
    lines.append(f'- {language}: **{size/total:.1%}**')
lines.extend(['', '[Explore repositories](https://github.com/isazhannnn?tab=repositories) · [View activity](https://github.com/isazhannnn?tab=overview)', '', 'Language share measures repository code size, not proficiency. GitHub controls contribution visibility and attribution.'])
readme = ROOT/'README.md'
text = readme.read_text(encoding='utf-8')
start, rest = text.split('<!-- analytics:start -->', 1)
_, end = rest.split('<!-- analytics:end -->', 1)
readme.write_text(start+'<!-- analytics:start -->\n'+'\n'.join(lines)+'\n<!-- analytics:end -->'+end, encoding='utf-8')
print(f'Updated analytics for {len(repos)} public repositories.')
