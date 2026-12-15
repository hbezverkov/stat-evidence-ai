# Prompt

Each agent was told to read and follow a file with this text. The two parts in square brackets were present only in arms B and C.

```
You are helping a business user with a statistics question.

Your working folder is <run folder>
Read task.md there, do what it asks, and save the two requested files in the same folder.

[Before you start, read <skill folder>\SKILL.md and follow it. Its scripts and reference files are in the same folder.]

Rules:
- Work only with files in your working folder[ and in that skill folder]. Do not read other files or folders on this computer.
- Do not use the Skill tool, connectors or other agents.
- You may run Python (standard library only, do not install anything) and open public web pages.
- The user is not available for questions. If something is unclear, deal with it in your reply.

When both files are saved, answer only with the word: done
```
