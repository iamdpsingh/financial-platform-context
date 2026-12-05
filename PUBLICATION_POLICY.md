# Repository publication and licensing policy

Updated by explicit user instruction on 2026-12-04. The current arrangement supersedes the earlier private-context/separate-component-repository policy.

## Visibility and repository structure

- `iamdpsingh/financial-platform-context` is **public** and owns canonical code for components 01–80 in `components/<slug>/`, alongside shared context.
- Components 81–83 have separate **public** repositories and full standalone-project scope.
- Registry links for 01–80 must open their canonical GitHub folders; links for 81–83 open their project repositories.
- Keep the 78 original repositories public as **archived historical repositories**, with histories preserved. Archive only after the migrated component gates/integrations pass; do not delete the repositories.
- Existing private-context and one-repository-per-component statements in historical evidence describe the earlier arrangement. They do not override this explicit instruction.

No runtime credentials/private datasets may be published. Repository publication does not authorize a public running service or live trading. Do not change unrelated repositories.

## Owner attribution

- Owner and maintainer: **Dhruv Pratap Singh**.
- GitHub: https://github.com/iamdpsingh
- LinkedIn: https://in.linkedin.com/in/dhruvpratapsingh30
- Portfolio: https://iamdpsingh.vercel.app/

These details were verified from the owner's GitHub profile and linked social account. Do not substitute guessed names, URLs, or a private email address. Use the GitHub no-reply address for commits.

## License

Use the **MIT License** (SPDX identifier `MIT`) for the user's original project code and documentation. Copy this repository's LICENSE, preserving the standard permission and warranty paragraphs and updating copyright years as needed. Include the owner's name, GitHub, LinkedIn, and portfolio as informational attribution without adding restrictions to the MIT terms.

Include an owner/license section in every README. Where packaging supports it, declare the author, SPDX license, license file, source repository, and LinkedIn URL in package metadata. Preserve third-party notices and licenses; this project's license does not relicense third-party dependencies, datasets, or vendor content.

## Publication workflow

1. Keep credentials, runtime databases, encryption keys and private data out of committed content/history.
2. Preserve the MIT license and owner attribution in component folders and standalone projects.
3. Verify canonical folder/project links and repository visibility/license. Publish the consolidated repository and three standalone projects as authorized.
4. Record exact source/commands/results and preserve legacy provenance before closing migration or component milestones.
5. Archive the old 78 repositories after successful migration checks, retaining source histories and links to current folders.

The user has explicitly authorized this consolidation, public visibility and conditional legacy archival; do not ask for the same authorization again.

## Additional standalone publication — 2026-12-05

The user explicitly authorized GitHub publication for the eight neutral-name MDP projects and the four new quantitative projects. Publish them as separate public MIT repositories under iamdpsingh, consistent with the existing public standalone-project policy, with source/tests/owner attribution and exact status/evidence. They are independent products reusable by multiple applications; do not prefix their names with arthaventure-. Preserve Git histories and original archived repositories. The neutral twelve-project catalog is STANDALONE_PROJECTS.md; keep current remote URLs and pinned commits there and in the scoped machine registries. This authorization does not publish credentials/private state, run services or grant trading authority.
