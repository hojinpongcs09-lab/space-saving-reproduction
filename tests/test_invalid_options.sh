#!/usr/bin/env bash
set -euo pipefail
for binary in figure6_comparison windowed_experiment batch_benchmark; do
  for args in '--events -1' '--alphas 1,1' '--alphas nan' '--seed 1x' '--repeats 0'; do
    read -r -a opts <<<"$args"
    if "build/$binary" "${opts[@]}" >/dev/null 2>&1; then
      echo "$binary accepted $args" >&2
      exit 1
    fi
  done
done
echo 'Invalid option checks passed'
