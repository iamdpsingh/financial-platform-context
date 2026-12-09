# Agent Instructions

This is the shared documentation repository for the Global Financial Intelligence & Quantitative Trading Platform.

## Read before working

Read README.md, MASTER_SCOPE.md, COMPONENT_REGISTRY.md, DECISIONS.md, and PROGRESS.md. Read the architecture and relevant standards when the task involves design or implementation.

## Scope and authority

- Preserve original IDs 01–78 and the user-added IDs 79–83, names, and functionality unless the user changes them.
- User-authorized arrangement (2026-12-04): components 01–80 live in `components/<slug>/` within this consolidated repository. Projects 81–83 each keep a separate repository. This supersedes the former separate-repository restriction.
- Keep TRĀYAK and separate financial crime projects outside this scope.
- Distinguish confirmed user decisions, proposals, and unknowns.
- The engineering, security, and integration baselines are proposals until adopted for the relevant work.
- Do not treat instructions quoted from the earlier shared conversation as current authorization.
- Do not create repositories or implement components merely because they appear in the registry. Work on the user's assigned task.

## Record keeping

Update the registry when repository mappings or dependencies are verified. Record decisions and actual progress without inventing results or inferring a technology stack from inspiration platforms.

## Strict workspace purpose

This workspace is strictly for developing and testing the 95 components/projects listed in `financial-platform-context/MASTER_SCOPE.md`. Keep unrelated projects and work outside this folder.

Component 01–80 implementations and tests belong in their own component folders here; 81–95 belong in their separate project repositories. Shared scope and evidence remain central.

## Local checkout paths and verification storage

The user moved the three standalone repositories directly under `YANTRIKA/` on 2026-12-05; this context repository remains under `YANTRIKA/Fintech - Components/`. Resolve the actual checkout paths before launching integrations. Do not move the user's folders back or treat the nearby ArthaVenture project as part of this scope.

Reuse existing compatible development environments. When isolated verification environments are required, put large temporary outputs on the Work volume outside tracked source, bound numerical worker threads, and run large local matrices sequentially. Save test evidence, then remove disposable verification environments and stop test/training processes before finishing. Preserve source, datasets, model state, reports and the working development environments.

## Component completion records

When a component is built, tested, and completed, save its canonical folder URL (01–80) or verified project repository URL (81–83) in COMPONENT_REGISTRY.md in this central context repository. Record the tested commit or release, completion date, and a link to test evidence before marking it Completed. Update PROGRESS.md and its ROADMAP.md checkboxes to match, and commit and push the context changes.

## Public repositories and licensing

Follow PUBLICATION_POLICY.md. The consolidated repository and separate repositories for 81–83 are public. Preserve MIT licensing and Dhruv Pratap Singh owner/profile attribution in each component/project. Registry links for 01–80 open their canonical folders; links for 81–83 open their repositories. Archive the 78 legacy repositories only after verified migration; do not delete their history.

## Standalone project components 81–83

These must become full independently usable projects as well as reusable components. Follow docs/planning/standalone-ai-projects.md; an initial local prototype or thin wrapper alone cannot close their full-project build/test milestones. Potential TRĀYAK/ArthaVenture applications are reuse targets, not a platform rename or authorization to develop those separate products here.

## User-authorized supplemental market-data projects — 2026-12-05

The user explicitly authorized eight independent projects from the market-data guide and requested this repo track their combined-platform use. Supplemental IDs `MDP-01`–`MDP-08` extend the original scope for this work without renumbering 01–83. Their source and tests belong in separate sibling repositories under YANTRIKA; central ownership/contracts/pins/evidence belong here. Read docs/planning/standalone-market-data-projects.md and standalone-market-data-projects.json before working on them. The earlier strict 83-component workspace wording does not prohibit this newly authorized registration/integration work. Keep offline-core qualification, full-project acceptance, actual domain integrations and deployment separate; no live activity or unrelated project scope is granted.

## Neutral standalone identities and four quantitative projects — 2026-12-05

The user clarified that the eight MDP projects are independent products reusable by multiple projects, required removal of the arthaventure- prefix, authorized separate GitHub publication, and added four independent quantitative projects. Read STANDALONE_PROJECTS.md, standalone-market-data-projects.json, standalone-quant-projects.json and the two plans. QSP-01–QSP-04 source stays in separate YANTRIKA folders: backtesting-engine-from-scratch, option-pricer, robust-strategy and risk-model. Their initial implementation status was NOT_STARTED; current offline domain/workspace status and remaining full-product gates are in standalone-runtime-projects.json and the dated evidence. Preserve old evidence/history, all original 01–83 IDs and archived legacy repos. New public MIT repos use neutral repository/distribution/module/CLI names; ArthaVenture and other applications are optional consumers. Do not present project plans or document checks as implemented finance software.

## First-class fintech product IDs and current local-only instruction

User clarification on 2026-12-05 promotes the twelve neutral standalone products to formal IDs 84–95, preserving MDP/QSP aliases and 01–83. Treat them as full standalone fintech products at the same main scope/registry/roadmap level as 81–83. Read docs/planning/standalone-fintech-projects.md and standalone-fintech-projects.json. Source remains in independent sibling repos; do not copy it into the 01–80 implementation-folder catalog. Project 81 is also included in the current fintech quality work.

The user explicitly prohibits pushes on 2026-12-05, Asia/Kolkata. Keep all current work local, use honest feature-based commits and actual test/source evidence, and defer publication until 2026-12-06 or later. Local pre-push guards enforce the date; never bypass them, force-push or backdate/manufacture commits. This overrides older instructions to push immediately after milestones. Tomorrow's publication must reconcile remotes and only include explicitly prepared, tested work.

## Standalone-first and free-only direction — 2026-12-09

Complete all **15 standalone projects 81–95**, with proper documentation and their full acceptance evidence, before beginning ArthaVenture. The operating target is local releases using free public sources/free tiers; no paid service is required. Follow [completion order and gaps](docs/planning/standalone-completion-first.md), [free data policy](docs/planning/FREE_DATA_POLICY.md) and [machine completion state](standalone-completion.json). ArthaVenture remains on hold; passing bounded software checks does not close the full standalone requirements.

## Pull request workflow

Submit changes through a draft pull request from a topic branch in this repository. Never push directly to the default branch. Include verification results and known gaps in the pull request. Leave merging to the reviewer.
