# Contributing Guide

This guide describes how the team works with Git and GitHub: when to create a branch, what a good commit and
pull request (PR) look like, how to review, and when a PR may be merged. The goal is simple: `main` always
runs, and every change in it has been seen by at least two people.

## Principles

- **`main` is always stable.** It must install, pass the tests, and run the app. Streamlit Community Cloud
  deploys straight from `main`.
- **Every change goes through a PR.** Nothing is committed directly to `main`, not even small changes.
- **One PR, one purpose.** Bug fixes, new features, and documentation clean-ups go in separate PRs so they
  are easy to review and easy to revert.
- **Authors do not review or merge their own PRs.**

## Branches

- Always branch from the latest `main` (`git switch main`, `git pull`, then `git switch -c ...`).
- Name branches `type/short-description` in lower case with hyphens, for example `fix/phone-masking`.

  | Prefix | For |
  |---|---|
  | `feat/` | new features |
  | `fix/` | bug fixes |
  | `ui/` | dashboard layout and wording |
  | `test/` | tests and their results |
  | `eval/` | evaluations (traceability, kappa, UAT) |
  | `docs/` | documentation |

- Keep branches short-lived. Try to open and merge a PR within one or two days. The longer a branch stays
  open, the further it falls behind `main` and the more conflicts it gets.
- If `main` changes while you are still working, bring those changes into your branch with
  `git pull origin main` and run the tests again. Never `push --force` to a branch someone is reviewing.
- Delete the branch after it is merged.

## Commits

- One commit holds one complete change that still runs. Avoid commits such as "WIP" or "fix again"; tidy
  them up before pushing.
- Write commit messages in English, start with an imperative verb, and say what changed and why, for example
  `Mask phone numbers only when they have at least nine digits`. Avoid messages such as `update` or `fix bug`.
- Never commit:
  - API keys or `.streamlit/secrets.toml`
  - zip files, temporary results, the `cache/` folder, or the `.venv/` folder
  - real personal data (CVs of real people)
- Use the email of your GitHub account in `git config user.email` so commits show up on your profile.

## Pull requests

- **Check your own work first.** Before asking for a review, open the **Files changed** tab and read your
  changes again. Make sure `py -m pytest -q` passes when the PR changes code.
- **Smaller is better.** A PR that can be read in 15 minutes gets a careful review. A very large PR tends to
  be approved without being read.
- The **title** follows the commit message style. The **description** answers four questions:
  1. What changed.
  2. Why it had to change.
  3. How the reviewer can check it (commands, a sample CV, or screenshots for layout changes).
  4. What it changes in the report, for example numbers or tables that change with it.
- Use a **draft PR** for unfinished work you want to show early.
- Pick the reviewer who knows the changed part best.

## Reviews

A review is meant to find problems before they reach `main`, not just to give approval.

- **Respond within 24 hours.** If you cannot, tell the author.
- **What to check:**
  - the change is correct and matches the PR description
  - the tests pass, and behaviour changes have been tried out (run the app or the script)
  - result numbers match what is reported
  - there are no API keys, personal data, or unnecessary files
  - names and comments are easy for other members to understand
- **Write clear and polite comments.** Criticise the code, not the person. Separate comments that must be
  fixed from optional suggestions; start optional ones with `nit:`.
- **Choose the right decision:** *Approve* when it is ready to merge, *Request changes* when something must be
  fixed, and *Comment* when you only have a question.
- **The author answers every comment.** Fix things with new commits on the same branch (the PR updates
  itself) and reply to the comment. The reviewer marks the comment as *resolved*.

## Merging

- Merge only when:
  - at least one other member has approved
  - no *Request changes* review is still open
  - the tests pass and there are no conflicts
- The reviewer who approved clicks **Merge pull request**.
- Use **Create a merge commit** so every member's commit history stays visible, then delete the branch.
- After a merge, everyone runs `git switch main` and `git pull` before starting the next task.

## Conflicts

- Resolve conflicts on your own branch, never on `main`.
- Get the latest `main` with `git pull origin main`, choose the right content in every block marked from
  `<<<<<<<` to `>>>>>>>`, remove the markers, run the tests, then commit and push.
- If a conflict touches a part someone else owns, ask them before choosing.

## Steps for each task

1. **Get the latest `main`.**
   ```bat
   git switch main
   git pull
   ```

2. **Create a branch for your task.**
   ```bat
   git switch -c fix/phone-masking
   ```

3. **Work, and commit in small steps.**
   ```bat
   git status
   git add path/to/file
   git commit -m "Mask phone numbers only when they have at least nine digits"
   ```

4. **Run the tests if you changed code.**
   ```bat
   py -m pytest -q
   ```

5. **Push your branch.**
   ```bat
   git push -u origin fix/phone-masking
   ```

6. **Open a pull request.** Open the repo on GitHub, click **Compare & pull request**, fill in the title and
   description as described under Pull requests, and pick a reviewer. If the GitHub CLI is installed and
   logged in:
   ```bat
   gh pr create --base main --title "Mask phone numbers only when they have at least nine digits" --reviewer reviewer-username
   ```

7. **Fix what the reviewer asks for.** Commit again on the same branch and push; the PR updates itself.
   ```bat
   git add path/to/file
   git commit -m "Keep year ranges such as 2015-2019 unmasked"
   git push
   ```

8. **After the merge**, clean up the branch on your laptop.
   ```bat
   git switch main
   git pull
   git branch -d fix/phone-masking
   ```

9. **If there is a conflict** with `main`:
   ```bat
   git switch fix/phone-masking
   git pull origin main
   rem fix the files marked as conflicting, then:
   git add fixed-file
   git commit -m "Resolve merge conflict with main"
   git push
   ```

## Setting up

Use a virtual environment so the project's packages do not clash with packages from other projects:

```bat
git clone https://github.com/RichieDarrian/cv-screening-models.git
cd cv-screening-models
py -m venv .venv
.venv\Scripts\activate
py -m pip install -r requirements-dev.txt
py -c "import nltk; nltk.download('stopwords')"
```

Run `.venv\Scripts\activate` again in every new terminal before working on the project.

The LLM key is kept in `.streamlit/secrets.toml`. Copy it from `.streamlit/secrets.toml.example` and never
commit it.
