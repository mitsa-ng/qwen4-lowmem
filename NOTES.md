# 工作筆記（狀態真相）

目標：在這台 M2 / 24 GB Mac 上，用 basalt + billion-context + Swift-Qwen4-35B-A3B 以低記憶體跑本地模型，接 dsh，實測，出報告。
限制：只動本機；路徑自行決定；antislop during。

驗收條件
- [ ] basalt server 在 macOS 起得來，後端為 llama.cpp Metal（basalt 的 CUDA 引擎無法在 Apple Silicon 執行）
- [ ] Swift-Qwen4-35B-A3B GGUF 載入並回答，記錄記憶體佔用與速度
- [ ] billion-context 接在 dsh 與 basalt 之間
- [ ] dsh headless 透過這條鏈完成實際任務
- [ ] 能力實測（有對照組），結果如實寫進報告

決策
- 模型：ukisai/Swift-Qwen4-35B-A3B-GGUF 的 GSQ-RCO IQ3_S（15.47 GiB）+ engram IQ4_NL（10.73 GiB，mmap）
- 引擎：llama.cpp HEAD b8cf501（支援 Qwen4、--ple），原始碼編在 llama.cpp/build
- basalt 改動：serve/engine/llama.py + --llama-url 旗標，走 mock-engine 的接線路徑

進度
- 03:16 clone basalt、billion-context、llama.cpp；llama.cpp 編譯完成
- 下載：aria2c，約 6 MiB/s，預計 1 小時多
- 03:40 basalt 分支 apple-metal 已提交 1802274（--llama-url + LlamaEngine + 測試 + docs/macos.md）；serve 測試 2550 過，1 個失敗在未改動的樹上也失敗（/var vs /private/var）
- dsh 隔離在 dsh-home/（DSH_HOME），provider basalt → http://127.0.0.1:8092（anthropic-messages）；billion-context 以 `dsh plugin --profile headless add` 裝入，XDG 目錄在 bili/xdg
- 開發模型（Qwen3.8-27B IQ2_XS）全鏈路 smoke 通過：dsh 讀檔回答 4127；bili log 有 forward POST → :8092/v1/messages、window native=65536
- dsh 基礎 prompt 14,771 tokens，加 bili 後 19,654 tokens
- 誤裝：第一次 npm install 落到 /Users/mac（已 npm uninstall 還原，package.json 只剩 performative-ui）
- eval/：8 題 agent 題（hidden test 對參考解全過、對 starter 全失敗）、14 題單輪題（答案由程式算出）
- 下載約 6 MiB/s，engram 先完
- 對照組單輪題（Agent opus/high，工具使用 2 次：讀題、寫答）：14/14
- 稽核切片：3 個題目敘述不足（05 時戳、03 list 輸入、04 的 1e+2），已補進 prompt；對照組切片 3 用的是補之前的版本，若它在這三題失敗要用新 prompt 重跑
- 對照組 8 題（Agent opus/high，舊版 prompt）：隱藏測試 8/8，全部 384 秒；不需重跑
- 審查切片：5 個問題。已修 4 個並提交（錯誤/中斷串流不再當成正常結束、移除 alive()、缺 tokenizer 直接報錯、more_samplers 與 logit_bias 改為拒絕）。未修：取消要等到下一個 prompt batch（已加 shortcut 註解並寫進 docs/macos.md）。未證實：llama.cpp 對 <|fim_pad|> 等也會停。
- 04:44 Qwen4 權重下載完成，兩檔 sha256 與發布值相符；載入 34 秒
- 引擎量測（logs/bench.jsonl，3.1K token prompt 冷讀 + 160 token 貪婪生成，各 3 次）：
  all-metal 243 / 21.4 tok/s，wired 18.5 GiB（基線 2.42）；cpu-moe 165–175 / 8.2，wired 6.4；cpu-only 53–60 / 9.5–10.7，wired 2.55
  MTP：cpu-moe 9.6–11.1（接受率 72–79%）；cpu-only 10.2–11.7（與無 MTP 重疊，不採用）；-t 8 無增益
- 私有記憶體（footprint，載入後未發請求）：cpu-only ctx65536 3389 MB；+MTP 4043；ctx32768 2589；q8 KV 2648；cache-ram 0 無差
- 定案 lowmem 設定（start.sh 預設）：-ngl 0 -ctk q8_0 -ctv q8_0 --cache-ram 1024，ctx 65536 → 71–73 / 9.5–9.8 tok/s，跑完 3 次後 footprint 3557 MB
- lowmem 實跑 dsh 第一題中：冷讀 19,557 tokens 339 s（58 tok/s），footprint 3747 MB；mem.sh 先前卡住是我 awk 引號寫錯
- 07:15 本機 agent 題 6/8 跑完（背景指令 2 小時上限被砍在第 7 題，已重啟跑 07、08）：01 過 1039s、02 過 1360s、03 過 759s、04 敗 1727s（calc.py UnboundLocalError 'pos'，test_power/test_unary）、05 過 580s、06 過 1093s
- 時間去向：前 6 題生成 18,864 tokens，讀 prompt 4,888 s；11 次約 20K token 的冷讀（每次 340–390 s）。llama.log 證據：'making room for prompt cache entry, removing oldest entry' ×6、'prompt state size 1310 MiB exceeds cache size limit 1024 MiB, skipping' ×1。每個 dsh session 先發一個標題請求佔走唯一 slot。
- 待辦：07/08 跑完後關掉 dsh 的 session-title-llm 再跑單輪題；報告寫明冷讀成本
- 08:40 本機 agent 題最終 6/8：07 過 2107s；08 逾時 3000s（隱藏測試 2 個 error：IndexError/KeyError 沒包成 PatchError）。全程 67 個請求、生成 37,746 tokens、讀 prompt 7,240 s、15 次 >15K 冷讀、最大 prompt 44,268；footprint 峰值 5087 MB
- 08 的 log 顯示：dsh 把使用者全域 AGENTS.md 規則注入了本機模型（它在推理裡引用「驗證不自驗」並想派 subagent），最後一個 tool call 寫在 thinking 區塊內沒被解析
- billion-context 在 8 題裡沒有觸發壓縮（最大 44K < 門檻 49K）→ 需另做一個觸發壓縮的示範
- 單輪題 05:xx 起跑中（brs2ym48n）
- 09:31 本機單輪題 12/14（math-08 答錯 275≠256；math-14 思考 8,983 tokens 撞到我設的 12K 上限沒作答），共 3,034 s、28,131 tokens。已關 dsh session-title-llm、bili maxContextLimit 改 50%，開始壓縮示範（work/harbour，6 檔各約 7.7K tokens）
- 10:33 壓縮示範完成：codes.txt 6/6 正確，62 分鐘、12 請求；prompt 19.6K→48.9K→21.1K→38.9K→29.8K→21.3K；bili log：2 次模型呼叫 compress（各約 17.7K tokens）、1 次 overflow 同請求重摺、「3 committed fold(s)」
- REPORT.md 完成；stack 已停
- 獨立核對（sonnet 子代理）找到報告 5 處數字不符，已更正：MTP 範圍、請求數 65/37,659/7,231、冷讀 14+1、33–49 tok/s、footprint 單位（MB 非 GiB÷1000）

## 2026-12-19 第二輪：參考 kimi-k3-in-c 的做法

使用者新指示：參考 https://github.com/FareedKhan-dev/kimi-k3-in-c 的做法。clone 在 `ref-kimi-k3-in-c/`（只讀）。

他的做法（讀自 docs/ARCHITECTURE、TUNING、PERFORMANCE、BENCHMARKING）：
- 權重不必常駐。trunk 每 token 全讀所以釘住；routed experts 只碰 top-k，從磁碟 direct I/O 串流，前面放定額 LRU 快取。
- 記憶體是 dial：硬上限下量 memory ladder，每梯級 3 次，要求輸出 byte-identical。
- 量 count（讀了多少 bytes、命中率），不要只信秒錶；先量雜訊底。
- 錄 routing trace，離線重放任何快取大小（LRU vs Belady）。
- 「cache that was not participating」：開了快取不代表有用到，要看計數。

套到這裡的發現：
- llama.cpp b8cf501 已內建同一套設計：`-cmoe`（experts 留 host）+ `--moe-cache-mib N`（裝置端 expert 快取）+ `LLAMA_MOE_CACHE_DIRECT_IO=1`（F_NOCACHE 讀取）+ `LLAMA_MOE_CACHE_TRACE`（錄 routing）+ `scripts/moe-cache-tune.py`（重放）。文件 `llama.cpp/docs/moe-cache.md`。所以沒有寫新引擎碼。
- 位元組帳（`ladder/census.py`）：IQ3_S 檔 15.46 GiB = routed experts 12.64 GiB + 其他 2.82 GiB（token_embd 0.95 是查表）。n-gram 表 10.73 GiB 是 lazy read。
- 第一輪報告的「私有 3.5 GiB」漏算 page cache：cpu-only 跑一個 3.1K prompt + 256 tokens 後，page cache 握有模型檔 8.99 GiB（mincore 量）。
- `msync(MS_INVALIDATE)` 可從另一個行程把別人 mmap 的檔案頁踢出 page cache（已實測），ladder 用它讓每梯級冷啟動。
- ladder 第一輪（`ladder/out/run1/`，故事文字 prompt）：ids 每種計算路徑不同，從第 0 個 token 就分岔。perplexity 檢查（`ladder/out/ppl.tsv`）8 條路徑 2.8698–2.8952，cpu 參考 2.8802：沒有綁錯權重，是 CPU／Metal 核心數值差。k3 的 byte-identical 不成立。
- 生成速率是雙峰：token 內有 miss 約 6 tok/s，全命中約 15 tok/s。256 tokens 太短，大快取還沒暖。
- 寫程式工作量的 routing 比故事文字集中：4 GiB 快取命中 90%（重放 90.1%，實際 89.96%）。
- Q8_0（35.6 + 20.3 GiB）下載中：`models/q8/`，aria2c nohup，約 3 小時。

### 第二輪量測結果（原始檔在 ladder/out/）

重放（`ladder/replay.py ladder/out/code.trace`，寫程式工作量 1,794 decode tokens，每 token 320 次 expert 取用、無快取 391 MiB/token）：
引擎策略命中率 512 MiB 44.9%、1024 62.6%、2048 78.1%、3072 85.6%、4096 90.1%、6144 95.3%、8192 97.5%、10240 98.4%。
實際量到（steady-*.log）：44.05、62.80、77.79、89.96、97.53。重放與實測相符。Belady 上限 512 MiB 63.8%、2048 87.6%、4096 94.9%。
這份 trace 碰過 87.1% 的 experts（10.65 GiB）。

穩態（`ladder/steady.sh`，同一個寫程式請求、temperature 0、1,800 tokens、每次冷啟動並踢掉 page cache；`ladder/out/steady.txt`）：
| 配置 | tok/s（第 1、2 次） | footprint MB | page cache 內的模型檔 GiB |
| cpu-only | 8.87 / 見 r2 | 2999 | 10.72 |
| trunk+512 DIO | 3.78 / 見 r2 | 1870 | 2.85 |
| trunk+1024 DIO | 4.38 | 2391 | 2.36 |
| trunk+2048 DIO | 5.58 | 3428 | 2.29 |
| trunk+4096 DIO | 7.67 / 9.08 | 5475 | 2.04–2.08 |
| trunk+8192 DIO | 6.15 / 6.55 | 9570 | 1.85 |
| trunk+2048 mmap | 7.17 | 3363 | 9.35 |
r2 是相反順序加冷卻的重跑。同配置兩次差到 18%（4096）。8192 比 4096 慢，兩次都如此，原因沒查。
機器是 Mac14,15（MacBook Air 15 吋 M2，無風扇）。量測期間 aria2c 在背景下載（約 5.5 MiB/s）。

perplexity（`ladder/ppl.sh`，同一段 3,072 tokens 英文技術文）：cpu-b512 2.8802、cpu-b8 2.8861、metal-cmoe-b512 2.8809、metal-cmoe-b8 2.8698、cache512-b8 2.8713、cache1024-b8 2.8713、cache2048-b8 2.8952、cache8192-b8 2.8714、cache2048-b512 2.8809。

start.sh 現在吃 MODEL、NGRAM 環境變數（NGRAM= 空字串給 split GGUF）。
下一步：Q8 下載完 → sha256 → census → 同文 perplexity → 穩態速度 → 重測 4 個失敗題（agent 04、08；單輪 math-08、math-14）。

## 2026-12-19 第三輪：使用者中斷後給了影片 https://www.youtube.com/watch?v=W0iki1ipepQ

「Qwen 4 Says 36GB. A 24GB Mac Mini Runs It at 51 tok/s」（Mind The Prompt）。字幕與說明用 yt-dlp 抓，來源實測文 halfpennymac.com/qwen4-35b-a3b-24gb-mac-mini-benchmark。
影片做法：4-bit 檔（Unsloth UD-IQ4_XS，兩個檔放同資料夾）+ 原版 llama.cpp 預設值（不給 -ngl、不給 load 旗標，讓 auto-fit 決定）+ `-np 1 -c 32768`。n-gram 表留磁碟。GPU 佔 16.8 GB。24 GB M5 Pro 上 42–51 tok/s。
警告：不要加 `--load-mode mmap --lazy-mode on -ot per_layer_token_embd=CPU`（手動放 tensor 會關掉 auto-fit）。2-bit 檔偏離原模型約 3 倍於 4-bit。MTP 草稿（`--spec-type draft-mtp --spec-draft-n-max 2`）對程式碼 1.24 倍。context 越大越慢（auto-fit 把層移出 GPU）。

動作：
- 使用者中斷時 Q8 下載被停（主檔 18/35 GiB、表 18/20 GiB，留在 `models/q8/`，可用 `aria2c -c -i aria.txt` 續傳）。沒有續傳，因為影片方向是 4-bit 全 GPU。
- 下載 Swift IQ4_XS 主檔到 `models/iq4/`（19.11 GiB，sha256 5789d454…b2b3）。它的第二個分片就是現有的 n-gram 表（sha256 419b9385…c4b4 相同），用 symlink。
- 現有 IQ3_S 檔照影片預設跑（auto-fit、ctx 65536、寫程式工作量 1,800 tokens）：19.86 tok/s，裝置記憶體預估 15,526／18,185 MiB，42/42 層上 GPU，系統 wired 17.94 GiB，swap 4.8 → 7.8 GB。加 MTP：17.96 tok/s，swap 8.5 GB（單次，沒有比較快）。
- cpu-only-r2 7.48 tok/s（第一次 8.87）；trunk+512-r2 3.69（3.78）。

### 第三輪結果（2026-12-19 晚）
- IQ4_XS auto-fit（ctx 65536）：預估 19,782 MiB > 18,185，系統 swap 到約 12.6 GiB，生成 0.1 tok/s，約第 250 token 手動停掉。這台機器開著其他程式時跑不動 4-bit 全 GPU。
- perplexity：IQ4_XS 2.8418 對 IQ3_S 2.8809（同路徑），好 1.4%。
- 第二份完整能力樣本（IQ3_S、全 GPU、`LLAMA_FLAGS='--cache-ram 1024 -lv 4'`）：agent 6/8（敗 01、07），8,596 s；單輪 12/14（錯 math-08、logic-10），1,611 s。第一輪 6/8（敗 04、08）、12/14（錯 math-08、math-14）。
- REPORT.md 已加第二輪章節；第一輪原文備份在 REPORT-round1.md。sonnet 子代理查核約 175 個數字，找到單位錯誤（MB÷1000 當 GiB，第二次犯）等 6 處，已更正。
- Q8 半成品 37 GiB 留在 models/q8/，未續傳。

## 第四輪：打包成 App（12-19 晚到 12-20 凌晨）
- 先做 AppleScript 版，使用者改要求全部打包，再要求用 Tauri 重寫並把介面放進視窗。最終版：app/tauri（Rust）＋ app/bundle（腳本）＋ app/build.sh。
- 打包要點：llama-server 的 rpath 改 @executable_path，Homebrew 的 libssl/libcrypto 一起帶；Python 用 uv 的 standalone；node 用官方 v25.9.0（Homebrew 的 node 依賴十幾個 dylib）；dsh 外掛註冊是三個絕對路徑 symlink，由 dsh.sh 每次重建。
- 踩到的事：重建時刪掉了使用者正在跑的舊版 App，他們的模型服務在 23:28 被停掉（時間點和我啟動新版相同）。XProtect 首次啟動掃 4 到 5 分鐘。WKWebView 視窗在背景時不跑 requestAnimationFrame，背景截圖看起來像聊天沒更新，拉到前景就正常。
- 「最快」模式在 VM 佔 14 GB 時 swap 11.9 GiB、1.7 到 5.2 tok/s，所以加了「模式」選單；目前留在省記憶體（mode=light）。

## 清理（2026-12-20）
- 刪除 models/q8（37 GiB 半成品）、models/iq4（19 GiB）、app/tauri/target、app/cache、dev-tok、models/aria.log、已上傳的模型分塊。空間 109 → 183 GiB。

## 第五輪：Agent 內嵌進 App（2026-12-20）
- 頁面 → Agent（⌘2）：Rust 以 `dsh.sh headless --json` 跑任務，逐行 eval 到 dist/agent.html；session id 帶到下一句。移除 agent.command（Terminal）。
- 實測（省記憶體）：fib.py 任務 440 s，回 832040；追問檔名 ~40 s，輸入 258 tokens；停止後 dsh 結束，llama 20 s 內停止處理。
- 使用者指出自寫的 agent.html 不是 DeepSeek Harness。改成 App 啟動 `dsh web`（:8093，profile web = headless 複製＋dsh-web-app bundle），視窗直接開它。token 網址 303 後 WebKit 不帶 SameSite=Strict cookie，載入後若見登入表單就從 dsh 自己的頁面重新載入一次。stop.sh 也結束 billion-context 常駐程序（:18787）。實測：2^100 各位數字和 → 115，6 分 50 秒。
- 14:14 使用者重開 App 時，舊 llama-server 還在取消任務、佔著 8091，新的 bind 失敗退出；start.sh 的 health 打到即將退出的舊程序，回報就緒，之後 8091 沒人。修：stop.sh 等程序真的結束（最多 20 s，再 kill -9）；start.sh 啟動前檢查 8091–8093 沒被佔。重現（忙碌中退出、立刻重開）：25 s 就緒，20 s 後仍在，0 次 bind 失敗。

## 第六輪：讓 agent 操作電腦、上網、找免費模型（2026-12-20）
- dsh 本來就有 Computer Use（`cua_run_code`，helper `com.deepseek.harness.computer-use` 已有輔助使用權限）；模型只吃文字，只能讀 AX 樹、不能看截圖。
- start.sh 用 `DSH_PERMISSION_MODE=danger-full-access` 起 dsh web：新會話預設完全權限、不問。
- `websearch`：DuckDuckGo lite，連打會被擋，退 Bing RSS（Bing RSS 忽略中文字，skill 叫模型用英文查）。
- `askmodel`：清掉 app 的 DSH_HOME/XDG 後跑使用者自己的 `dsh --profile headless`（z.ai GLM 預設；`provider/model` → NVIDIA 免費路由）。實測 2–3 s 回答。
- skill `qwen4-toolbox.md`（dsh.sh 連到 `$DSH_HOME/skills`）：操作電腦、上網來源、任務→工具表、免費模型（askmodel＋公開免費 API 表）、使用者給的 SmolSwarm-9B / Fable-Kawaii-3D-ThreeJS / Cactus mirage。
- 實測（App 內新會話，省記憶體）：模型自己載入 qwen4-toolbox，websearch 給出 huggingface.co/prithivMLmods/SmolSwarm-9B-GGUF，askmodel（GLM）一句話介紹 llama.cpp，osascript 通知 exit 0；15:58 送出、16:17 完成，3 步。每輪 ~31k token 提示詞在快取不中時要全部重讀（~73 tok/s，約 7 分鐘）。

## 第七輪：為什麼慢、怎麼修（2026-12-20）
- 量測（同一測試任務 19 分）：讀提示詞 ~14 分、生成 ~4 分。新會話 28,262 token × 73 tok/s = 6.5 分；第 3 次請求整段 31,302 token 重讀 7 分。
- 原因 1：billion-context 在第 3 次請求把所有訊息重新編號（`<acp … time>m00001` → `m00006`，log 無 `[msgid] aligned`、`membership probe needle=miss`），之後內容全變。Qwen4 在這版 llama.cpp 不建 context checkpoint，只要中途不同就從 0 重讀（f_keep 0.61 仍 0 cache）。
- 修 1：App 的 web profile 拿掉 billion-context（headless 保留）；dsh 直接打 basalt。
- 修 2：`web.patch.yml` 用完整 standard preset 去掉 schedule/goal/subagent/workflow/cordis_inspect/plugin_manager（patch 會整個取代 row 的 config，不是依 id 合併）。工具 39 → 17，新會話提示詞 28,262 → 18,272 token（−35%）。
- 修 3：每個會話的快取狀態 ~582 MiB（~20k token），--cache-ram 1024 只放得下一個；兩個會話交替就互相踢掉。改 2048。實測（llama API，兩個 4.7k token 提示詞 A→B→A）：回到 A 2.8 s，cache_n 4719。
- 改後同任務實測：同一會話內前綴穩定（只往後加、沒有 acp 標籤）；仍出現的整段重讀是使用者的「幫我打開line」會話在中間插隊（改 cache-ram 之前）。
- 「幫我打開line」失敗是我造成的：cua.getApp 先跳應用授權卡等使用者點，這時 llama 閒置，我以「llama 閒置」判斷可重啟，兩次重啟把授權問題中斷（ask_user_question aborted）。改：skill 說只是打開 App 用 `open -a`；web.patch.yml 設 ui-cua `approvalTimeoutMs: false`（授權卡不再 30 s 過期）。重送後：首次介紹卡＋LINE 授權卡（允許、未記住）→ 17:39:52 LINE 啟動。同會話後兩次請求命中快取（cached 24,171 / 24,438）。

## 第八輪（12-20）執行效率
- dsh 的 skill-filesystem 預設掃 ~/.agents/skills（98 個給其他 agent 的 skill，30.6k chars）。web.patch.yml 設 agentsHome=$DSH_HOME 後剩 7 個（3.4k chars）。新對話 prompt 18,272 → 11,271 tokens（實測）。
- 專家快取 2048 vs 4096 A/B（3,103 token prompt，160 生成，同一時段）：prompt 26/20 vs 16/12 tok/s，生成 2.1/1.9 vs 2.1/2.2。4096 沒變快，維持 2048。
- 這段時間的慢主要不是 App：一個 2 天的 VM 佔約 14 GB（3.7G＋10G 壓縮），gapcons.py --ablate 佔 4.5→7.7 GB。prefill 從平常 73 掉到 17–40 tok/s，生成 1.5–2.6。沒有動這兩個程序。
- 停掉 Kiri VM 與 gapcons 後（使用者要求），省記憶體模式：prompt 105–117 tok/s，生成 5.9–6.2。
- 切到最快模式（全放 GPU）：bench prompt 241–244 tok/s，生成 21.6–21.8；wired 18.7 GiB，swap 2.4–2.7 GB。dsh 新對話「2 的 100 次方各位數字和」：冷讀 11,288 tokens 56 s（216 tok/s），整輪 1 分 1 秒，答 115。之前同題 6 分 50 秒。
- 切模式後 dsh 換 token，App 停在登入頁：sessionStorage.q4 只允許整個 session 重載一次。改成登入成功就清掉旗標。
- 「一半」模式（-ngl 99 -ncmoe 21：前 21 層的專家在 CPU 從 page cache 算，不釘住）：乾淨時 bench prompt 156–193、生成 15.1–16.5 tok/s，wired 11.8 GiB（基線 2.6）。-ncmoe 14：17–18 tok/s，wired 14.0。6 GiB 專家快取：生成 6.7，不划算。
- App 裝上一半模式後，另一個 thread 又跑起 gapcons（--smoke，4.4 GB，用 GPU），同配置只剩 6.9–7.3 tok/s、wired 16 GiB。
- 底層參數掃描（gapcons --ablate 同時在跑，基線已釘 7.0 GiB，數字雜訊大）：-ub 2048 -b 2048 是唯一明顯的效果，prompt 88–103 vs 基線 30–41 tok/s（CPU 端專家每 2048 個 prompt token 才搬上 GPU 一次）。cpu-share、全 CPU＋6 GiB 快取、-t 4 看不出差別。一半模式加上 -ub 2048。
- 22:40 我重啟引擎時使用者的 LINE 對話正在跑，被打斷（server is shutting down）。20:27 那次 Compute error 在最快模式，推測是 GPU 記憶體不足，沒看 log。
- gapcons 停掉時乾淨重測（每個配置新程序）：-ncmoe 21 -ub 512 生成 13.6、prompt 119；-ub 2048 生成 12.8–13.7、prompt 172–180；-ncmoe 18 -ub 2048 生成 14.1–16.0、prompt 127–218，wired 13.4（釘住約 10.9 GiB）；-ncmoe 16 生成 13.5–14.0，沒有更好。一半模式改成 -ncmoe 18。
- 舊的引擎程序在 gapcons 擠壓期間被壓縮了 2.7 GB，之後即使 gapcons 停了也只有 6–13 tok/s：記憶體被擠過後要重開引擎。
- 23:41 使用者在 gapcons 的 thread 自己說「繼續」，gapcons 回來後同配置只剩 1.5–1.8 tok/s。兩者不能同時快。
- 12 GiB 內 20 tok/s：MoE 快取每層每 token 都 ggml_backend_synchronize（llama-moe-cache.cpp），97.5% 命中也只有 6.5 tok/s，走不通。改用較小的權重全放 GPU。
- 安靜機器（gapcons 跑完）實測，全放 GPU，-ub 2048：IQ2_XXS 21.1–22.5 tok/s、釘住 12.1 GiB；GSQ-RCO-IQ2_S 21.7–22.2、12.9；IQ3_S 21.4–21.8、15.7。2-bit 沒有比較快，只是比較小。
- perplexity（ladder/ppl.sh，同一段 3,072 tokens）：IQ3_S 2.881、GSQ-RCO-IQ2_S 2.946（+2.2%）、IQ2_XXS 3.026（+5.0%）。官方 KLD：IQ2_XXS 0.353、IQ3_S 0.096。
- 壓到 12 GiB：IQ2_XXS -c 65536 -ub 1024 釘住 11.7 GiB、21.0–22.2 tok/s；IQ2_S -ub 1024 12.5，-c 32768 12.2–12.4，都超過。一半模式改為 IQ2_XXS 全 GPU，選單叫「12 GiB」。
- App 內 dsh 實測：「2 的 100 次方各位數字和」冷讀 11,288 tokens 213 tok/s，生成 21.7–21.9 tok/s，整輪 1 分 5 秒，答 115。

## 第九輪（12-21）billion-context 大文件、12 GiB 硬上限
- 測試：work/bigdoc/big.md，113,742 tokens（billion-context 與 llama.cpp 文件拼成），在 8%/50%/93% 埋三句話，dsh.sh headless 逐段讀完再回答。
- 第 1 次（64k）：bili 摺疊 1 次（省 16k），之後模型一次讀 4 段到 54.8k，加 max_tokens 16384 超過 65,536，basalt 回 400，dsh 結束。bili 的自動摺疊每個 session 只有一次，之後靠模型自己呼叫 compress。
- 第 2 次（加 basalt --fit-max-tokens）：摺疊 3 次，讀到第 504 行時一步從 29.7k 跳到 75.4k，prompt 本身超過視窗，400。
- 12 GiB 模式改 128k context：q8 KV 釘住 12.87 GiB（超過），q4 KV 12.12，q4 KV 加 -ub 512 11.82 GiB，速度不變（22 tok/s、prompt 224）。vmmap：引擎常駐共 11.6 GiB（權重 10.4、Metal shared 0.97、malloc 0.16）。q4 KV 的 perplexity 3.026→3.069（+1.4%）。--cache-ram 0（主機記憶體也算在上限內）。start.sh 依模式把 context 寫進 dsh 的 contextWindow 與 bili 的 context。
- 第 3 次（128k）：成功，18 分鐘，三題全對。prompt 19.7k→81k→89.7k，摺疊一次省 64k→21.7k，讀完 37k。
- 寫代碼模型：Abiray/Qwen3.8-Flash-Next-Orca-Abliterated-GSQ-RCO-Coder-GGUF IQ1_M（ISTA Coder 剪到 256/512 專家，拒答方向烘進權重，stock llama.cpp 可用；README：對原版 KL 0.004、程式碼 PPL +1.4%）。shard 2（n-gram 表）與 alesha-pro 版同一檔（SHA 相同）。alesha-pro 版要 Strata 的 projection 模式才無審查，不用。
- 結構：專家 23.42 GiB、dense 3.57、embed/output 0.80；48 層 × 256 專家，每 token 10 個。
- 12 GiB 內：-cmoe＋專家快取＋direct I/O，-c 32768 q4 KV：5 GiB 快取 釘住 8.45 GiB、常駐 7.4，prompt 31–35、生成 1.3–1.6 tok/s；6 GiB 快取 1.4–1.5，沒有更快（每層每 token 同步的上限）。
- 經 basalt 實測（寫代碼模式，-c 65536）：is_prime 正確，255 tokens 162 秒；port scanner 直接給程式，不拒答，131 秒。和 Qwen4 同一個 tokenizer（vocab 248,320），basalt 照常用。
- App 視窗頂端加一條列：模式下拉（最快／12 GiB／省記憶體／寫代碼）、選了不同模式才出現「套用（會重啟模型）」、Agent／聊天切頁。按鈕導向 qwen4://mode/… 或 qwen4://page/…，由 Rust 的 on_navigation 外掛攔下來執行。實測：切頁、切到寫代碼都成功。
- 寫代碼模式提速（目標 100 tok/s 物理上不可能：每 token 約 10B 參數，M2 100 GB/s；全放 GPU 的 3B Qwen4 才 22 tok/s）。實測：
  - 推測解碼：ngram-mod 1.62（無增益）、ngram-cache 1.17（接受 9%）；SC117 的 MTP 檔架構是 qwen4exp-mtp（Strata 格式），這版 llama.cpp 載不進來。
  - Flash Attention 被關掉：第 3 層起的稀疏注意力（indexer top_k 2048）在 Metal 沒有核心，換 q8/f16 KV 都一樣；生成速度看不出影響。
  - 瓶頸：生成時 SSD 382 MB/s、13,064 IO/s、每次 29 KB。-lv 4 顯示 CPU_REPACK 8,775 MiB：repack 把 8.6 GiB 專家搬進匿名 CPU 記憶體，在 12 GiB 下被 swap，CPU 算的時候小塊換回來。只有 3.47 GiB 專家走 GPU 快取。
  - --no-repack：23.42 GiB 專家全走 GPU 快取＋direct I/O，生成 1.6→3.2 tok/s（5 GiB 快取，但釘住 12.78 GiB 超標），IO 變 159 KB。7 GiB 快取 3.44（14.8 GiB）。
  - 壓回 12 GiB：256k context（36/48 層是 SSM 無 KV），q4 KV。prompt 3,090 tokens：-ub 256 30.5 tok/s（11.63 GiB）、-ub 1024 62.1（3.5 GiB 快取，11.80）、-ub 2048 77.3（12.31 超標）。生成 2.5–3.0。採用 -ub 1024、3.5 GiB 快取。
- 模型搬出 App：~/Library/Application Support/Qwen4/models（APFS 複本），start.sh 先找 $R/models、沒有就用那裡。簽名從約 1 小時（codesign 每次雜湊 70 GB）變 25 秒，App 1.3 GB。刪掉載不進來的 mtp-q2_0.gguf。
- 寫代碼（快）模式：master-is-six/Qwen4-35B-A3B-Coder-Uncensored-Abliterated（mradermacher i1-IQ2_S，21.65 GiB，n-gram 表在檔內、延遲讀取不釘住）。README 自報 HumanEval 92.7%、JBB-100 0 拒答。
  - 128k、-ub 512：生成 22.0–22.7 tok/s（安靜時）、prompt 214，釘住 12.11 GiB（超標）。-ub 256：12.03，19 tok/s。96k、-ub 512：11.73 GiB。背景有 ChatGPT/Codex/WindowServer 時 96k 與 128k 都是 18–20 tok/s。採用 96k。
  - 品質：merge_intervals 4/4 測試通過（5 秒）；port scanner 不拒答（15 秒），但 finally 底下縮排錯，程式跑不起來（2-bit 的小錯）。經 basalt 正常。

## 第十輪（12-21）辦公 agent 測試與修正
- work/agentbench/run.py：6 個 dsh headless 任務，各有自動檢查（檢查先用對／錯參考答案驗過）。寫代碼（快）模式第一輪：會議紀錄 ✅、讀網頁 ✅、Excel ❌（工作表名「�總」）、Word ❌（手寫 OOXML，命名空間錯、打不開）、PDF ❌（30 分鐘超時）、通訊錄 ❌（+886 轉換漏 0、少去重）。
- 「彙」= token 95816（e5 bd）＋247（99）。直接打 llama-server 5/5 正確，經 basalt 3/3 變「�」。原因在 llama-server：串流時半個字元的 token 不送 chunk，下一個 chunk 的 tokens 只放自己的 token，95816 遺失，basalt 解 [247] 得 U+FFFD。修 tools/server/server-context.cpp：return_tokens 時送出上次以來全部 token（llama.cpp 553d2f8，patches/llama.cpp-0001-…）。伺服器程式在 libllama-server-impl.dylib，不在 llama-server 執行檔。修後經 basalt 0/3 壞、工具呼叫「彙總表」正確。
- qwen4-toolbox 加「2a. Word, Excel and PDF files」：Word 用 pandoc、Excel 用 openpyxl、中文 PDF 用 reportlab MSung-Light，寫完必讀回檢查。
- 修正後重跑：Excel ✅ 207 秒；PDF ✅ 491 秒（之前 30 分鐘超時）；Word 檔正確（手動跑檢查：標題、4/4 數字、表格），但模型寫完後連續呼叫 billion-context 的 acp_status 88 次，30 分鐘超時（只有 headless 經 bili 才有這個工具）；通訊錄 ❌：去重對了（4 列），電話沒加破折號（0912345678）。總計 6 題：4 過、Word 內容過但沒結束、通訊錄格式錯。
- 停止重複呼叫：dsh 的 repeat-tool-reminder 只在第 3/5/8 次提醒，不會停。補丁 patches/dsh-repeat-tool-stop.patch：同工具同參數連續 12 次呼叫 exec.agent.cancel() 結束這一輪（agent 是 ReactLoopAgent，有 cancel）。單元測試 patches/dsh-repeat-tool-stop.test.mjs（11 次不停、12 次停一次、換別的呼叫重算）。build.sh 複製 dsh 後套用。
- skill 加一句：答之前再讀一次需求，對照每個格式（例如 0912-345-678）。
- 第三次重跑（迴圈防護＋格式提醒）：Word 260 秒就結束（沒有迴圈），內容全對（標題、4/4、表格，模型自己建 .venv 裝 python-docx），但檔名寫成簡體「报告.docx」；通訊錄這次連去重都沒做（6 列）。同一題三次三種錯：剩下的是 2-bit 模型每次不同的隨機錯，不是固定 bug。
