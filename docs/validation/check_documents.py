"""Check that the documents agree with each other and with the files they mention.

    python docs/validation/check_documents.py

Standard library only. Exits with an error if a relative link or heading link is
broken, if the product description differs between documents, or if the pilot's
answer key is not the one announced in the protocol.
"""
import hashlib
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PILOT = ROOT / 'evaluation/pilot'
# The pilot's replies are published unedited, so their links are not checked.
SKIPPED = (PILOT / 'replies', PILOT / 'cases', ROOT / 'dist')


def read(path):
    return path.read_text(encoding='utf-8')


def documents():
    return [path for path in sorted(ROOT.rglob('*.md'))
            if '.venv' not in path.parts and not any(path.is_relative_to(folder) for folder in SKIPPED)]


def heading_anchors(path):
    """The anchors GitHub creates for the headings of a Markdown file."""
    headings = re.findall(r'^#+ (.+)$', read(path), re.MULTILINE)
    return {re.sub(r'[^\w\- ]', '', heading.lower()).replace(' ', '-') for heading in headings}


def broken_links(document):
    text = re.sub(r'```.*?```', '', read(document), flags=re.DOTALL)
    for link in re.findall(r'\]\(([^)\s]+)\)', text):
        if re.match(r'[a-z]+:', link):
            continue
        name, _, anchor = link.partition('#')
        target = document.parent / name if name else document
        if not target.exists() or (anchor and anchor not in heading_anchors(target)):
            yield f'{document.relative_to(ROOT).as_posix()}: broken link {link}'


def description_problems():
    description = re.search(r'^\*\*(.+)\*\*$', read(ROOT / 'README.md'), re.MULTILINE).group(1)
    if f'"{description}"' not in read(ROOT / 'docs/release-criteria.md'):
        yield 'README.md and docs/release-criteria.md describe the product differently'


def answer_key_problems():
    fingerprint = hashlib.sha256((PILOT / 'answer_key.json').read_bytes()).hexdigest()
    if fingerprint not in read(PILOT / 'protocol.md'):
        yield 'evaluation/pilot/answer_key.json is not the key announced in the protocol'


def main():
    checked = documents()
    problems = [problem for document in checked for problem in broken_links(document)]
    problems += [*description_problems(), *answer_key_problems()]
    print('\n'.join(problems) or f'{len(checked)} documents agree.')
    sys.exit(bool(problems))


if __name__ == '__main__':
    main()
