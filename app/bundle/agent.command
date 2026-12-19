#!/bin/sh
# One task per line through dsh headless. Every task is a fresh session; the model may only write in the folder below.
curl -sf -m 2 http://127.0.0.1:8092/health >/dev/null || { echo "模型還沒就緒，先開 Qwen4.app 等聊天頁出現。"; exit 1; }
mkdir -p "$HOME/Qwen4-workspace" && cd "$HOME/Qwen4-workspace" || exit 1
echo "工作目錄：$PWD。輸入任務後按 Enter，Ctrl-C 離開。"
while printf '> ' && IFS= read -r task; do
  [ -n "$task" ] && "$(dirname "$0")/dsh.sh" headless --permission-mode workspace-write --approval-policy never "$task"
done
