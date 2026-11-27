# Conventional Commits & Quality Standards

Standards for commit messages across all repositories in the ecosystem.

## 1. Commit Types
- `feat`: A new feature or capability.
- `fix`: A bug fix.
- `docs`: Documentation changes only.
- `style`: Formatting, missing semicolons, whitespace (no code change).
- `refactor`: Refactoring production code without changing behavior.
- `perf`: Code change that improves execution speed or memory usage.
- `test`: Adding or correcting unit/integration tests.
- `build`: Build system or external dependency changes.
- `ci`: CI configuration files and scripts.
- `chore`: Maintenance tasks, repo hygiene, gitignore.

## 2. Human Writer Anti-Slop in Commits
- Prohibited buzzwords: *enhance*, *bolster*, *foster*, *streamline*, *crucial update*, *pivotal refactor*.
- Be direct and specific: `fix(auth): handle expired refresh token` instead of `feat(auth): enhance security and improve user experience`.

## 3. Atomicity & Breaking Changes
- One concern per commit. Do not combine database schema migrations with UI styling.
- Breaking changes must include `!` after the type/scope (e.g. `feat(api)!: remove v1 endpoints`) and a `BREAKING CHANGE:` footer.
