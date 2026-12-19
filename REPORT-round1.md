# 在 M2／24 GB 上以低記憶體跑 Swift-Qwen4-35B-A3B：實測報告

日期：2026-12-19。機器：Apple M2、24 GB、macOS（Darwin 27.2）。全部工作只在本機進行。

## 結論

1. 模型跑起來了，而且記憶體佔用低。在定案配置下，推理程序的私有記憶體閒置時約 3.5 GiB，跑 agent 工作時峰值約 5.0 GiB。15.5 GiB 的權重和 10.7 GiB 的 n-gram 表都用檔案映射，系統吃緊時可以回收。
2. 能力沒有達到頂尖模型的程度。同一份題目，本機模型在 agent 編程題拿到 6/8，頂尖模型對照組 8/8；單輪推理題 12/14 對 14/14。
3. 速度差距比正確率差距大得多。對照組做完 8 題共 384 秒；本機模型通過的 6 題每題要 580 到 2,107 秒。
4. basalt 的推理引擎沒有在這台機器上執行，也無法執行。它是為 NVIDIA Blackwell 寫的 CUDA 程式。這份報告裡的速度和記憶體數字全部來自 llama.cpp；basalt 貢獻的是 server 那一層。

所以「用這套組合在極低記憶體下跑起來」成立，「能力達到頂尖模型」不成立。

## 每個元件實際做了什麼

| 元件 | 原本的角色 | 在這台 Mac 上的實際角色 |
|---|---|---|
| basalt | CUDA 推理引擎加 API server | 只有 Python server：OpenAI 與 Anthropic API、Qwen4 原生對話編碼、依 token id 解析思考與 tool call。計算交給 llama.cpp。 |
| llama.cpp（HEAD `b8cf501`，本機編譯） | 不在你列的組合裡 | 真正的推理引擎。支援 Qwen4 架構與分離的 n-gram 表（`--ple`）。 |
| Swift-Qwen4-35B-A3B | 模型 | GSQ-RCO IQ3_S 量化（3.5 bpw，15.47 GiB）加 IQ4_NL 的 n-gram 表（10.73 GiB）。 |
| billion-context 0.1.219 | 上下文壓縮代理 | 以原生外掛裝進 dsh，接管 dsh 到 basalt 的請求。 |
| dsh 0.3.0-rc.4 | agent harness | 在隔離的 `DSH_HOME` 裡跑，provider 指向 basalt 的 Anthropic 端點。 |

請求路徑：`dsh headless` → billion-context 代理 → basalt（`:8092`）→ llama-server（`:8091`）。

## 記憶體與速度

量法：對 llama-server 送一個 3,100 token 的 prompt（每次開頭不同，不吃快取），貪婪生成 160 tokens。每種配置跑 3 次，速率取自 llama.cpp 自己的計時。原始資料在 `logs/bench.jsonl`。系統閒置時的釘住記憶體基線是 2.4 GiB。每種配置的第一次量測包含把權重頁從磁碟讀進來的時間，所以範圍的下限通常是第一次。有兩次量測提早結束（只生成 8 和 61 tokens），它們的生成速率沒有列入。

| 配置 | 讀 prompt（tok/s） | 生成（tok/s） | 系統釘住記憶體 |
|---|---|---|---|
| 全部放 Metal（`-ngl 99`） | 243 | 21.3 到 21.6 | 18.5 GiB |
| 稠密層放 Metal、專家權重留 CPU（`--cpu-moe`） | 124 到 175 | 8.1 到 8.3 | 6.4 GiB |
| 純 CPU（`-ngl 0`） | 53 到 60 | 9.5 到 10.7 | 2.55 GiB |
| 定案：純 CPU、8-bit KV、1 GiB 提示快取 | 53 到 73 | 9.5 到 9.8 | 2.8 GiB |

定案配置的私有記憶體（macOS `footprint` 回報的 MB，括號內換算成 GiB）：

| 時間點 | 私有記憶體 |
|---|---|
| 載入後、尚未有請求（上下文 65,536） | 2,648 MB（2.6 GiB） |
| 跑完 3 次量測後 | 3,557 MB（3.5 GiB） |
| agent 實測期間的峰值 | 5,087 MB（5.0 GiB） |

同一時間 RSS 是 13 到 14 GiB。多出來的是權重檔映射進來的頁面，內容和磁碟上相同，系統可以直接丟棄。

幾個取捨的依據：

- 全放 Metal 快一倍，但它把 16 GiB 釘在記憶體裡，量測時 swap 用到 7.8／8.2 GB。這台機器撐不住長時間這樣跑，所以沒有選它。
- 8-bit KV 讓載入後的私有記憶體從 3,389 MB 降到 2,648 MB。它對輸出品質的影響我沒有量。
- MTP 推測解碼在純 CPU 上三次是 7.4、10.2、11.7 tok/s，和不開的 9.5 到 10.7 重疊，還多吃 654 MB，所以沒有採用。
- 8 執行緒沒有比預設的 4 執行緒快。
- 各配置的速度瓶頸我沒有做 profile。「專家權重留 CPU」生成比純 CPU 慢，我推測是每層在 Metal 和 CPU 之間來回的成本，這一點沒有驗證。

## 能力實測

### 方法

- agent 編程題 8 題：每題一個資料夾、一份需求，由 `dsh headless` 在裡面自己讀寫檔案和跑指令。完成後用模型看不到的隱藏單元測試評分，全過才算過。每題上限 45 到 50 分鐘。
- 單輪推理題 14 題：程式輸出追蹤、數學、邏輯、演算法。答案由程式算出，不是人工填的。直接打 basalt 的 API，沒有工具，輸出上限 12,000 tokens。
- 對照組：Claude Code 的 `opus` 子代理（effort high）。agent 題給同樣的需求和起始檔，用同一份隱藏測試評分。單輪題要求不執行程式，它只用了讀題和寫答兩次工具呼叫。你的 proxy 設定下 `opus` 別名實際對應哪個模型，我沒有查證。
- 題目品質控管：每份隱藏測試都對參考解全過、對未修改的起始檔全失敗。另有一個獨立子代理稽核「隱藏測試要求的行為是否都能從題目推得」，找到 3 處題目沒寫清楚，已在本機模型開跑前補進題目。對照組用的是補之前的版本，仍然全過。
- 盲測處理：工作目錄用一般專案名，路徑和提示裡沒有評測字樣。

### 結果

| agent 題 | 本機模型 | 耗時 | 對照組 |
|---|---|---|---|
| textutil（修 bug） | 過 | 1,039 s | 過 |
| ttlcache（TTL＋LRU 快取） | 過 | 1,360 s | 過 |
| schedule（區間合併與空檔） | 過 | 759 s | 過 |
| calc（運算式求值器） | 敗 | 1,727 s | 過 |
| loganalyze（日誌統計 CLI） | 過 | 580 s | 過 |
| ratelimit（找出 token bucket 的多個 bug） | 過 | 1,093 s | 過 |
| routes（限轉機次數的最便宜路徑） | 過 | 2,107 s | 過 |
| jsonpatch（RFC 6902） | 敗（逾時） | 3,000 s | 過 |
| 合計 | 6/8 | 11,665 s | 8/8，共 384 s |

| 單輪題 | 本機模型 | 對照組 |
|---|---|---|
| 程式輸出追蹤 4 題 | 4/4 | 4/4 |
| 數學 6 題 | 4/6 | 6/6 |
| 邏輯 2 題 | 2/2 | 2/2 |
| 演算法 2 題 | 2/2 | 2/2 |
| 合計 | 12/14，共 3,034 s | 14/14 |

### 失敗的四題是怎麼失敗的

- calc：交出的 `calc.py` 在 `2^-1`、`-2^2` 這類次方接負號的路徑上丟 `UnboundLocalError`。這是程式錯誤，模型自己的檢查沒有涵蓋到。
- jsonpatch：50 分鐘用完。當時的程式大致可用，但有兩處讓 `IndexError` 和 `KeyError` 直接漏出來，沒有包成題目指定的 `PatchError`。
- 單輪 math-08（2^200 的各位數字和）：答 275，正確是 256。它用了 9,000 個思考 token 手算大數乘法，算錯。
- 單輪 math-14（12 顆球放 5 個盒子、每盒最多 4 顆）：思考到 8,983 tokens 時撞到我設的 12,000 輸出上限，沒有作答。這一題的失敗有一部分是我的上限造成的，放寬後它是否答得出來我沒有重測。

### 這組數字能說明什麼、不能說明什麼

- 樣本很小，每題只跑一次，取樣溫度是 1.0。6/8 和 12/14 的誤差範圍很寬。
- 對照組兩組都拿滿分，所以這組題目量不出頂尖模型之間的差距。它只能告訴你本機模型離滿分差多少。
- 本機模型和對照組的 harness 不同（dsh 對 Claude Code 子代理），時間不能直接當成純模型速度比。
- 這裡測的是 3.5 bpw 的量化版，不是原始權重。模型卡自己的數字顯示量化有代價：GPQA-Diamond 上 BF16 是 87.17%，Q4_K_M 是 83.94%。我們用的量化比 Q4_K_M 更小。

模型卡宣稱的成績（BF16、vLLM、262K 上下文，廠商自測，我沒有驗證）：Terminal-Bench 2.1 約 77.1%、LiveCodeBench 72.2%、AIME 2026 95.3%、GPQA-Diamond 87.2%。

## billion-context 的壓縮

8 題 agent 實測沒有觸發壓縮：上下文最大只到 44,268 tokens，低於門檻。所以我另外跑了一個不壓縮就做不完的任務。

任務：目錄裡有 6 個檔案，每個約 7,750 tokens，各藏一行代碼。要求模型逐一完整讀完（不准用搜尋），最後把 6 個代碼依序寫進 `codes.txt`。6 個檔案共約 46,500 tokens，加上 19,580 tokens 的系統提示是 66,000，超過 65,536 的上下文上限。billion-context 的強制壓縮門檻設在 50%。

結果（實測，跑一次）：

- `codes.txt` 的 6 個代碼全部正確。
- 耗時 62 分鐘，12 個模型請求。
- 送到模型的 prompt 長度依序是 19.6K、20.0K、28.9K、37.8K、48.9K、21.1K、30.0K、38.9K、29.8K、21.3K、21.7K、21.9K tokens，中間下降了三次。
- 第一次和第三次下降是模型自己呼叫 `compress` 工具，日誌記錄各摺掉 3 段，分別省下約 17,742 和 17,756 tokens。
- 第二次下降是一個請求超過上限、被 basalt 以上下文超限錯誤拒絕後，billion-context 在同一個請求內重新摺疊並重送成功。
- billion-context 的日誌在結束前記錄這個 session 有 3 次已提交的摺疊。

代價也很清楚：每次壓縮都會改動 prompt 的前段，llama.cpp 的快取因此失效，要整份重讀。這次示範裡壓縮後的三次重讀各花了 635、727、474 秒。在一台讀 prompt 只有 33 到 49 tok/s 的機器上，壓縮換來的是「做得完」，不是「做得快」。

日誌裡還有 billion-context 自己的一條重複警告（`I2 violation: mid-history-rewrite`），表示 dsh 重送的歷史和它凍結的前綴不一致。這次沒有影響結果，我沒有追查原因。

## 跑 agent 時時間花在哪裡

8 題 agent 實測共 65 個模型請求，生成 37,659 tokens，花在讀 prompt 的時間是 7,231 秒，佔總時間 11,665 秒的 62%。

- dsh 加上 billion-context 的系統提示和工具定義是 19,557 tokens。在定案配置下冷讀一次要 340 到 390 秒。
- 8 題裡有 14 次完成的整份冷讀，另有 1 次讀到一半被取消。
- 原因之一是我把 llama.cpp 的提示快取設成 1 GiB 以壓低記憶體。日誌顯示它反覆擠掉舊狀態（`making room for prompt cache entry, removing oldest entry`），有一次 1,310 MiB 的狀態直接放不進去。
- 原因之二是 dsh 每個 session 會先發一個產生標題的小請求，佔走 llama.cpp 唯一的 slot。我在 8 題跑完後才把它關掉，所以上面的耗時包含這個成本。

這是低記憶體配置的直接代價：省下的記憶體換成了重讀 prompt 的時間。

另一個觀察：dsh 會把你全域的 `AGENTS.md` 規則放進模型的上下文。本機模型在 jsonpatch 題的推理裡引用了「驗證不自驗」，並試圖派一個子代理做獨立審查。那個 tool call 寫在思考區塊裡，沒有被解析，之後耗到逾時。這條規則是否是它逾時的原因，我沒有隔離驗證。

## basalt 改了什麼

本機分支 `apple-metal`，兩個提交（`1802274`、`5ac4e35`），沒有推送。

- 新增 `--llama-url` 旗標和 `serve/engine/llama.py`（約 90 行）。basalt 的 server 把 token id 送到 llama-server 的 `/completion`，自己負責編碼 prompt 和解析輸出。
- 旗標表、設定 schema、文件索引由 basalt 自己的產生器更新；新增 `docs/macos.md` 說明限制。
- 新增 4 個測試，用假的 llama-server 驗證串流、取消、錯誤處理。
- 一個獨立子代理審查了第一個提交，找到 5 個問題，我修了 4 個：串流中途出錯不再被當成正常結束、llama-server 不健康時不再崩潰、tokenizer 路徑錯誤會在啟動時報錯、不支援的取樣欄位改為拒絕。沒修的一個是取消請求要等到下一個 prompt 批次才生效。
- basalt 既有的 server 測試：2,551 通過，1 失敗。失敗的那個在未改動的程式上也失敗（macOS 的 `/var` 與 `/private/var`）。

這條路徑不支援的功能：`.basalt` 模型包、圖片和影片、文法約束（`strict` schema 與 JSON 格式會被接受但不強制）、`logprobs`、多請求並行。

## 如何重現

所有東西都在 `qwen4-lowmem/` 裡。

```sh
cd qwen4-lowmem
./start.sh                      # llama-server（:8091）加 basalt（:8092），預設是低記憶體配置
./mem.sh                        # 私有記憶體、RSS、系統釘住記憶體、swap
source ./env.sh                 # 讓 dsh 與 billion-context 的狀態都留在這個資料夾
cd 你的專案 && dsh headless --permission-mode workspace-write --approval-policy never "任務"
./stop.sh
```

- 換配置：`LLAMA_FLAGS='-ngl 99' ./start.sh` 是全放 Metal；`LLAMA_FLAGS='-ngl 99 --cpu-moe' ./start.sh` 是只放稠密層。
- 重跑量測：`./measure.sh 標籤 [llama-server 旗標]`。
- 重跑實測：`cd eval && python3 run_agentic.py 標籤`、`python3 run_single.py http://127.0.0.1:8092 swift-qwen4 graded/out.jsonl`。
- 過程紀錄在 `NOTES.md`，原始日誌在 `logs/`，評分結果在 `eval/graded/`。

## 沒做與沒驗證的事

- basalt 的 CUDA 引擎沒有移植到 Metal。那是數十萬行 CUDA 核心的工作量，不是這次改動的範圍。
- 沒有量 8-bit KV 和 IQ3_S 量化相對原始權重的品質損失。
- 沒有在更大的提示快取、或關掉標題請求的條件下重跑 8 題，所以「冷讀可以省掉多少」沒有數字。
- 沒有在不注入 `AGENTS.md` 的條件下重跑失敗的題目。
- 每題只跑一次，沒有重複試驗。
- 圖片輸入沒有接。

## 過程中動到專案資料夾以外的地方

- 第一次安裝 billion-context 時，npm 往上找到 `/Users/mac/package.json`，把套件裝進了家目錄。我已用 `npm uninstall` 移除，`package.json` 回到只有 `performative-ui`。
- 你原本的 `~/.dsh`、`bili`（Bilibili CLI）、Homebrew 的 llama.cpp 都沒有改動。
- Hugging Face 的下載只用了公開檔案，沒有帶任何帳號資訊。
