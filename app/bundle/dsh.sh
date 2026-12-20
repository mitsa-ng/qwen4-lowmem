#!/bin/sh
# The bundled dsh with the billion-context plugin, pointed at the bundled model (the app must be running).
# usage: dsh.sh headless --permission-mode workspace-write --approval-policy never "task"
R="$(cd "$(dirname "$0")" && pwd)"
S="$HOME/Library/Application Support/Qwen4"
if [ ! -d "$S/dsh-home" ]; then      # first run: the profile and the plugin's config are state, the app stays read-only
  mkdir -p "$S" && cp -Rc "$R/seed/dsh-home" "$R/seed/xdg" "$S/" || exit 1
  # pnpm's install state records where the profile lives
  sed -i '' "s|@S@|$S|g" "$S"/dsh-home/profiles/headless/node_modules/.modules.yaml \
    "$S"/dsh-home/profiles/headless/node_modules/.pnpm-workspace-state-v1.json
fi
# the web profile is the headless one (local model, billion-context) with dsh's browser UI in place of headless
P="$S/dsh-home/profiles"
if [ ! -d "$P/web" ]; then
  cp -Rc "$P/headless" "$P/web" && sed -i '' 's/dsh-profile-headless/dsh-profile-web/; s|"@deepseek-ai/dsh-headless"|"@deepseek-ai/dsh-web-app"|' "$P/web/package.json" || exit 1
fi
# the plugin is registered as three links into the app, and the app may have been moved
for l in bundle:dsh-native-client gate:dsh-compaction-gate index:dsh-native; do
  ln -sf "$R/bili/node_modules/billion-context/dist/agent/${l#*:}.js" "$S/dsh-home/node_modules/billion-context/${l%%:*}.js"
done
# the toolbox skill tells the model about websearch and askmodel, which sit next to this script
mkdir -p "$S/dsh-home/skills" && ln -sf "$R/qwen4-toolbox.md" "$S/dsh-home/skills/"
export DSH_HOME="$S/dsh-home" BASALT_API_KEY=local
export XDG_CONFIG_HOME="$S/xdg/config" XDG_DATA_HOME="$S/xdg/data" XDG_STATE_HOME="$S/xdg/state"
export PATH="$R/node/bin:$R/bili/node_modules/.bin:$PATH:$R"
exec "$R/node/bin/node" "$R/dsh/lib/bin.js" "$@"
