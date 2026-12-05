# Which of the 35 is actually worth it for MOON-AI — hosted apps only

Decision made for you: **install 3, consider 3, skip 29.** Nothing is installed, nothing was enabled on MOON-AI, and
nothing was changed in the project itself.

Basis: MOON-AI is a Python AI-assistant ecosystem (ruff + mypy + pyrefly + pytest in `.github/workflows/ci.yml`,
CodeQL in `codeql.yml`, Dependabot already configured, Docker in the image, cloud core configured but not deployed).
So the question is not "which apps are popular" but "which gap does the current pipeline leave open".

## Enable (3)

| App | Why it fits MOON-AI | What it needs | Cost |
|---|---|---|---|
| [Snyk](https://github.com/marketplace/snyk) | The biggest gap. CI has lint, types and tests, but no SAST, no dependency vulnerability gate, no container scan for the `Dockerfile`. Dependabot only opens version-bump PRs. | Install on the repo; import the project once; add a `snyk test` step to `ci.yml` if you want the gate to block merges | Free tier for public/OSS; private repos need a paid plan — check before authorizing |
| [CodeRabbit](https://github.com/marketplace/coderabbitai) | Review depth for an AI-heavy codebase: it explains *why*, which is what you want on changes to model/tooling code that ruff and pyrefly cannot judge. | Install, select MOON-AI only, leave auto-review on new PRs; optional `.coderabbit.yaml` to trim noise | Free for public repos; private is per-seat |
| [GitGuardian](https://github.com/marketplace/gitguardian) | `.env` exists locally and key-shaped strings show up in `docs/` and tool code, and nothing in CI scans for secrets. Secret *history* matters here because this repo has accumulated audit and report files. | Install on the repo; turn on secret scanning (push protection if your plan has it) | Free tier for personal accounts; paid for teams |

Optional, each under ten minutes:

- [SonarCloud](https://github.com/marketplace/sonarcloud) — quality gate and coverage, but only once you start
  enforcing a coverage number; free for public projects, paid for private.
- [Pull Request Size](https://github.com/marketplace/pull-request-size) — trivial, free, just shows diff size per PR,
  which is useful on a repo this size; needs only `metadata: read`.
- [Slack for GitHub](https://github.com/marketplace/slack-github) — only if you already use Slack for PR/issue noise.

## Skip (29) — and the reason

- **Already covered:** `depfu` (dependabot.yml exists), `codefactor`, `deepscan` (JS-focused), `azure-pipelines-oauth`
  (duplicate of azure-pipelines), `travis-ci`, `circleci`, `codemagic-ci-cd`, `azure-pipelines`,
  `google-cloud-build` — CI is GitHub Actions and there is no second build target to feed.
- **No infrastructure to attach to:** `aws-connector-for-github`, `azure-boards`, `jira-software-github`, `linear`,
  `linear-code`, `render`, `shopify-online-store`, `datree` (no k8s manifests — Docker only), `todo`,
  `boss-bounty`, `imgbot`, `html-css-to-image`, `vuegg`, `utterances`, `lovablebot`, `opencode-copilot`,
  `octobox`, `ranger`, `launchdarkly-agent`.
  The last three are not repository apps at all: Octobox and Ranger are self-hosted servers, and LaunchDarkly's
  `plugin.json` marks it an agent plugin, not a GitHub App.
- **Wrong fit for the stack:** `codefactor`/`deepscan` (JS), `vuegg` (no Vue frontend),
  `html-css-to-image` (no CSS/image pipeline), `travis-ci`/`circleci` (no need for a second CI).

Every one of the 35 has its verdict and one-line reason in `downloads/index.csv` (new `verdict` + `reason` columns),
so the decision is auditable rather than buried in a chat.

## If you install only one

Snyk. It is the only pick that closes a hole rather than adding a nicety, and it covers Python, the Docker image and
dependencies in one place — the three things this repo has no gate for today.

## What I did not do

No app was authorized, no repository permission was granted, and no file was added to MOON-AI. Enabling is:
open the app's listing → **Install** → choose **Only select repositories** → MOON-AI → review the requested scopes
before approving. If MOON-AI is private, assume Snyk, CodeRabbit and SonarCloud sit on paid tiers and GitGuardian's
free tier may not cover a private repo; verify that before installing.