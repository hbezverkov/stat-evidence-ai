# Installation guide

The menu names come from Claude's help pages on [using skills](https://support.claude.com/en/articles/12512180-use-skills-in-claude) and [creating custom skills](https://support.claude.com/en/articles/12512198-how-to-create-custom-skills), read on 2026-12-14. They can change.

## 1. Get the package

You need `statistical-evidence-skill-v0.2.0.zip`. Do not unpack it.

- Download it from the [v0.2.0 release](https://github.com/hbezverkov/stat-evidence-ai/releases/tag/v0.2.0). Its SHA-256 is `ea6a10048bfeef52201b30e061729494e28c19bc6e5afd982be7019bcbc5dbb8`.
- Or build it from this repository: `python tools/build_packages.py`. The file is then in `dist/`. A build from another commit has another checksum, because the files carry the date of the commit.

Compare the checksum with `SHA256SUMS.txt`. In PowerShell:

```powershell
Get-FileHash .\statistical-evidence-skill-v0.2.0.zip
```

## 2. Prepare claude.ai

1. Open **Settings > Capabilities** and turn on **Code execution and file creation**. The skill needs it to run the calculator. In a Team or Enterprise plan, an owner must allow it.
2. If an older version of `statistical-evidence` is installed, turn it off first. Otherwise Claude can use the old one. The help pages do not say what happens when two skills have the same name.

## 3. Upload the skill

1. Click **Plugins** in the sidebar.
2. Click **Add**, then **Upload plugin**.
3. Choose the ZIP file.

If your sidebar shows **Customize** instead: open **Customize > Skills**, click **+**, then **Create skill**, then **Upload a skill**.

Make sure that the new skill is turned on.

## 4. Check the version

Start a new chat and send:

```text
Use the statistical-evidence skill. Run its calculator with --version and show me the line it prints.
```

The answer must contain `StatEvidence AI 0.2.0`. v0.1.0 does not know this option and gives an error. If you see that, the old version is still active.

The [acceptance test](../evaluation/acceptance-v0.2.0/README.md) checks the installation more thoroughly.

## Update or remove

In **Customize > Skills**, open the skill. The switch turns it off. The **...** menu next to it has **Download** and **Delete**. Download the old version before you delete it if you may want it back.

## Claude Code

Open this repository as a project. Claude Code finds the skill in `.claude/skills`. To use it in another project, copy the folder `statistical-evidence` from the ZIP file into that project's `.claude/skills`.

## What the skill can access

The calculator needs only Python 3.10 or later; it is tested on Python 3.10 to 3.14, and later versions have not been tested. It has no dependencies, uses no network and stores nothing. The files you attach are processed by Claude under the terms of your plan, so do not attach data that you may not share with it.
