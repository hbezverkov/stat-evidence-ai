"""Check online that every indexed source still exists and still says what we cite it for.

For each source in methods_index.json the page must load and contain its expected
text: the section number, the section title and the name of the method. This shows
that a link leads to the right place. It does not prove that a summary is correct.

Usage, from the repository root (standard library and internet access):
    python docs/validation/check_sources.py
"""
import html
import json
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path

INDEX = (Path(__file__).resolve().parents[2]
         / '.claude/skills/statistical-evidence/references/methods_index.json')
TIMEOUT_SECONDS = 30


def read_page(url):
    request = urllib.request.Request(url, headers={'User-Agent': 'source-link-check'})
    with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
        content = response.read().decode('utf-8', errors='replace')
    if response.headers.get_content_type() == 'application/json':
        return content
    return html.unescape(re.sub(r'<[^>]+>', ' ', content))


def normalize(text):
    return re.sub(r'\s+', ' ', text).lower()


def find_problem(source):
    url = source.get('check_url', source['url'])
    try:
        page = normalize(read_page(url))
    except (urllib.error.URLError, TimeoutError) as error:
        return f'cannot be opened: {error}'
    missing = [text for text in source['expected_text'] if normalize(text) not in page]
    return f'no longer contains {missing}' if missing else None


def main():
    failed = False
    for method in json.loads(INDEX.read_text(encoding='utf-8'))['methods']:
        for source in method['sources']:
            problem = find_problem(source)
            failed = failed or bool(problem)
            print(f"{'FAIL' if problem else 'ok':4} {method['id']}: {source['section']}"
                  + (f' - {problem}' if problem else ''))
    if failed:
        sys.exit(1)


if __name__ == '__main__':
    main()
