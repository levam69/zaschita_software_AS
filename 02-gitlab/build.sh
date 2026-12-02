#!/usr/bin/env bash
set -euo pipefail
target=${1:-test-project}
mkdir "$target"
cd "$target"
git init -b main
git config user.name "${GIT_AUTHOR_NAME:-Student}"
git config user.email "${GIT_AUTHOR_EMAIL:-student@example.invalid}"
printf '# Test Project\n' > README.md
git add README.md
git commit -m 'Initial commit'
printf 'Hello from GitLab!\n' > hello.txt
git add hello.txt
git commit -m 'feat: add hello.txt'
cat > .gitlab-ci.yml <<'YAML'
stages: [test]
job1:
  stage: test
  image: alpine:3.22
  tags: [linux]
  script:
    - echo "CI/CD is working!"
YAML
git add .gitlab-ci.yml
git commit -m 'ci: add test pipeline'
git switch -c feature/update-readme
printf '\n## About this project\n\nGitLab Runner smoke test.\n' >> README.md
git commit -am 'docs: add About this project section'
git switch main
