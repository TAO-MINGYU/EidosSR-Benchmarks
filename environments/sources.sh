#!/usr/bin/env bash
# Run at the repository root. Download only the requested dependency.
set -euo pipefail
mkdir -p sources
case "$1" in
  dsr) name=dsr-pytorch; url=https://github.com/dso-org/deep-symbolic-optimization-pytorch; rev=85f88faf3ff95636f0011764b30e13f7bb82b54c ;;
  tf4sr) name=tf4sr; url=https://github.com/omron-sinicx/transformer4sr; rev=2cd6748ba3a848b09ac2d06a78045dac32e7b083 ;;
  ai_feynman_2) name=ai-feynman; url=https://github.com/SJ001/AI-Feynman; rev=a05bc4a5be23d6eb3e1d0b2f7eb1ab5b78a920ad ;;
  *) echo "Expected dsr, tf4sr or ai_feynman_2" >&2; exit 2 ;;
esac
dest="sources/$name"
if [ ! -e "$dest" ]; then
  git clone --no-checkout "$url" "$dest"
  git -C "$dest" checkout --detach "$rev"
fi
test "$(git -C "$dest" rev-parse HEAD)" = "$rev"
if [ "$name" = tf4sr ]; then
  echo "d6fa1d8c04b09803d51199e8f9671d6676d89bd72326e849d3f13a2c2d64032a  $dest/best_model_weights/mix_label_smoothing/model_weights.pt" | sha256sum -c -
fi
if [ "$name" = ai-feynman ]; then
  python -m pip install --no-deps --no-build-isolation "$dest"
fi
