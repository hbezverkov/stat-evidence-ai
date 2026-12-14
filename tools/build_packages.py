"""Build and verify the two release packages from a commit.

Files are read from the commit, not from the working folder, so uncommitted
changes and local line endings cannot leak in. Entries are sorted, stored without
compression and dated with the commit time: the same commit always gives the same
checksum, on any computer.

Both packages are then extracted and checked: the skill files are the same in both,
the calculator reproduces the published examples, and the unit tests pass.

Usage, from the repository root (needs Git, otherwise standard library only):
    python tools/build_packages.py [--commit HEAD] [--output dist]
Nothing is published, and an existing package is never overwritten.
"""
import argparse
import hashlib
import io
import re
import subprocess
import sys
import tempfile
import time
import zipfile
from pathlib import Path

REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
SKILL_FOLDER = '.claude/skills/statistical-evidence/'
VERSION_FILE = SKILL_FOLDER + 'scripts/statevidence/__init__.py'
ALLOWED_HEADER_FIELDS = {'name', 'description', 'license', 'allowed-tools', 'metadata', 'compatibility'}
PUBLISHED_EXAMPLES = {
    'examples/campaign_report.json': ['audit', 'examples/synthetic_campaign.csv'],
    'examples/ab_report.json': ['ab', '--a-success', '20', '--a-total', '100', '--b-success', '30',
                                '--b-total', '100', '--independent-units'],
}


def git(*arguments):
    return subprocess.run(['git', *arguments], cwd=REPOSITORY_ROOT, check=True, capture_output=True).stdout


def read_commit(commit):
    """Return {path: content} for every file in the commit."""
    names = git('ls-tree', '-r', '-z', '--name-only', commit).decode('utf-8').split('\0')
    return {name: git('show', f'{commit}:{name}') for name in names if name}


def commit_time(commit):
    return time.gmtime(int(git('show', '-s', '--format=%ct', commit)))[:6]


def make_zip(files, date):
    archive = io.BytesIO()
    with zipfile.ZipFile(archive, 'w', zipfile.ZIP_STORED) as package:
        for name in sorted(files):
            entry = zipfile.ZipInfo(name, date)
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            package.writestr(entry, files[name])
    return archive.getvalue()


def plan_packages(files):
    """Return {package name: {path inside the package: content}}."""
    version = re.search(rb"__version__ = '([^']+)'", files[VERSION_FILE]).group(1).decode()
    skill = {'statistical-evidence/' + name.removeprefix(SKILL_FOLDER): content
             for name, content in files.items() if name.startswith(SKILL_FOLDER)}
    skill['statistical-evidence/LICENSE.txt'] = files['LICENSE']
    return {f'stat-evidence-ai-v{version}.zip': {f'stat-evidence-ai/{name}': content
                                                 for name, content in files.items()},
            f'statistical-evidence-skill-v{version}.zip': skill}


def require(condition, problem):
    if not condition:
        raise SystemExit(f'Package check failed: {problem}')


def verify(repository_zip, skill_zip):
    with tempfile.TemporaryDirectory() as workspace:
        for package in (repository_zip, skill_zip):
            with zipfile.ZipFile(package) as archive:
                require(archive.testzip() is None, f'{package.name} is damaged')
                archive.extractall(workspace)
        repository = Path(workspace) / 'stat-evidence-ai'
        skill = Path(workspace) / 'statistical-evidence'
        verify_same_skill(repository / SKILL_FOLDER, skill)
        verify_skill_header(skill)
        verify_examples(repository, skill / 'scripts/analyze.py')
        tests = subprocess.run([sys.executable, '-B', '-m', 'unittest', 'discover', '-s', 'tests'],
                               cwd=repository, capture_output=True, text=True)
        require(tests.returncode == 0, 'unit tests fail in the extracted repository\n' + tests.stderr)


def verify_same_skill(in_repository, standalone):
    def contents(folder):
        return {path.relative_to(folder).as_posix(): path.read_bytes()
                for path in folder.rglob('*') if path.is_file()}
    expected = contents(in_repository)
    actual = contents(standalone)
    require(actual.pop('LICENSE.txt', None), 'the skill package has no licence')
    require(actual == expected, 'skill files differ between the packages')


def verify_skill_header(skill):
    """The limits of claude.ai for the name and description of an uploaded skill."""
    header = re.match(r'---\n(.+?)\n---\n', (skill / 'SKILL.md').read_text(encoding='utf-8'), re.DOTALL)
    require(header, 'SKILL.md has no header')
    fields = dict(re.findall(r'^([\w-]+): *(.*)$', header.group(1), re.MULTILINE))
    require(fields.keys() <= ALLOWED_HEADER_FIELDS, 'SKILL.md has an unknown header field')
    require(fields.get('name') == skill.name and re.fullmatch(r'[a-z0-9-]{1,64}', skill.name),
            'the skill name is invalid or differs from its folder')
    require(re.fullmatch(r'[^<>]{1,200}', fields.get('description', '')), 'the skill description is invalid')


def verify_examples(repository, calculator):
    for example, arguments in PUBLISHED_EXAMPLES.items():
        run = subprocess.run([sys.executable, '-I', '-B', str(calculator), *arguments],
                             cwd=repository, capture_output=True, text=True, encoding='utf-8')
        require(run.stdout == (repository / example).read_text(encoding='utf-8'),
                f'{example} is not reproduced')


def main():
    parser = argparse.ArgumentParser(description='Build and verify the release packages')
    parser.add_argument('--commit', default='HEAD')
    parser.add_argument('--output', type=Path, default=REPOSITORY_ROOT / 'dist')
    options = parser.parse_args()
    date = commit_time(options.commit)
    built = {options.output / name: make_zip(files, date)
             for name, files in plan_packages(read_commit(options.commit)).items()}
    for path, content in built.items():
        require(not path.exists() or path.read_bytes() == content,
                f'{path} already exists with other content; move it first')
    options.output.mkdir(parents=True, exist_ok=True)
    for path, content in built.items():
        path.write_bytes(content)
    verify(*built)
    checksums = ''.join(f'{hashlib.sha256(content).hexdigest()}  {path.name}\n'
                        for path, content in built.items())
    (options.output / 'SHA256SUMS.txt').write_text(checksums, encoding='utf-8', newline='\n')
    print(f"Built from commit {git('rev-parse', options.commit).decode().strip()} and verified:")
    print(checksums, end='')


if __name__ == '__main__':
    main()
