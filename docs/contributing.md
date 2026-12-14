# Writing commits and pull requests

Use a clean subject starting with an action verb. Put Why, How and Tags in the commit body, with short useful answers. The standard applies to new commits; it does not rewrite history or change previously approved exact messages.

## Commit editor setup

From this repository's root, opt in for this clone:

```sh
git config --local commit.template .github/commit-template.txt
```

This changes only this clone's `.git/config`. It is not automatic on clone and does not set a global preference. Run `git commit` without `-m` to open the editor with the template. Replace Subject and answer each field. Remove prompts and comments from the finished message. A command-line message, GitHub web commit or squash-merge editor can bypass the template; the writing standard still applies. The commit template is optional; CI still checks commit identity.

To see the saved setting:

```sh
git config --local --get commit.template
```

To undo this setting, first note any earlier value you want to restore. If this setup created it, remove it:

```sh
git config --local --unset commit.template
```

## Pull request descriptions

Use the repository's pull request template: explain the change, select all applicable classes, and answer Behavior, Protection, Gates and Description. No Class Needed cannot be combined with another class. The description checker verifies this shape, not whether the answers are true.

The checker accepts main-target PRs only. It rejects fenced code, indented code, HTML elements and nested headings in the description. Use plain paragraphs and the provided section/question labels. Multiple open PRs with the same head SHA are refused. It reads trusted main files and PR metadata, never runs code from a PR head, and writes the `PR description` commit status.

A status is attached to a commit, not atomically to one version of a PR body. A body edit leaves the commit unchanged. API errors, status-write failures or another PR opening during the final check can leave an old green result. Before every merge, re-read the current body and head, confirm the record and paths, all required checks, and that no other open PR shares the head. Stop on drift or uncertainty. This is a structural helper plus live review, not race-free automatic enforcement and not a truth checker.

The PR description adapter compares changed paths when it checks that the PR
snapshot stayed stable. The structural checker validates only the description
and template; it does not use changed paths to choose a class or grade answers.

## Landing a pull request

Keep main linear. Land changes from local Git, not GitHub's merge button, so the commit that passed its checks is the commit main records. Never force-push or rewrite the original branch. In both paths, land only the exact approved commit after its required checks pass and the commit identity checks confirm the expected author and committer. Push the verified full commit SHA, not a movable branch name; a plain push refuses a non-fast-forward, so it stops if main advanced incompatibly.

### Branch current with main

Confirm the pull request's head commit is the one that passed its required checks, then fetch and confirm main can still fast-forward to it:

```sh
git fetch origin && git merge-base --is-ancestor origin/main <head-commit-sha>
```

If the ancestry check fails, main moved; use the staging path below. Otherwise fetch, re-check and push that exact commit in one step, so the push runs only against freshly fetched refs:

```sh
git fetch origin && git merge-base --is-ancestor origin/main <head-commit-sha> && git push origin <head-commit-sha>:refs/heads/main
```

Confirm main now points at the same commit with `git ls-remote origin main`, and that the required checks pass on that exact main commit. GitHub marks the pull request Merged when its head commit lands on main.

### Branch behind main

When main has moved ahead since the pull request's branch was cut, stage the change as one new commit on current main, from the reviewed original head commit:

```sh
git fetch origin
git switch -c merge/<pr-number> origin/main
git merge --squash <original-head-sha>
```

Resolve any conflicts and verify the staged diff is exactly the approved change, then commit with the repository's commit message standard. The new commit is the exact commit to land: review its diff, author and committer, push the staging branch, and open a landing pull request with the repository's template, naming the pull request it lands. The landing pull request gets the same review and required checks as any other, now bound to the new commit.

When those checks pass, fetch, re-check and push the verified new commit in one step:

```sh
git fetch origin && git merge-base --is-ancestor origin/main <landing-commit-sha> && git push origin <landing-commit-sha>:refs/heads/main
```

If the ancestry check fails, main moved again; restage from the new tip instead of pushing. Confirm main now points at the same commit with `git ls-remote origin main`, and that the required checks pass on that exact main commit. GitHub marks the landing pull request Merged. Comment the landed commit and a link to the landing pull request on the original pull request and close it; the original never shows Merged, because its own commits do not land. Delete the staging branch once the landing pull request is merged; delete the original branch once its pull request is closed, since its change has landed through the new commit.
