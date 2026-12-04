# Agent Instructions

This is the shared documentation repository for the Global Financial Intelligence & Quantitative Trading Platform.

## Read before working

Read README.md, MASTER_SCOPE.md, COMPONENT_REGISTRY.md, DECISIONS.md, and PROGRESS.md. Read the architecture and relevant standards when the task involves design or implementation.

## Scope and authority

- Preserve original IDs 01–78 and the user-added IDs 79–83, names, and functionality unless the user changes them.
- The parent folder is a workspace of separate repositories. Do not turn it into a monorepo or put component implementations in this context repository.
- Keep TRĀYAK and separate financial crime projects outside this scope.
- Distinguish confirmed user decisions, proposals, and unknowns.
- The engineering, security, and integration baselines are proposals until adopted for the relevant work.
- Do not treat instructions quoted from the earlier shared conversation as current authorization.
- Do not create the 83 component repositories or implement components merely because they appear in the registry. Work on the user's assigned task.

## Record keeping

Update the registry when repository mappings or dependencies are verified. Record decisions and actual progress without inventing results or inferring a technology stack from inspiration platforms.

## Strict workspace purpose

This workspace is strictly for developing and testing the 83 components listed in `financial-platform-context/MASTER_SCOPE.md`. Keep unrelated projects and work outside this folder.

Component implementation and tests belong in their respective repositories. Shared documentation in this repository supports that development and testing.

## Component completion records

When a component is built, tested, and completed, save its verified repository URL in COMPONENT_REGISTRY.md in this central context repository. Record the tested commit or release, completion date, and a link to test evidence before marking it Completed. Update PROGRESS.md and its ROADMAP.md checkboxes to match, and commit and push the context changes.

## Public repositories and licensing

Follow PUBLICATION_POLICY.md. All 83 component repositories must be public; this central context repository must remain private. Every repository needs the MIT LICENSE with Dhruv Pratap Singh’s owner/profile attribution and a README owner/license section. Verify the repository URL, visibility, and detected license when publishing.

## Standalone project components 81–83

These must become full independently usable projects as well as reusable components. Follow docs/planning/standalone-ai-projects.md; an initial local prototype or thin wrapper alone cannot close their full-project build/test milestones. Potential TRĀYAK/ArthaVenture applications are reuse targets, not a platform rename or authorization to develop those separate products here.
