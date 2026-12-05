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

This workspace is strictly for developing and testing the 83 components listed in `financial-platform-context/MASTER_SCOPE.md`. Keep unrelated projects and work outside this folder.

Component 01–80 implementations and tests belong in their own component folders here; 81–83 belong in their separate project repositories. Shared scope and evidence remain central.

## Local checkout paths and verification storage

The user moved the three standalone repositories directly under `YANTRIKA/` on 2026-12-05; this context repository remains under `YANTRIKA/Fintech - Components/`. Resolve the actual checkout paths before launching integrations. Do not move the user's folders back or treat the nearby ArthaVenture project as part of this scope.

Reuse existing compatible development environments. When isolated verification environments are required, put large temporary outputs on the Work volume outside tracked source, bound numerical worker threads, and run large local matrices sequentially. Save test evidence, then remove disposable verification environments and stop test/training processes before finishing. Preserve source, datasets, model state, reports and the working development environments.

## Component completion records

When a component is built, tested, and completed, save its canonical folder URL (01–80) or verified project repository URL (81–83) in COMPONENT_REGISTRY.md in this central context repository. Record the tested commit or release, completion date, and a link to test evidence before marking it Completed. Update PROGRESS.md and its ROADMAP.md checkboxes to match, and commit and push the context changes.

## Public repositories and licensing

Follow PUBLICATION_POLICY.md. The consolidated repository and separate repositories for 81–83 are public. Preserve MIT licensing and Dhruv Pratap Singh owner/profile attribution in each component/project. Registry links for 01–80 open their canonical folders; links for 81–83 open their repositories. Archive the 78 legacy repositories only after verified migration; do not delete their history.

## Standalone project components 81–83

These must become full independently usable projects as well as reusable components. Follow docs/planning/standalone-ai-projects.md; an initial local prototype or thin wrapper alone cannot close their full-project build/test milestones. Potential TRĀYAK/ArthaVenture applications are reuse targets, not a platform rename or authorization to develop those separate products here.
