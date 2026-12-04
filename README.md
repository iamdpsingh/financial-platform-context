# Financial Platform Context

Shared context for the Global Financial Intelligence & Quantitative Trading Platform.

## Confirmed repository arrangement

The parent `Fintech - Components/` folder is the local workspace. Each of the 83 components will have its own separate repository. This repository holds shared documentation, not the component implementations.

Canonical remote: https://github.com/iamdpsingh/financial-platform-context.git

## Context documents

- [Master scope](MASTER_SCOPE.md): authoritative component IDs, names, functionality, domains, and inspiration.
- [Additional source repositories](MASTER_SCOPE.md#additional-source-repositories): FinceptTerminal, Machine Learning for Trading, and Awesome Quant for inspiration and research.
- [Supplied quantitative ML/AI notes](docs/research/quantitative-ml-reference-2026-12-04.md): retained guidance for relevant future component/project development, including additions 79/80.
- [Platform vision](PLATFORM_VISION.md): purpose and scope boundaries.
- [Standalone AI project requirements](docs/planning/standalone-ai-projects.md): full-project scope and acceptance for 81–83.
- [Component registry](COMPONENT_REGISTRY.md): repository mappings, dependencies, and status.
- [Architecture](ARCHITECTURE.md): confirmed boundaries and open design questions.
- [Engineering standards](ENGINEERING_STANDARDS.md) and [security standards](SECURITY_STANDARDS.md): proposed baselines.
- [Integration standards](INTEGRATION_STANDARDS.md): proposed contract practices and context distribution options.
- [Roadmap](ROADMAP.md): all 83 components with a proposed build order and individual build-and-test checklists.
- [Decisions](DECISIONS.md): confirmed decisions and pending proposals.
- [Progress](PROGRESS.md): evidence-based development status.
- [Agent instructions](AGENTS.md): guidance for work in this repository.
- [Publication policy](PUBLICATION_POLICY.md): public repository visibility, MIT licensing, and owner attribution for all components.

Only the component list and inspiration were retained from the pasted master document. Other design details in that document or the shared chat are not automatically accepted decisions. New recommendations here are explicitly marked as proposals.

## Strict workspace purpose

This workspace is strictly for developing and testing the 83 components listed in `financial-platform-context/MASTER_SCOPE.md`. Keep unrelated projects and work outside this folder.

Component implementation and tests belong in their respective repositories. Shared documentation in this repository supports that development and testing.

## Current implementation status

**78/83 local v0.1 releases completed; 5 not started:** IDs 79–83 have no repositories or test evidence yet. The three newest additions—Self-Improving AI Trading Agent (81), Advanced RAG System (82), and Autonomous Research AI System (83)—must also be full standalone industrial projects under [their project requirements](docs/planning/standalone-ai-projects.md). Prior all-component verification covers original IDs 01–78 only. All original component IDs now have separate public MIT repositories, documented contracts and tested source/evidence commits in the [registry](COMPONENT_REGISTRY.md). [Final batch](docs/verification/final-fifteen-components/REPORT.md) adds 123 tests, actual all-component research/paper/scenario/command-centre verification and desktop/mobile browser checks. [Current hardening verification](docs/verification/all-component-hardening-2026-12-04/REPORT.md) freshly reruns every repository: 1,020 tests per Python version (3.12/3.13), 2,040 executions, six regressions and four repaired defects, with full component gates and actual integration/browser checks. Full master-feature coverage, externally validated model skill/calibration, broader service integration and production deployment remain separate milestones. The shared context repository remains private.

## Owner and license

Owned and maintained by **Dhruv Pratap Singh**.

- [GitHub](https://github.com/iamdpsingh)
- [LinkedIn](https://in.linkedin.com/in/dhruvpratapsingh30)
- [Portfolio](https://iamdpsingh.vercel.app/)

Licensed under the [MIT License](LICENSE). Owner and profile details are informational attribution, not extra license conditions. Third-party dependencies retain their own licenses.

## Repository visibility

This central context repository is **private**. The 78 existing component repositories are **public**; the five planned additions must also be public when created. See PUBLICATION_POLICY.md for the standing rule.
