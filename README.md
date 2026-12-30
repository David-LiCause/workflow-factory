# Workflow Factory

Live site: [workflow-factory.davidlicause.com](https://workflow-factory.davidlicause.com)

Reusable pattern to set up a software factory for building LangGraph workflows. 

A core challenge in moving to a software factory pattern is deciding where human review is needed in the development process. This repo includes an opinionated pattern for creating a software factory for building LangGraph workflows, based on the following principles:

- Consistent architecture: Every workflow is built the same way, from reusable components and clients.
- Clear review boundaries: There is a clear separation between the parts of the codebase that require human review and the parts that don't.
- Narrow scope for human review: Human review is narrowly scoped to the minimum amount of information required to maintain the codebase.
- Strict conformance tests: Conformance tests are applied through CI/CD checks to ensure that code changes adhere to the intended project structure and avoid drift.

## Workflow Architecture: Overview

Each LangGraph workflow in this repo is structured as follows:

- Workflows: Lightweight orchestration layer that defines the graph (state, nodes and edges) and any workflow-specific logic, and calls components and clients for everything else.
- Components: Modular, reusable components containing the logic for a single node in the workflow, structured as Python functions.
- Clients: Modular, reusable clients that connect to outside systems, such as LLMs or databases, structured as Python classes.

## Workflow Architecture: Boundary for Human Review

Every workflow, component and client has a clear boundary for human review. The scope of human review is kept intentionally narrow, and focused on alignment of product intent, eval metrics, cost metrics, and test coverage. The code and tests within each workflow/component/client are built and maintained by AI.

![Human vs AI scope](docs/images/human-vs-ai-scope.svg)

## Software Factory Development Process

Simple software factory development process that uses Claude Scheduled Tasks, Claude Skills, GitHub Issue templates, and GitHub Actions.

### 1. Human: Define scope

Run the `create-prd-and-tdd` skill, which interviews the human to create a product requirements doc and technical design doc:

1. **Product requirements doc:** Create the PRD, saved as a parent GitHub issue.
2. **Technical design doc:** Align on the high-level technical implementation.
3. **Create tickets:** Use templatized GitHub issues to scope the work into individual tasks.

### 2. AI: Complete scoped work

A Claude Scheduled Task runs the `build-next-issue` skill on a schedule, which completes the work for one scoped ticket:

1. **Select the highest-priority task:** Look through the open PRs and issues. Revise an existing PR if a human has requested changes, otherwise pick up the next open issue tagged as `[AI]`.
2. **Run the relevant skill:** Determine the scope of the ticket, match it to a use case, and run the relevant skill for that use case (eg `create-component`, `revise-component`, `create-workflow` or `revise-workflow`)
3. **Open a pull request:** Open a PR for human review.
4. **Fix CI/CD issues:** Monitor the CI/CD checks on the PR and resolve any issues that come up, including linting, unit tests, and conformance/standards tests.

### 3. Human: Review and merge

Review the PR, focusing on the human scope defined above:

1. **Review the PR:** Review the templatized PR and check that the scope of the work aligns with the intended product changes. Then review the eval metrics, cost metrics and test coverage.
2. **Manual gate for protected files:** Manually approve any change to the files that define the project structure, such as standards, skills and CI/CD checks.
3. **Merge the PR:** Merge the changes after the scoped review.
