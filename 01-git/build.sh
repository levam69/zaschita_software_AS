#!/usr/bin/env bash
set -euo pipefail
target=${1:-project_name}
mkdir "$target"
cd "$target"
git init -b main
git config user.name "${GIT_AUTHOR_NAME:-Student}"
git config user.email "${GIT_AUTHOR_EMAIL:-student@example.invalid}"
mkdir docs
touch docs/info.txt
printf '# Project Name\n' > README.md
cat > main.py <<'PY'
def main():
    print("Hello, World!")


if __name__ == "__main__":
    main()
PY
git add .
git commit -m 'feat: initial project structure added'
git switch -c feature/add_greeting
cat > main.py <<'PY'
def main(name):
    print(f"Hello, {name}!")


if __name__ == "__main__":
    main("Student")
PY
git commit -am 'feat: add personalized greeting function'
git switch main
git merge feature/add_greeting
git branch -d feature/add_greeting
git switch -c hotfix/readme_update
printf '# Super Project v2.0\n' > README.md
git commit -am 'docs: update title'
git switch main
printf '# Super Project v1.9\n' > README.md
git commit -am 'docs: fix version'
if ! git merge hotfix/readme_update; then
    test "$(git diff --name-only --diff-filter=U)" = README.md
    printf '# Super Project v2.0\n' > README.md
    git add README.md
    git commit -m 'merge: resolve conflict in README'
fi
git switch -c feature/config
printf '[SETTINGS]\ndebug = True\nlanguage = ru\n' > config.ini
git add config.ini
git commit -m 'chore: add config file'
git switch main
git merge --no-ff feature/config -m 'merge: add project configuration'
git branch -d feature/config
python3 main.py
git log --oneline --graph --all
