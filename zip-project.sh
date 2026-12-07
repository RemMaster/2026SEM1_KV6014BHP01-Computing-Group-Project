#!/usr/bin/env bash
set -euo pipefail

if (( $# != 0 )); then
    printf 'Usage: bash zip-project.sh (run from inside the project)\n' >&2
    exit 2
fi

root=$(git rev-parse --show-toplevel)
cd -- "$root"
output="../${PWD##*/}.zip"

if [[ -e $output || -L $output ]]; then
    printf 'Archive already exists: %s\n' "$output" >&2
    exit 1
fi

git ls-files -z --cached --others --exclude-standard --deduplicate | {
    files=()
    while IFS= read -r -d '' file; do
        if [[ -f $file && $(realpath -- "$file") == "$PWD/$file" ]]; then
            files+=("$file")
        fi
    done
    if (( ${#files[@]} == 0 )); then
        printf 'No files to archive.\n' >&2
        exit 1
    fi
    zip -q -nw "$output" -- "${files[@]}"
}

printf 'Created %s\n' "$output"
