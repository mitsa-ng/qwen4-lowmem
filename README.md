# qwen4-lowmem

在一台 M2 / 24 GB 的 MacBook Air 上跑 Swift-Qwen4-35B-A3B（3-bit GGUF），接上 basalt、dsh 和 billion-context，並打包成一個 Tauri App。量測方法和結果在 [REPORT.md](REPORT.md)，過程筆記在 [NOTES.md](NOTES.md)。

這個倉庫是為那一台機器做的。App 只有 ad-hoc 簽章，沒有在別的機器上試過。

## 這裡有什麼

| 路徑 | 內容 |
|---|---|
| `start.sh` `stop.sh` `env.sh` | 從專案資料夾啟動 llama.cpp＋basalt |
| `app/tauri` | App 本體（Rust），視窗顯示 basalt 的聊天介面 |
| `app/bundle` | 包進 App 的啟動腳本和 dsh 包裝 |
| `app/build.sh` | 組出自帶模型和引擎的 `Qwen4.app` |
| `ladder/` | 記憶體階梯、路由軌跡重放、perplexity 的腳本和原始輸出 |
| `eval/` | 能力題組、評分結果 |
| `patches/` | basalt 的兩個本機 commit（llama.cpp 當引擎） |
| `dsh-home/` `bili/` | dsh 設定檔和 billion-context 的設定 |

## 模型

模型檔超過 GitHub 單檔上限，切成每塊 1.9 GiB 放在 release `models`。原始來源是 Hugging Face 的 `ukisai/Swift-Qwen4-35B-A3B-GGUF`。

```sh
gh release download models -D models -p '*.part-*' -p SHA256SUMS.parts
cd models
cat Swift-Qwen4-35B-A3B-GSQ-RCO-IQ3_S.gguf.part-* > Swift-Qwen4-35B-A3B-GSQ-RCO-IQ3_S.gguf
cat Swift-Qwen4-35B-A3B-engram-IQ4_NL.gguf_file.part-* > Swift-Qwen4-35B-A3B-engram-IQ4_NL.gguf_file
shasum -a 256 -c SHA256SUMS.parts      # 檢查兩個合併後的檔案
rm *.part-*
# 「12 GiB」模式用的 2-bit 檔（11.06 GiB，不在 release 裡）：
curl -LO https://huggingface.co/ukisai/Swift-Qwen4-35B-A3B-GGUF/resolve/main/IQ2_XXS/Swift-Qwen4-35B-A3B-IQ2_XXS-00001-of-00002.gguf
# 「寫代碼」模式的無審查 Qwen3.8-Flash-Next Coder（兩個檔共 58.7 GB）：
mkdir -p coder && B=https://huggingface.co/Abiray/Qwen3.8-Flash-Next-Orca-Abliterated-GSQ-RCO-Coder-GGUF/resolve/main/IQ1_M
curl -L -o coder/Qwen3.8-Flash-Next-Orca-Abliterated-Coder-IQ1_M-00001-of-00002.gguf $B/Qwen3.8-Flash-Next-GSQ-RCO-IQ1_M-00001-of-00002.gguf
curl -L -o coder/Qwen3.8-Flash-Next-GSQ-RCO-IQ1_M-00002-of-00002.gguf $B/Qwen3.8-Flash-Next-GSQ-RCO-IQ1_M-00002-of-00002.gguf
```

## App

release `app` 有 `Qwen4-app-without-models.tar.gz`：引擎、Python＋basalt、node＋dsh、billion-context，不含模型。視窗有兩頁：⌘1 DeepSeek Harness 自己的網頁介面（dsh web 直接接本機模型；billion-context 只留在 dsh.sh headless，因為它中途重編號會讓 llama.cpp 整段重讀），⌘2 basalt 的聊天與監控。dsh 預設「完全權限」（bash 不設沙箱、不逐條確認，可操作 App），並帶 skill `qwen4-toolbox`：`websearch`（免金鑰搜尋）、`askmodel`（透過本機 `~/.dsh` 呼叫免費雲端模型）、什麼任務用什麼工具／網站。

```sh
gh release download app -p '*.tar.gz' && tar -xzf Qwen4-app-without-models.tar.gz
# 模型放在 App 外面（App 只找這裡），簽名才不用掃 70 GB
M="$HOME/Library/Application Support/Qwen4/models"; mkdir -p "$M"
cp -c models/Swift-Qwen4-35B-A3B-GSQ-RCO-IQ3_S.gguf models/Swift-Qwen4-35B-A3B-IQ2_XXS-00001-of-00002.gguf models/Swift-Qwen4-35B-A3B-engram-IQ4_NL.gguf_file "$M/"
cp -Rc models/coder "$M/"
# 「寫代碼（快）」模式（21.65 GiB）：
mkdir -p "$M/coder4" && curl -L -o "$M/coder4/Qwen4-35B-A3B-Coder-Uncensored-Abliterated.i1-IQ2_S.gguf" https://huggingface.co/mradermacher/Qwen4-35B-A3B-Coder-Uncensored-Abliterated-i1-GGUF/resolve/main/Qwen4-35B-A3B-Coder-Uncensored-Abliterated.i1-IQ2_S.gguf
codesign --force -s - Qwen4.app && open Qwen4.app
```

## 從原始碼重建

上游版本（不在這個倉庫裡）：

| 倉庫 | commit |
|---|---|
| `ggml-org/llama.cpp` | `b8cf501` |
| `jesdga95/basalt` | `72a7274`，再 `git am patches/*.patch` |
| `ranxianglei/billion-context` | `783b552`（npm 套件 0.1.219） |
| `FareedKhan-dev/kimi-k3-in-c` | `b26ee82`（只當參考） |

`app/build.sh` 另外需要：編好的 `llama.cpp/build`、`basalt/.venv`（uv，Python 3.13）、已安裝的 `dsh`、`bili/node_modules`（`npm install`）、Homebrew 的 `openssl@4`、Rust 工具鏈。
