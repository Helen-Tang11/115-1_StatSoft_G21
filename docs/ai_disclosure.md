# AI 使用揭露（G21：月中預算超支預測）

更新日期：2026-12-22　依據：課程指引 v1.1 第 06 節「AI 協作流程」與附錄 B。

整理來源：

1. 〈湯愛蘭用AI對話紀錄.docx〉：分為 ChatGPT、Claude、Gemini 三段。
2. 本組在 claude.ai 與 Claude 的另一段長對話（2026-12-03 至 2026-12-22），下稱「Claude 對話 B」。

原始提示照組員實際輸入的文字節錄，未改寫（含原本的拼字錯誤）；組員實際上用了中文、英文、越南文三種語言，非中文的提示在原文後附上中文翻譯（標示「中譯」），以原文為準。所有數字都由程式輸出，並經自動測試、R 交叉檢核或重跑驗證，不直接採用 AI 在對話中說的數字。

## 1. 使用的工具

| 工具 | 操作者 | 主要用途 | 費用 | 紀錄來源 |
|---|---|---|---|---|
| ChatGPT（OpenAI，網頁版；模型版本【請確認】） | 湯愛蘭 | 專案剖析、依指引嚴格審查（v3、v14）、統計修正 v4、計算機類別功能 v7–v12、資料警告定位、合成資料、授權文字草稿 | 免費版，無額外費用 | 對話紀錄檔「ChatGPT」段 |
| Claude（Anthropic，claude.ai；依原紀錄為 Claude Sonnet 5.5） | 湯愛蘭 | 重寫模擬器與回測（budget_sim_v2）、套回網頁版面、依指引整理成果包、消費類別計算機（v3）、v12 問題盤點、補入組別紀錄（v13） | 免費版，無額外費用 | 對話紀錄檔「Claude」段 |
| Gemini（Google，網頁版；模型版本【請確認】） | 湯愛蘭 | 評估 ChatGPT 的分析、說明交叉驗證、尋找資料集、判斷成果路線、起草提案表格 | 免費版，無額外費用 | 對話紀錄檔「Gemini」段 |
| Claude（Anthropic，claude.ai；本段對話目前為 Claude Opus 5.5 | 黄琬鎔 | 第一版分析流程（Python＋R）、資料檢查 skill、計算機、授權查核、報告／簡報／講稿／README／網站、v14 檢查、v15 類別邏輯修正、v16 分來源回測 | 付費方案 Pro；由【黄琬鎔】個人訂閱） | Claude 對話 B（分享連結：https://claude.ai/share/63bac679-86af-4981-a802-c216b071c245） |

## 2. 協作流程

組員提出需求 → AI 產生草稿或程式 → **組員審查並決定採納、修改或拒絕** → 自動測試、瀏覽器實測、R 交叉檢核、重跑 → 修正並記錄 → **組員確認後才放進交件版本**。

重要結果會交給另一個 AI 交叉審查，再由組員決定：

- ChatGPT 的初版剖析交給 Gemini 評估。
- v14 同時由 ChatGPT 與 Claude 審查，兩者都指出類別計算邏輯有問題。
- ChatGPT 對「滾動起點回測」的建議交給 Claude 檢查。

## 3. 協作紀錄總表

編號：C＝Claude 對話 B、K＝對話紀錄檔中的 Claude、P＝ChatGPT、G＝Gemini。日期有「約」字的，是依檔名、版本與上下文推定，【請組員確認】。

| 編號 | 日期 | 工具 | 原始提示（節錄） | AI 主要產出 | 人的決定與理由 | 驗證 |
|---|---|---|---|---|---|---|
| C01 | 2026-12-03 | Claude（B） | 「我有一個期末專案要做…你看看可以幫你解決問題嗎？」、「開始」 | 第一版流程：資料清理、逐日 bootstrap 蒙地卡羅、回測、情境分析；R 版回測 | 採納。題目、主問題與四份資料由組員提供並決定 | pytest、R `backtest.R` 與 Python 比對 |
| C02 | 2026-12-03 | Claude（B） | 「我應不應該做一個網站…」、「要」 | 離線可用的超支機率計算機 | 採納。組員決定要做互動網頁作為展示 | 網頁 JavaScript 與 Python 一致性測試 |
| C03 | 2026-12-03～05 | Claude（B） | 「nguồn và giấy phép phải làm sao」、「license other thì sao」、「trừ link đầu mình không dùng đến」<br>中譯：「資料來源和授權要怎麼處理？」、「授權寫 Other 的話怎麼辦？」、「除了第一個連結，我們不會用到」 | 逐一查核四份資料的授權；C 為 Other（無條款）、D 未標示授權，建議不重新散布 | **組員決定**：不使用第一個連結的資料；C、D 原始檔不公開，只放連結（`.gitignore`） | 人工打開 Kaggle／GitHub 頁面核對 |
| C04 | 2026-12-03 | Claude（B） | 「có」（同意建立 skill）<br>中譯：「好」 | `budget-data-check` skill：分析前檢查類別對照與合併列數，有 FAIL 就停止；正常與故意做壞的資料各跑一次 | 採納。skill 擋下重複類別造成的 169 列膨脹 | `docs/skill_runs/`、`tests/test_skill_data_check.py` |
| C05 | 2026-12-05～07 | Claude（B） | 「bạn tóm tắt lại… file word bằng tiếng trung phồn thể」、Windows 執行錯誤截圖<br>中譯：「請你整理成…繁體中文的 Word 檔」 | 進度報告 Word；Windows 安裝與執行問題排除 | 採納。問題與解法寫進 README「已知問題」 | 組員在 Windows 依 README 重跑，`01_clean.py` 輸出一致 |
| G01 | 約 2026-11～12 | Gemini | 「Please take the main research of my project than use this page to write… You are a collge student, write in chinese and fill into the table」、「Please find files that fit this requirements」、「What is this? And why do I need it?」（交叉驗證）<br>中譯：「請根據我專題的主要研究，用這一頁來寫…你是大學生，用中文寫並填進表格」、「請找符合這些條件的檔案」、「這是什麼？為什麼我需要它？」 | 提案表格草稿、資料集網站與候選資料、交叉驗證說明、成果路線判斷（資料分析為主） | 【請填：提案採納了哪些、改了哪些】。未採用 Gemini 推薦的新資料集 | 組員對照指引第 01 節 |
| P01 | 約 2026-12-13 | ChatGPT | 「Please help me to analyze what this folder is analyzing and give a list of problems」<br>中譯：「請幫我分析這個資料夾在分析什麼，並列出問題清單」 | 專案剖析與約 20 項問題（研究問題太廣、獨立性假設、樣本少等） | 採納，作為改版依據 | 交給 Gemini 評估（G02） |
| G02 | 約 2026-12-13 | Gemini | 「This is chatgpt answers, what do you think about it? Do you support it?」<br>中譯：「這是 ChatGPT 的回答，你怎麼看？你支持嗎？」 | 支持大部分問題，建議聚焦一個方法實驗 | 採納「聚焦預測準確度」的方向 | — |
| K01 | 2026-12-14 | Claude（紀錄檔） | 「I want to use this file as cross validate. Please generate new budget simulator and make it as a folder. Please fix the problems for me so the simulator can be accurate and logic.」<br>中譯：「我想用這個檔案做交叉驗證。請產生新的預算模擬器並做成資料夾，並幫我修正問題，讓模擬器準確又合乎邏輯。」 | budget_sim_v2：先抽月份再抽天、機率版線性外推基準；測試星期、週區塊、近期視窗抽樣 | 採納逐月抽樣（涵蓋率 86%→91%）與公平基準。**拒絕**星期、週區塊、近期視窗抽樣：回測沒有明顯改善 | 回測 Brier 與涵蓋率 |
| K02 | 2026-12-14 | Claude（紀錄檔） | 「Can you display it like this?」<br>中譯：「可以顯示成這樣嗎？」 | 新模擬器套回原網頁版面 | 採納 | 瀏覽器開啟檢查 |
| K03 | 2026-12-14 | Claude（紀錄檔） | 「Please help me check whether my project fullfill the professor guidelines, if not please automatically fix it and generate a new file for me.」<br>中譯：「請幫我檢查專題是否符合老師的指引；如果不符合，請自動修正並產生新檔案給我。」 | 依指引補文件、整理成果包，列出組員要做的事 | 採納整理結果；組員負責的項目另列待辦 | — |
| K04 | 2026-12-16 | Claude（紀錄檔） | 「Please add choices for each consumption category using the Statsoft G00 file and other files to support… users can choose only one expenditure amount (big, medium, or small) and mix and match… give box to input the amount of money for each category.」<br>中譯：「請參考 StatSoft G00 檔案和其他檔案，為每個消費類別加入選項…使用者每類只能選一種支出金額（大、中、小），可以混搭…並給每個類別一個輸入金額的方框。」 | 依消費類別輸入的計算機（小／中／大＋金額）、主計總處換算、類別模式驗證、報告產生腳本 | 採納。初版有錯誤（ERR-02），修正後才採用 | 瀏覽器實測、新增 JS 與 Python 一致性測試 |
| C06 | 2026-12-12～17 | Claude（B） | 「có」（報告大綱）、「viết giúp mình một bản giải thích từng file trong zip bằng tiếng anh」、「muốn làm video… sẽ nói gì」、「có」（簡報）<br>中譯：「好」、「幫我寫一份英文說明，解釋 zip 裡的每個檔案」、「想做影片…要講什麼」、「好」 | 報告草稿、英文程式說明、影片腳本、14 張簡報 | 採納為草稿，數字由組員對照程式輸出 | 數字對照 `output/` |
| P02 | 約 2026-12-17 | ChatGPT | 「Please check whether there are some problems for the project and whether it's already fullfill the guidelines (strictly check and give list)」<br>中譯：「請檢查專題有沒有問題、是否已符合指引（嚴格檢查並列出清單）」 | v3 不合規清單（時間資料洩漏、涵蓋率過度彙總、R 未執行、缺首頁／簡報／影片等） | 採納。決定保留 v3 為基礎修正，不重做 | — |
| P03 | 約 2026-12-17 | ChatGPT | 「If there is issue that needs me to solve first by myself, please give the list.」<br>中譯：「如果有需要我自己先處理的問題，請列出清單。」 | 列出必須由組員決定的事項 | **組員決定**：四份資料下載日 2026-12-03；動機為大學生生活費；類別爭議項目的處理。當時曾考慮排除 Job、Hair Cut、Cable、Home、原始 Other，並把 Fines 歸到 Other；2026-12-22 組員**改為全部保留**（見第 4 節） | 人工查核原始頁面 |
| P04 | 約 2026-12-17 | ChatGPT | 「Please show me the path of the data for these warnings」、「Please partially exclude 25 unusual transactions」<br>中譯：「請告訴我這些警告對應的資料路徑」、「請部分排除那 25 筆異常交易」 | 警告的原始檔路徑與行號：R02（B 的 14 筆零元）、R03（B 的 530 筆疑似重複）、O01-A／B／C（A 7 筆、B 5 筆、C 25 筆大額） | 組員要求部分排除 C 的 25 筆；AI 反問是否只排除其中 Home 類。**尚未定案**【待確認】 | 組員依行號打開原始檔抽查 |
| P05 | 約 2026-12-17 | ChatGPT | 「What is the difference between these three keys?」<br>中譯：「這三個標準有什麼差別？」 | 說明 Brier、90% 涵蓋率與兩者兼顧的差別 | **組員選擇兩者兼顧**：先看涵蓋率，再比 Brier。因此預設採逐月抽樣（Brier 0.169、涵蓋率 91%），不採 Brier 略低但涵蓋率只有 86% 的逐日抽樣 | 回測結果表 |
| P06 | 約 2026-12-17 | ChatGPT | 「I want to use this file as cross validate. Please generate new budget simulator and make it as a folder.」（Year14.xls）<br>中譯：「我想用這個檔案做交叉驗證。請產生新的預算模擬器並做成資料夾。」 | 指出 Year14.xls 是年度類別百分比，不能驗證每日預測；工具失敗，未產生資料夾 | **拒絕**當作交叉驗證資料。主計總處 114 年第 1、14 表只用來換算新台幣 | 人工確認檔案結構 |
| P07 | 2026-12-21 | ChatGPT | 「Please give me correction that I need to do for the pasted text previously. Just write in text, do not correct anything from the folder」、「Please correct my folder and explain how you correct it」<br>中譯：「請針對我之前貼上的內容，告訴我需要做哪些修正。只用文字寫，不要改資料夾裡的任何東西」、「請修正我的資料夾，並說明你怎麼修正」 | v4：修正類別模式的時間資料洩漏（第 10 天 Brier 0.215→0.225）、分條件涵蓋率、術語更正、加入回歸測試 | 採納。接受較差但正確的 0.225 | pytest 32 項通過；`docs/correction_log_2026-12-21.md` |
| P08 | 2026-12-21 | ChatGPT | 「Please add a section of people can choose the categories of consumption. Section name is Category, it can be minimize or maximize…」、「为什么我加了类别之后剩下每天平均还能花还有简单外推的部分不能改變數子呢？」<br>中譯：「請加一個讓使用者選擇消費類別的區塊，名稱叫 Category，可以收合或展開…」；第二句原文即為中文 | 可展開的 Category 區塊（v7）；解釋兩個數字只依已花金額計算 | **修改**：組員實測後要求數字要隨類別變動 | 組員在瀏覽器實測 |
| P09 | 2026-12-21 | ChatGPT | 「Please collect all the categories into the section called category… Please only show 餐飲外食, 服飾與購物, 娛樂休閒與旅遊, 醫療健康, 學習與教育…」<br>中譯：「請把所有類別集中到名為 category 的區塊…只顯示餐飲外食、服飾與購物、娛樂休閒與旅遊、醫療健康、學習與教育…」 | v12：五個類別、類別金額在內部加進已花金額 | 採納。**後來發現這個做法會重複計算**（ERR-03），在 v15 改回 | 92 項測試通過，但當時沒有瀏覽器自動測試 |
| P10 | 2026-12-21 | ChatGPT | 「Have you fix this problem on that folder?」、「Please fix issue 8… as soon as possible」<br>中譯：「你有在那個資料夾修好這個問題嗎？」、「請盡快修正第 8 項問題…」 | 誠實說明只部分完成；後來表示無法存取檔案、未修改 | 接受盤點結果；未完成項目列入待辦 | 組員確認檔案沒有被改動 |
| K05 | 2026-12-21 | Claude（紀錄檔） | 「Please anaylze the folder and identify what problems you can help me fix and what problems need to be fix by myself.」、「What is this?」<br>中譯：「請分析這個資料夾，找出哪些問題你能幫我修、哪些要我自己修。」、「這是什麼？」 | 補入組別、成員、會議與下載日（v13）；列出紀錄之間的矛盾（AI 工具、C 授權、D 公開、類別排除、日期） | 組員回覆：「You can use it; it can be use publicly.」（中譯：「可以使用，也可以公開。」）（C、D）。**這是組員的判斷，仍須向教師確認**（見第 7 節） | — |
| P11 | 2026-12-22 | ChatGPT | 「Please strictly point out the problems and check whether it fits the guideline」（v14）<br>中譯：「請嚴格指出問題，並檢查是否符合指引」 | 類別計算邏輯不清楚、文件出現完整學號、README 與 v14 不符、缺首頁與交件材料 | 採納 | 與 C07 交叉比對 |
| C07 | 2026-12-22 | Claude（B） | 「請幫我檢查這個專題 有沒有任何問題，還有跟老師的要求缺了什麼」 | 全新環境重跑 v14：92 項測試通過、輸出可重現；發現 06 缺 `fig/` 資料夾（ERR-05）、R 從未執行、報告會被 09 覆蓋；瀏覽器實測確認類別重複計算（ERR-03） | 採納 | 實際重跑與瀏覽器操作 |
| C08 | 2026-12-22 | Claude（B） | 「好」、「在計算機上可以跟使用者說明類別是預計嗎」 | v15：類別金額改為「本月預計」、只調整未來支出、不加進已花；未勾類別用典型參考金額；欄位改名「本月預計（元）」；新增 2 項測試 | **組員決定**類別的意思是「本月預計」 | 94 項測試通過；瀏覽器實測機率隨金額單調上升 |
| P12 | 2026-12-22 | ChatGPT | 「Please summarize what you want to fix and what Rolling-origin Backtest is in chinese」<br>中譯：「請用中文整理你建議修正的內容，並說明什麼是滾動起點回測」 | 建議擴大滾動起點回測、分來源呈現、增加真實資料 | 交給 Claude 檢查（C09） | — |
| C09 | 2026-12-22 | Claude（B） | 「有這個意見，你幫我看看」、「好」 | 指出回測本來就是擴張視窗的滾動起點回測，68 個月已全部使用；固定 12 個月訓練會讓 B、D 沒有測試月。v16：新增分來源回測表、報告限制改寫 | **修改後採納**：採用分來源呈現與樣本數限制；**拒絕**固定 12 個月訓練。結果誠實寫出模擬只在 A、C 勝過基準，在 D 明顯較差 | 95 項測試通過；全新環境重跑 |
| P13 | 2026-12-22 | ChatGPT | 「Please generate transaction files with these numbers (do not add new transactions to existing files)」<br>中譯：「請用這些數量產生交易檔案（不要在現有檔案中新增交易）」 | 288 個合成月份（seed 20261222），另存，不改原始檔 | **不用於分析**：合成月份不是真實觀測，不能當作新增測試樣本或宣稱準確度提升。v16 沒有使用任何合成資料 | 確認交件專案內沒有合成檔 |
| P14 | 2026-12-22 | ChatGPT | 「What can I write for license.md」、「Write in chinese but with budget_sim_v14_no_small_large version.」<br>中譯：「license.md 可以寫什麼？」、「用中文寫，但以 budget_sim_v14_no_small_large 版本為準。」 | 授權文件建議分成程式、資料、衍生資料、字型與素材五部分 | 【請填：採納哪些內容】 | 對照 `docs/licenses.md` |
| C10 | 2026-12-22 | Claude（B） | RStudio 執行畫面截圖 | 判讀 R 檢核：4 個預測日全部在容差內；存檔失敗是因為直接在壓縮檔內開啟 R 檔 | 組員依說明用 `setwd` 重跑【請確認已存出 `r_vs_python.csv`】 | R 4.6.1：0.221／0.214／0.180／0.169，Python 0.220／0.214／0.180／0.168 |
| C11 | 2026-12-22 | Claude（B） | 「幫我們解釋我們的計算機」、「幫我做這些」（README、舊文件、簡報、講稿與字幕、網站）、本揭露文件 | 依 v16 數字更新 README、簡報、影片講稿與 SRT、G21 網站套件；整理本文件 | 採納為草稿；姓名、連結、授權等由組員填寫 | 檔名規則與連結檢查 |

## 4. 組員做的重要決定

- **題目與範圍**：預測本月**變動支出**是否超過預算；固定支出先從預算扣掉，不含收入與存款。
- **資料**：使用 A、B、C、D 四份資料，不使用第一個候選連結。C、D 原始檔不公開。下載日為 2026-12-03。
- **方法選擇**：先看 90% 涵蓋率、再看 Brier，因此預設逐月抽樣。這是看過回測結果才選的，報告中標明為探索性選擇。
- **類別爭議項目全部保留，不排除**（2026-12-22 更正先前的排除構想）。這些是真實發生的支出，排除會低估月底總額，讓超支機率偏低。目前的歸類如下：

  | 項目 | 來源 | 必要／非必要（`category_map.csv`） | 消費類別（`consumption_category_map.csv`） |
  |---|---|---|---|
  | Job | B | 必要（工作相關支出） | 其他 |
  | Fines | B | 必要（已發生，無法避免） | 其他 |
  | Other | A、B | 非必要（用途不明，保守歸類） | 其他 |
  | Others | C | 依 C 原始的四類分組 | 其他 |
  | Hair Cut | C | 依 C 原始的四類分組 | 其他 |
  | Cable | C | 依 C 原始的四類分組 | 娛樂休閒與旅遊 |
  | Home | C | 依 C 原始的四類分組 | 居家用品 |

  C 的必要／非必要沿用資料提供者自己的分類（Survival、Unexpected、Optional、Obligation），所以 C 的細項沒有另外歸類。
- **不採用 Year14.xls 作交叉驗證**；主計總處資料只用於新台幣換算。
- **接受時間資料洩漏修正**，採用較差但正確的類別模式 Brier（0.225）。
- **計算機**：移除小／中／大預設值（v14）；類別金額定義為「本月預計」（v15）。
- **回測呈現**：誠實列出分來源結果，不以合成資料增加樣本數（v16）。

## 5. AI 錯誤與修正紀錄

| 編號 | 問題 | 發現方式 | 修正與驗證 |
|---|---|---|---|
| ERR-01 | 類別模式驗證用到測試月之後的資料（時間資料洩漏），第 10 天 Brier 0.215 偏樂觀 | ChatGPT 依指引審查（P02） | v4 加入時間切點與回歸測試，重算為 0.225 |
| ERR-02 | 第一版類別計算機的超支機率永遠小於 1% | 組員在瀏覽器實測發現不合理 | 原因是少乘一個換算單位；修正後新增 JS 與 Python 一致性測試 |
| ERR-03 | v12 只勾一個類別時，其他類別變成 0；類別金額同時加進已花金額又放大未來支出，造成重複計算（例：只勾餐飲外食、金額 0，機率從 32% 掉到 <1%） | ChatGPT（P11）與 Claude（C07）審查 v14，Claude 用瀏覽器實測確認 | v15 改為「本月預計」規則，抽出 `categoryAmounts()` 並新增 2 項測試 |
| ERR-04 | 線性外推基準只輸出 0 或 1，對它不公平，讓模擬看起來比實際好 | Claude（K01）重寫時發現 | 改為機率版，基準 Brier 從 0.283 進步到 0.195 |
| ERR-05 | `06_improved_analysis.py` 在全新環境會因缺少 `fig/` 資料夾而中止 | Claude 清空 `output/` 重跑（C07） | 加入建立資料夾的程式碼，全新環境重跑通過 |
| ERR-06 | 附錄 B 把 R01–R11 的工具都寫成 Gemini，但對話紀錄顯示這些輪次是在 ChatGPT 進行 | Claude（K05）指出不一致，本次整理時對照紀錄確認 | 本文件依對話紀錄更正；附錄 B【請同步改為 ChatGPT】 |
| ERR-07 | AI 有時無法執行或產生檔案（P06 Year14、P10 修正第 8 項） | AI 自行說明未完成 | 組員確認檔案沒有被改動，沒有把未完成的工作寫成已完成 |

## 6. 未採用的 AI 建議

- 星期、週區塊、近期視窗抽樣：回測沒有明顯改善（K01）。
- 以 Year14.xls 作交叉驗證：資料是年度百分比，不能驗證每日預測（P06）。
- 固定 12 個月訓練的回測：B、D 只有 11、10 個月，會沒有任何測試月（C09）。
- 以合成交易資料增加樣本數：不是真實觀測（P13）。
- Gemini 推薦的新資料集：時間不足且授權待查，未納入（G01）。

## 7. 尚待組員確認（交件前必須處理）

1. **工具版本與方案**：ChatGPT、Gemini 的模型版本；Claude 對話 B 的操作者與付費方案名稱。（費用已確認：除 Claude 對話 B 為付費方案外，其餘皆為免費版。）
2. **類別排除決議（已處理）**：2026-12-22 組員決定全部保留、不改程式，並更正決議紀錄（第 4 節）。附錄 B 的 R04「排除 Job／Hair Cut／Cable／Home／原始 Other；Fines 歸 Other」也要改成「全部保留，維持目前歸類」。
3. **O01-C**：C 的 25 筆大額交易要「部分排除」哪些，尚未定案；目前全部保留。
4. **C 的授權**：附錄 B 寫 CC0，`docs/licenses.md` 與 Kaggle 頁面寫 Other（無條款）。請重新查核並統一。
5. **C、D 是否可公開**：組員表示可以公開，但需記錄由誰、何時同意；計算機內含 C、D 的彙整數值，公開前須向教師確認。
6. **學號**：`docs/meetings_and_roles.md` 與報告產生腳本（`09_make_report.py`）含完整學號，公開前請刪除或遮蔽。
7. **公開對話紀錄**：〈湯愛蘭用AI對話紀錄.docx〉去識別化後的公開連結【請填】；Claude 對話 B 的分享連結【請填】。
8. **對應 commit**：各修正版本的 commit SHA【建立 `final-v1.0` 後填入】。
9. **附錄 B**：工具欄更正為 ChatGPT，並與本文件的編號對應。
