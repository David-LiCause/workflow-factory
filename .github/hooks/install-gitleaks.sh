#!/bin/sh
# Installs gitleaks in ~/.local/bin, on GitHub Actions and in Claude Code cloud sessions.
# To update it, change the version and both checksums, which are in the release's checksums.txt.
set -eu
VERSION=8.30.1
case "$(uname -s)-$(uname -m)" in
  Linux-x86_64)
    build=linux_x64
    sum=551f6fc83ea457d62a0d98237cbad105af8d557003051f41f3e7ca7b3f2470eb
    ;;
  Linux-aarch64)
    build=linux_arm64
    sum=e4a487ee7ccd7d3a7f7ec08657610aa3606637dab924210b3aee62570fb4b080
    ;;
  *)
    echo "There's no pinned gitleaks for this machine. On a Mac: brew install gitleaks" >&2
    exit 1
    ;;
esac

bin="$HOME/.local/bin"
if [ "$("$bin/gitleaks" version 2>/dev/null)" = "$VERSION" ]; then exit 0; fi

# The temporary folder is left behind: both kinds of machine are thrown away after use.
folder=$(mktemp -d)
file="gitleaks_${VERSION}_$build.tar.gz"
curl --fail --silent --show-error --location --retry 2 --max-time 60 --output "$folder/$file" \
  "https://github.com/gitleaks/gitleaks/releases/download/v$VERSION/$file"
echo "$sum  $folder/$file" | sha256sum --check --quiet
tar -xzf "$folder/$file" -C "$folder" gitleaks
mkdir -p "$bin"
mv "$folder/gitleaks" "$bin/gitleaks"
