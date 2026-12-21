#!/bin/bash
# Builds a self-contained Qwen4.app in the project folder: model, engine, Python + basalt, node + dsh,
# billion-context and the scripts in app/bundle. Big files are APFS clones (cp -c), so on this volume the
# app costs almost no extra disk; copied to another volume it is its full size (about 28 GiB).
set -e
cd "$(dirname "$0")/.."
P=$(pwd); APP=$P/Qwen4.app; R=$APP/Contents/Resources
NODE=node-v25.9.0-darwin-arm64        # same version as the node dsh was installed under, so its native modules load
PY=$(dirname "$(dirname "$(realpath basalt/.venv/bin/python)")")
DSH=$(dirname "$(dirname "$(realpath "$(command -v dsh)")")")

# the app itself: a Tauri (Rust) window, source in app/tauri. The bundle is assembled here and not by
# `tauri build`, whose bundler would copy the 26 GiB of weights instead of cloning them.
(cd app/tauri && cargo build --release)
rm -rf "$APP"
mkdir -p "$APP/Contents/MacOS" "$R"/{engine,tok,bili,node/bin,seed/dsh-home/profiles,seed/xdg/config}
cp app/tauri/target/release/qwen4 "$APP/Contents/MacOS/"
cp app/tauri/icons/icon.icns "$R/"
cat > "$APP/Contents/Info.plist" <<'EOF'
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>CFBundleName</key><string>Qwen4</string>
  <key>CFBundleExecutable</key><string>qwen4</string>
  <key>CFBundleIdentifier</key><string>local.qwen4</string>
  <key>CFBundleIconFile</key><string>icon</string>
  <key>CFBundlePackageType</key><string>APPL</string>
  <key>CFBundleShortVersionString</key><string>0.1.0</string>
  <key>CFBundleVersion</key><string>1</string>
  <key>LSMinimumSystemVersion</key><string>13.0</string>
  <key>NSHighResolutionCapable</key><true/>
  <key>NSAppTransportSecurity</key><dict><key>NSAllowsLocalNetworking</key><true/></dict>
</dict></plist>
EOF

# the weights go next to the app's state, not into it (start.sh looks there): signing would hash all 70 GB
M="$HOME/Library/Application Support/Qwen4/models"
mkdir -p "$M/coder"
for f in Swift-Qwen4-35B-A3B-GSQ-RCO-IQ3_S.gguf Swift-Qwen4-35B-A3B-IQ2_XXS-00001-of-00002.gguf Swift-Qwen4-35B-A3B-engram-IQ4_NL.gguf_file; do
  [ -e "$M/$f" ] || cp -c "models/$f" "$M/"
done
for f in models/coder/*.gguf; do [ -e "$M/coder/${f##*/}" ] || cp -c "$f" "$M/coder/"; done
cp -Rc tok/tokenizer "$R/tok/"
cp app/bundle/* "$R/"

# engine: llama-server finds its libraries next to itself, Homebrew's OpenSSL comes along
cp -Rc llama.cpp/build/bin/llama-server llama.cpp/build/bin/lib*.dylib "$R/engine/"
rm "$R/engine/libllama-perplexity-impl.dylib"
cp -c /opt/homebrew/opt/openssl@4/lib/lib{ssl,crypto}.4.dylib "$R/engine/"
chmod u+w "$R"/engine/*
install_name_tool -delete_rpath "$P/llama.cpp/build/bin" -add_rpath @executable_path "$R/engine/llama-server"
for f in "$R"/engine/*; do
  [ -L "$f" ] && continue
  case $f in *libssl*|*libcrypto*) install_name_tool -id "@rpath/$(basename "$f")" "$f";; esac
  for dep in $(otool -L "$f" | awk '/homebrew/ {print $1}'); do
    install_name_tool -change "$dep" "@rpath/$(basename "$dep")" "$f"
  done
  codesign --force -s - "$f" 2>/dev/null
done

# basalt on uv's standalone Python (relocatable), with the venv's packages
cp -Rc "$PY" "$R/python"
cp -Rc basalt/.venv/lib/python3.13/site-packages "$R/site-packages"
rsync -a --exclude .git --exclude .venv --exclude __pycache__ basalt/ "$R/basalt/"

# dsh on the official node build (Homebrew's node is a stub over a dozen shared libraries)
if [ ! -f "app/cache/$NODE/bin/node" ]; then
  curl -fL -o "app/cache/$NODE.tar.xz" "https://nodejs.org/dist/v25.9.0/$NODE.tar.xz"
  curl -fsL https://nodejs.org/dist/v25.9.0/SHASUMS256.txt | grep " $NODE.tar.xz\$" | (cd app/cache && shasum -a 256 -c -)
  tar -xJf "app/cache/$NODE.tar.xz" -C app/cache "$NODE/bin/node"
fi
cp -c "app/cache/$NODE/bin/node" "$R/node/bin/"
cp -Rc "$DSH" "$R/dsh"
# stop a turn after 12 identical tool calls: the plugin only reminds, and a 2-bit model looped 88 times (NOTES.md)
patch -s -d "$R/dsh/node_modules/@deepseek-ai/dsh-repeat-tool-reminder" -p1 < patches/dsh-repeat-tool-stop.patch

# billion-context: the package stays in the app; the dsh profile and the plugin's config are seeded into
# Application Support by dsh.sh, which also makes the three links that register the plugin
cp -Rc bili/node_modules "$R/bili/"
cp -Rc dsh-home/profiles/headless "$R/seed/dsh-home/profiles/"
cp -Rc dsh-home/node_modules "$R/seed/dsh-home/"
cp -Rc bili/xdg/config/billion-context "$R/seed/xdg/config/"
rm -rf "$R/seed/dsh-home/profiles/headless/.plugin-manager"
find "$R/seed" -type l -lname '/*' -delete
sed -i '' "s|$P/dsh-home|@S@/dsh-home|g; s|$P/bili/xdg|@S@/xdg|g" \
  "$R"/seed/dsh-home/profiles/headless/node_modules/{.modules.yaml,.pnpm-workspace-state-v1.json}

# self-check: nothing in the app may point back at this folder or at Homebrew
bad=$(for f in "$R"/engine/* "$R/node/bin/node" "$R/python/bin/python3.13"; do otool -L "$f" | tail -n +2 | grep -E "homebrew|$P" || true; done
      otool -l "$R/engine/llama-server" | grep -E "path .*($P|homebrew)" || true
      find "$APP" -type l -lname '/*')
[ -z "$bad" ] || { echo "not self-contained:"; echo "$bad"; exit 1; }

codesign --force -s - "$APP"
codesign --verify "$APP"
echo "built: $APP"
