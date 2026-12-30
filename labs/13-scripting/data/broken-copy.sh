#!/usr/bin/env bash
set -euo pipefail

# Broken copy script: copies all .txt files from $1 to $2 and prints the count.
# Bugs: unquoted variables break on spaces, unset PREFIX triggers set -u,
# and destination directory may not exist yet.

src=$1
dst=$2
tag=$PREFIX

count=0
for f in $src/*.txt; do
  cp $f $dst/
  count=$((count + 1))
done

echo $count
