#!/bin/bash
# Grana tiktok-klipovi ima samo zadnjih 10 klipova i jedan commit, da repo ne raste.
set -e; cd "$1"; rm -rf .git; git init -q -b tiktok-klipovi; git add -A
git -c user.name=rolaj-tiktok -c user.email='41898282+github-actions[bot]@users.noreply.github.com' commit -qm "TikTok klipovi [skip netlify]"
git push -qf "https://x-access-token:$T@github.com/$GITHUB_REPOSITORY" tiktok-klipovi
