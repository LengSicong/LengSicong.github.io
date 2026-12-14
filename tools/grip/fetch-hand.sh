#!/bin/bash
# Fetch Sharpa's original W01 files, including its license and attribution.
set -euo pipefail
cd "$(dirname "$0")"
rev=87de65dc893569ea638a69853ef6340008898eb1
source_url="https://raw.githubusercontent.com/sharpa-robotics/sharpa-urdf-usd-xml/$rev"
prefix=wave_01/sharpa_wave_high_fidelity/right_sharpa_wave_high_fidelity
mkdir -p work/v8/right/Mujoco/{meshes,textures}
count=0
while read -r sum file; do
  [[ "$sum" =~ ^[a-f0-9]{64}$ && "$file" =~ ^[a-zA-Z0-9_./-]+$ && "$file" != *..* ]]
  case "$file" in
    LICENSE.txt|NOTICE.txt|README.md) local_path="work/v8/$file" ;;
    "$prefix"/*) local_path="work/v8/right/${file#"$prefix/"}" ;;
    *) echo "Unexpected path in wave.sha256" >&2; exit 1 ;;
  esac
  if ! printf '%s  %s\n' "$sum" "$local_path" | sha256sum -c --status - 2>/dev/null; then
    curl --proto '=https' --retry 3 -fsS "$source_url/$file" -o "$local_path.part"
    printf '%s  %s\n' "$sum" "$local_path.part" | sha256sum -c -
    mv "$local_path.part" "$local_path"
  fi
  count=$((count+1))
done < wave.sha256
[[ $count -eq 126 ]]
printf 'Verified %d Sharpa Wave W01 files at %s\n' "$count" "$rev"
