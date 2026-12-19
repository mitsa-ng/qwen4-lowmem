# Source this: every tool keeps its state inside the project folder, nothing under ~/.dsh or ~/.config.
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]:-$0}")" && pwd)"
export DSH_HOME="$ROOT/dsh-home"
export XDG_CONFIG_HOME="$ROOT/bili/xdg/config" XDG_DATA_HOME="$ROOT/bili/xdg/data" XDG_STATE_HOME="$ROOT/bili/xdg/state"
export BASALT_API_KEY=local
export PATH="$ROOT/bili/node_modules/.bin:$PATH"
