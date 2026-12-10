# B. YouBike 2.0 公開資料來源語意（臺大校園再平衡 RL 專案）

調查日：2026-12-02。只用公開來源，沒有讀使用者電腦或專案舊文件。

標籤定義：
- **已查證**：我讀到原文，或我自己量測。「第三方實測」表示別人下載原始檔後留下的紀錄，我讀了紀錄，但沒有自己下載那個檔。
- **推論**：由已查證的事實推出，沒有來源直接寫明。
- **未找到**：查過，但沒有公開來源。

我自己的量測程式與逐日結果放在 `/mnt/user-data/outputs/survey/B_scripts/`，重跑方式見附錄。

---

## 1. 十行摘要

1. 租借紀錄是一列一筆租借，官方欄序為借車時間、借車場站、還車時間、還車場站、借用時長、車種、借用日期；索引列出 2020-04 到 2026-09 共 78 個月 zip（已查證）。
2. 借還時間只到整點，分秒全為 0；借用時長到秒；沒有 trip ID、卡號、車號、站號，站點只有中文站名（已查證，三個獨立第三方實測）。
3. 檔案只含在臺北市借出的車：還到新北的有，從新北借來還到臺大的沒有（已查證，第三方實測）。臺大公館一帶隔新店溪與新北永和相鄰，校內站的還車量會被低估（推論）。
4. 格式逐月不同：2024-10 以前 6 欄，2024-11 起加「車種」；表頭有無因月而異；部分月份有非法 UTF-8、`?` 與截斷站名（已查證，第三方實測）。
5. 官方沒有說明是否含調度或維修移車，也沒有說明排除短旅次或同站借還（未找到）。同站借還約 6.5%，時長 0 與超過 24 小時的列都在，看不出有過濾（推論）。
6. 即時 API 文件寫每 1 分更新。我量了 287 次抓取，整份資料的 `updateTime` 落後抓取時間 p99 為 1.45 分（已查證）。
7. `total` 已改名 `Quantity`（2026-12-02 讀即時 JSON，已查證）。4,114 萬列快照中，可借加可還從未超過總格數，但 23% 的列小於總格數（已查證，自測）。
8. 可借車數是否含 2.0E、是否扣掉故障車，官方欄位說明沒寫（未找到）。北市自己的見車率把停在柱上的故障車也算「有車」（已查證，報導者引交通局）。
9. 社群快照 tses89214 每 10 分鐘抓一次並去重，2024-05-03 到 2025-06-22 共 416 個日檔無缺檔，但 43 天有 1 小時以上空窗，2024-10 最嚴重，之後停更（已查證，自測）。`infoTime` 的更新方式在 2025 與 2026 不同（已查證，自測）。
10. 2.0 滿站時可用 App「無位可還」取得免費緩衝時間（2022-12-05 上線）；2026 起「友愛接力」獎勵滿站借、空站還。我沒有找到任何把快照存量變化和每小時借還對帳的研究（未找到）。

---

## 2. 各資料來源

### 2.1 臺北市公共自行車2.0租借紀錄（YouBike2.0 票證刷卡資料）

**連結**
- data.taipei 資料集頁：<https://data.taipei/dataset/detail?id=c5924c17-25db-4f1e-99c4-f8ada40f2445>
- 月檔索引 CSV（data.taipei）：<https://data.taipei/api/frontstage/tpeod/dataset/resource.download?rid=1105750a-e8f5-4b89-9f7f-006493bb6de7>
- 月檔索引 CSV（tcgbusfs 舊副本）：<https://tcgbusfs.blob.core.windows.net/dotapp/youbike_second_ticket_opendata/YouBikeHis.csv>
- data.gov.tw：<https://data.gov.tw/dataset/150635>。本次 WebFetch 連續多次回報 robots.txt 無法讀取，沒有讀到。第三方 repo 記錄該頁內容與 data.taipei 相同（見下）。
- 月檔網址樣式：`https://tcgbusfs.blob.core.windows.net/dotapp/youbike_second_ticket_opendata/YYYY/YYYY-MM/YYYYMM_YouBike2.0票證刷卡資料.zip`

**查證方式**
- 我讀了 data.taipei 資料集頁與兩份索引 CSV。
- 我無法下載 zip。工作環境的 shell 連不到 tcgbusfs，WebFetch 對 zip 只回 binary。
- 欄位內容、時間精度、異常值改用三個獨立 repo 的實測紀錄：
  - kuku0508/YouBike-Road-Risk-Analysis 全檔掃描 2023-01 到 2024-12 共 24 個月、9,270 萬列：[data-audit.md](https://github.com/kuku0508/YouBike-Road-Risk-Analysis/blob/main/notes/data-audit.md)、[schema-compatibility.md](https://github.com/kuku0508/YouBike-Road-Risk-Analysis/blob/main/notes/schema-compatibility.md)、[data-quality-profile.md](https://github.com/kuku0508/YouBike-Road-Risk-Analysis/blob/main/notes/data-quality-profile.md)
  - xinnians/youbike-flow 實測 2026-05 到 07：[README](https://github.com/xinnians/youbike-flow)
  - tunglinn/youbike-analysis 實測 2026-07：[data/README.md](https://github.com/tunglinn/youbike-analysis/blob/main/data/README.md)（筆數與檔案大小）、[notebook](https://github.com/tunglinn/youbike-analysis/blob/main/notebooks/mrt_youbike_disruption.ipynb)（時間只到小時）

**記錄什麼**
- data.taipei 描述為提供借車、還車時間及場站資料（已查證，[data.taipei](https://data.taipei/dataset/detail?id=c5924c17-25db-4f1e-99c4-f8ada40f2445)）。
- 資料集頁的「主要欄位說明」描述的是索引檔的六欄：`發布機關名稱、機關代碼、UpdateTime、SrcUpdateTime、fileinfo、fileURL`。月檔欄位寫在「備註」裡（已查證，同上）。
- 備註原文：「各月份資料欄位順序為借車時間、借車場站、還車時間、還車場站、借用時長、車種、借用日期」（已查證，同上）。
- 一列代表一筆租借。官方沒有正式定義「一筆」（未找到）。第三方的判讀是一列即一旅次（推論，kuku0508）。

**月檔欄位**

| 位置 | 官方中文欄名 | 有表頭時的英文欄名 | 內容與精度 | 標籤與來源 |
|---|---|---|---|---|
| 1 | 借車時間 | `rent_time` | `YYYY-MM-DD HH:MM:SS`，分秒全為 0，等於只到小時 | 已查證，第三方實測（kuku0508、youbike-flow、tunglinn） |
| 2 | 借車場站 | `rent_station` | 中文站名，無 `YouBike2.0_` 前綴，無站號 | 已查證，第三方實測（kuku0508） |
| 3 | 還車時間 | `return_time` | 同借車時間，只到小時 | 已查證，第三方實測 |
| 4 | 還車場站 | `return_station` | 中文站名，含新北市站名 | 已查證，第三方實測 |
| 5 | 借用時長 | `rent` | `H:MM:SS`，到秒，與整點時間差不一致是常態 | 已查證，第三方實測（kuku0508） |
| 6 | 車種 | `bike_type` | `一般車`／`電輔車`，2024-11 起才有 | 已查證，第三方實測（kuku0508） |
| 7 | 借用日期 | `infodate` | `YYYY-MM-DD`，逐列等於借車時間的日期 | 已查證，第三方實測（kuku0508，2023-11） |

**時間粒度**
- 借還時間只到小時（已查證，三個 repo 獨立實測）。2023-11 有 2,198,576 列（約 75%）借還落在同一個整點（已查證，第三方實測，kuku0508）。
- 整點是無條件捨去還是四捨五入，官方沒有說明（未找到）。
- 借用時長到秒。全期中位數 551 秒（9 分 11 秒），P99 7,154 秒（已查證，第三方實測，kuku0508 data-quality-profile）。
- 這不是系統內部的精度。臺大經濟所碩士論文寫明，內部票證資料標示「借車」或「還車」並記到秒（已查證，[常華珍 2025，p.14](https://tdr.lib.ntu.edu.tw/retrieve/a24fb379-557e-41a8-a7b0-4b340ac3ee12/ntu-113-2.pdf)）。所以開放版是另外粗化過的（推論）。

**涵蓋月份**
- data.taipei 索引有 78 列，從 2020-04 到 2026-09，中間無缺月。2026-08 與 2026-09 兩列的 `UpdateTime` 都是 2026-11-17（已查證，[data.taipei 索引](https://data.taipei/api/frontstage/tpeod/dataset/resource.download?rid=1105750a-e8f5-4b89-9f7f-006493bb6de7)）。
- tcgbusfs 的 `YouBikeHis.csv` 是舊副本，只到 2026-07（76 列，`UpdateTime` 2026-09-07）（已查證，[YouBikeHis.csv](https://tcgbusfs.blob.core.windows.net/dotapp/youbike_second_ticket_opendata/YouBikeHis.csv)）。程式請讀 data.taipei 那份。
- 新月份是好幾個月一批釋出，落後約 2 個月（推論，依兩份索引的 UpdateTime）。
- 2.0 試辦從 2020-01-15 在公館與臺大校園開始，102 站、500 輛（已查證，[數位時代 2020-04-15](https://www.bnext.com.tw/article/56270/youbike2.0)）。索引卻從 2020-04 才開始，2020-01 到 03 的試辦期沒有開放檔（已查證，索引）。

**已知怪癖**（都已查證，第三方實測，除非另註）
- **格式版本**：2023-01 到 2024-10 為 6 欄，沒有車種。2024-11 起為 7 欄（kuku0508 schema-compatibility）。
  - 2.0E 在雙北 2024-08-30 啟用（已查證，[新頭殼 2024-08-30](https://newtalk.tw/news/view/2024-08-30/934455)）。
  - 2024-09 與 2024-10 檔裡的電輔車旅次是混在裡面還是被排除，未找到說明。
- **表頭**：2023-01 到 05 有英文表頭，2023-06 到 2024-12 沒有，2026-07 又有（kuku0508）。
- **編碼**：2023-03 到 07、2024-07 到 12 的站名欄有非法 UTF-8，影響 181,703 列。另外有 `?`（342,114 列）、原生 `�`（145,367 列）與括號不平衡的截斷站名（1,213,059 列）（kuku0508 data-quality-profile，2023-01 到 2024-12）。
  - youbike-flow 認為罕用字不在 Big5 字集，所以變成 `?`。這點它自己標為推論。
- **站名**：沒有站號。帶 `_1` 之類後綴的站名在官方站表裡是不同站號，不能直接去掉後綴（kuku0508）。
  - 臺北與新北有 5 個同名站（youbike-flow）。
  - 站點改名後，新舊站號可以相同（youbike-flow 的 station_aliases）。
- **地理範圍**：借車站沒有任何一個是新北專屬站名，還車站則含新北（youbike-flow README，2026-05 到 07）。
  - 只出現在還車欄的名稱有 958 種，佔 2.12% 的列（kuku0508，2023-11）。
- **完全相同的列**：2023-01 到 2024-12 有 637,221 列落在完全相同的群組。沒有 trip ID，分不出是重複匯入還是不同人在同一小時騎同一條起訖（kuku0508）。
- **極端時長**：時長為 0 的有 362 列，超過 24 小時的有 6,988 列，最長約 87,648 小時（kuku0508）。
  - 還車早於借車：0 列。
  - 跨午夜：348,404 列。
- **缺站名**：借車站缺 272 列，還車站缺 397 列，全期合計（kuku0508）。
- **月底**：2023-11 檔沒有任何 12 月的還車時間（kuku0508）。跨月旅次是歸借車月、被截掉、還是被丟掉，未找到說明。
- **資料缺漏日**：2026-07-10 早上 8 點後沒資料、07-11 整天沒資料、07-12 早上 7 點前沒資料。youbike-flow 推測是颱風停止營運，它自己標為不確定。
- **量級**：2026 上半年日均租借 23.4 萬次（已查證，[聯合報 2026-07-29](https://udn.com/news/story/7266/9657879)）。2026-07 月檔 7,596,992 列（tunglinn）。

### 2.2 YouBike2.0 臺北市公共自行車即時資訊（youbike_immediate.json）

**連結**
- data.gov.tw：<https://data.gov.tw/dataset/137993>
- data.taipei：<https://data.taipei/dataset/detail?id=c6bc8aed-557d-41d5-bfb1-8da24f78f2fb>
- 介接網址：<https://tcgbusfs.blob.core.windows.net/dotapp/youbike/v2/youbike_immediate.json>

**查證方式**
- 我讀了兩個資料集頁。
- 我在 2026-12-02 約 11:53 用 WebFetch 讀即時 JSON 的前 100,000 字元（全檔 882,086 字元），所以只看了一部分站點。
- 我用公開的 xinnians/youbike-flow `data` 分支量了 287 次抓取（見 2.4）。

**欄位**
- 2026-12-02 即時 JSON 的 18 個鍵（已查證）：`sno, sna, sarea, mday, ar, sareaen, snaen, aren, act, srcUpdateTime, updateTime, infoTime, infoDate, Quantity, available_rent_bikes, latitude, longitude, available_return_bikes`。
- data.gov.tw 頁面（詮釋資料更新 2024-12-05）列的是 `total` 而不是 `Quantity`，欄位沒有說明（已查證，[137993](https://data.gov.tw/dataset/137993)）。

data.taipei 的欄位說明（已查證，[data.taipei](https://data.taipei/dataset/detail?id=c6bc8aed-557d-41d5-bfb1-8da24f78f2fb)，詮釋資料更新 2026-10-05）：

表中只有 `available_rent_bikes` 一列是原文引用，其餘是我的轉述。

| 欄位 | data.taipei 說明 |
|---|---|
| `quantity` | 站點的總停車格數 |
| `available_rent_bikes` | 原文：「場站目前車輛數量」 |
| `available_return_bikes` | 空位數 |
| `act` | 全站是否禁用 |
| `mday` | 資料更新時間 |
| `srcUpdateTime` | YouBike 2.0 系統發布這次更新的時間 |
| `updateTime` | 市府大數據平台處理後寫入資料庫的時間 |
| `infoTime`、`infoDate` | 各站來源資料的更新時間，兩欄說明相同 |

**欄名改過兩次**
- 舊版欄名是 `tot`、`sbi`、`bemp`。`sbi` 的說明和現在 `available_rent_bikes` 的說明相同，`bemp` 是空位數（已查證，[LittleFish-Coder README](https://github.com/LittleFish-Coder/youbike-info-collector)）。
- tses89214 的程式註解記錄 2024-05-03 17:00 欄位無預警改變（已查證，[crawler.py](https://github.com/tses89214/youbike-historical-data/blob/main/src/crawler.py)）。
- 該 repo 直到 2025-06-22 都用 `total` 讀資料（已查證，同上）。所以 `total` 改成 `Quantity` 發生在 2025-06-22 之後、2026-09-29 之前（推論，依兩個 archive 的時間與程式）。

**更新頻率**
- 兩個資料集頁都寫每 1 分（已查證）。
- 實測 287 次抓取（2026-09-29 到 12-01），抓取時間減整份資料的 `updateTime`：p50 0.83 分、p95 1.25 分、p99 1.45 分（已查證，自測）。
- 每個站有自己的 `infoTime`。2026 的實測中，任何時段所有 `act=1` 的站，`infoTime` 都落後抓取時間 10 分鐘以內，中位數 1.5 到 1.7 分。凌晨 00 到 05 點也一樣（已查證，自測，515,048 筆站點快照）。
- 2024 到 2025 的情況不同，見 2.3。
- `infoTime` 的秒數集中在每分鐘的第 2 到 4 秒（92%），表示上游按分鐘批次寫入（推論，依自測秒數分布）。即時 JSON 前 8 站的 `mday` 等於 `infoTime`（已查證，2026-12-02）。

**available_rent_bikes 算什麼**
- **故障車**：官方說明「場站目前車輛數量」字面上是「站上的車」，不是「可借的車」。沒有說明是否扣除故障車或被鎖的車（未找到）。
  - 北市交通局向報導者說明，見車率只要柱上有一台車就計入，實務上可能因故障車停放而拉高數字（已查證，[報導者 2024-04-01](https://www.twreporter.org/a/data-reporter-taipei-youbike-free-ride-for-the-first-30-minutes)）。這說的是市府內部指標，不是 API 欄位。
  - 報導者用開放資料重算時，也把只剩故障車的站算成「見車」（已查證，同上）。這是報導者的方法限制，不等於官方對欄位的定義。
- **2.0E 電輔車**：即時 JSON 沒有分車種欄位（已查證）。TDX 的同類 API 有 `AvailableRentBikesDetail.GeneralBikes / ElectricBikes`（已查證，見 2.5）。2.0E 和 2.0 共用車柱（已查證，[中央社 2024-02-01](https://www.cna.com.tw/news/ahel/202402010304.aspx)，講的是桃園）。所以臺北 JSON 的可借數很可能含 2.0E（推論）。官方沒寫（未找到）。
- **停在柱外的車**：tses89214 全部 41,137,128 列快照中，`available_rent_bikes + available_return_bikes > total` 為 0 列（已查證，自測）。youbike-flow 2026 年的 515,048 筆啟用站快照也是 0 筆（已查證，自測）。可借數不會超過柱數，所以柱外的車不可能被算進來（推論）。

**總格數與差額**
- `total − available_rent_bikes − available_return_bikes > 0` 的比例：
  - tses89214 全期 23.0%（已查證，自測）
  - 2026 抓取 45.4%；臺大公館校區站 37.8%，差額平均佔總格數 7.4%（已查證，自測）
- 差額是故障車、停用的柱、還是封住的柱，官方沒寫（未找到）。官網 FAQ 有一題問車柱上的紅色擋片能不能拿下來停車，但答案由網頁程式載入，我讀不到（已查證題目存在，[FAQ](https://www.youbike.com.tw/region/taipei/faq/)）。
- 總格數會改。tses89214 期間臺大公館校區曾出現的 59 個站號中，有 15 站的 `total` 改變過，例如 500119006 從 32 到 92（已查證，自測）。
- 資料集頁沒有提到停用站。`act` 為 0 表示全站禁用（已查證，data.taipei）。

### 2.3 社群快照：tses89214/youbike-historical-data

**連結**：<https://github.com/tses89214/youbike-historical-data>（main，最後 commit `9d4d637`，2025-06-23）

**收集方式**（已查證，讀 README 與程式）
- README 寫每 10 分鐘呼叫一次即時 API，存進作者的 BigQuery，每天凌晨 1 點上傳前一天的 CSV。
  - 排程不在 repo 內，「每 10 分鐘」是作者自述。
  - 上傳腳本是 [upload_data.sh](https://github.com/tses89214/youbike-historical-data/blob/main/upload_data.sh)。
- 只保留 `sno, total, available_rent_bikes, available_return_bikes, infoTime`。抓取時間、`srcUpdateTime`、`updateTime` 都沒存（[crawler.py](https://github.com/tses89214/youbike-historical-data/blob/main/src/crawler.py)）。
- 匯出時用 `SELECT distinct *`，並以 `DATE(infoTime)` 切日（[db_connector.py](https://github.com/tses89214/youbike-historical-data/blob/main/src/db_connector.py)）。
  - 一列代表該站一次「新的上游回報」，不是一次抓取。
  - 站點沒有新回報時，重複列會被合併掉。
  - `infoTime` 停在舊日期的站，永遠不會被匯出（推論，依程式邏輯）。
- 站點表 `data/sites/` 只在站點資訊變動時上傳，共 261 份。

**涵蓋期間與空窗**（已查證，自測，416 個日檔全部下載）
- 日檔 2024-05-03 到 2025-06-22，共 416 個，沒有缺檔。第一天從 18:50:28 開始。
- 全期 41,137,128 列。每日站數中位 1,490，臺大公館校區站中位 58。
- 空窗偵測：一天有 144 個 10 分鐘區間。若全市某區間不到 20 列，就視為爬蟲沒在跑。
  - 348 天沒有任何空窗。
  - 43 天有 1 小時以上的空窗，35 天有 3 小時以上，29 天有 6 小時以上。
  - 有 1 小時以上空窗的天數，依月份：2024-05 1、06 2、07 5、08 6、09 3、10 17、11 3、12 4、2025-02 1、03 1。
  - 最嚴重的日子：2024-10-03 全天只有 200 列；2024-08-04、2024-10-12、2024-10-31 等日只有零星資料。逐日結果在 `B_scripts/coverage_by_day.csv`。
- 抽樣間隔：在沒有空窗的日子，取 08 到 20 點每站相鄰兩列的 `infoTime` 間隔。
  - 2024-05 到 2025-03 每月中位 10.1 到 11.0 分，p10 約 6 分，p90 約 22 到 24 分。
  - 2025-04-09 到 2025-05-11 明顯變稀，每日中位 16 到 30 分，p90 70 到 162 分。2025-05-11 中位 87 分。原因未找到。
  - 2025-05-12 以後回到中位約 10 到 11 分。逐日結果在 `B_scripts/gaps_by_day.csv`。
- 結論：名目上每 10 分鐘一筆。實際上每站約每 10 到 11 分鐘有一筆新回報，但有大段空窗與一段稀疏期（已查證，自測）。

**2024 到 2025 的 infoTime 不是每分鐘都更新**
- 2025-03-12 這天全天爬蟲正常。凌晨 03 點只有 496 個站（全市約 1,519 站）出現新的 `infoTime`，合計 757 列（已查證，自測）。
- 臺大新生教室南側站當天 03:01:16 之後，下一筆是 06:37:27；21:09 到 22:32 之間也沒有新回報，前後兩列的車數相同（已查證，自測）。
- 為什麼這能排除爬蟲停機：假設 `infoTime` 像 2026 一樣每分鐘刷新，那麼凡是在 03 點被抓到的站，都會顯示 03 點的時間，全市約 1,500 站都會出現。只出現三分之一，表示當時多數站一小時以上沒有新回報。上游在 2025 年是有事才回報，加上不規則的心跳，到 2026 年才改成每分鐘刷新（推論）。
- 後果：拿 2024 到 2025 的 archive 時，「這段時間沒有列」可能代表站上沒事，也可能代表爬蟲沒跑。用全市同時段的列數才能區分（推論）。

**欄位怪癖**
- README 自己註明 `total` 不一定等於可借加可還（已查證，[README](https://github.com/tses89214/youbike-historical-data)）。
- README 也寫有些站最後一次更新在好幾個月前（已查證，同上）。這種站因為 `DATE(infoTime)` 切日，不會出現在日檔裡（推論）。

### 2.4 其他快照來源

- **xinnians/youbike-flow 的 `data` 分支**：<https://github.com/xinnians/youbike-flow/tree/data>
  - 欄位：`fetched_at, feed_update_time, sno, rent_bikes, return_slots, quantity, act, info_time`（已查證，讀 [snapshot.py](https://github.com/xinnians/youbike-flow/blob/main/collector/snapshot.py)）。
  - README 寫每 5 分鐘抓一次。我下載全部 Parquet 量到：2026-09-29 14:52 到 2026-12-01 19:04 只有 287 次抓取，每天中位 4 次，間隔中位 5.0 小時，最長 13.3 小時（已查證，自測）。
  - 它的價值在於同時存了抓取時間和每站 `info_time`，可以量新鮮度。不能拿來當高頻存量序列。
  - 仍在更新，最新 commit 是 2026-12-02（已查證）。
- **LittleFish-Coder/youbike-info-collector**：<https://github.com/LittleFish-Coder/youbike-info-collector>
  - README 寫每 30 秒抓一次，輸出每站每分鐘可借車數。
  - 日檔從 2024-05-16 到 2024-06-01（已查證，讀 README 與檔案列表）。我沒有量它的實際間隔。
- **報導者的每分鐘紀錄**：2024-02-19 到 2024-03-22 每分鐘記錄開放資料，只保留有變動的列（已查證，[報導者](https://www.twreporter.org/a/data-reporter-taipei-youbike-free-ride-for-the-first-30-minutes)）。原始檔沒有公開（未找到）。

### 2.5 TDX 運輸資料流通服務平臺

- **即時 API**：`/v2/Bike/Availability/City/{City}`（已查證，讀 [Swagger](https://tdx.transportdata.tw/api-service/swagger/basic/2cc9b888-a592-496f-99de-9ab35b7fb70d#/Bike/BikeApi_Availability_2181) 的 JSON 定義）。欄位：
  - `ServiceStatus`：0 停止營運、1 正常營運、2 暫停營運
  - `ServiceType`：1 YouBike1.0、2 YouBike2.0、3 Moovo
  - `AvailableRentBikes`
  - `AvailableRentBikesDetail.GeneralBikes`、`AvailableRentBikesDetail.ElectricBikes`
  - `AvailableReturnBikes`
  - `SrcUpdateTime`、`UpdateTime`
  - Swagger 沒寫更新頻率。
- **使用條件**：要註冊會員並申請金鑰（已查證，[data.gov.tw 177480](https://data.gov.tw/en/datasets/177480)）。
- **歷史 API**：`https://tdx.transportdata.tw/api/historical/v2/Historical/Bike/Availability/{City}?Dates=...`。一次最多 7 天（已查證，讀 [NYCU_TDX 原始碼](https://github.com/ChiaJung-Yeh/NYCU_TDX/blob/main/R/TDX.R) 與 [TDX 指南](https://bookdown.org/chiajungyeh/TDX_Guide/bike-data.html)）。
  - 套件對錯誤訊息的處理寫著只能取 2021-06-01 以後（已查證，同上）。實際最早日期我沒有驗證（推論）。
- **歷史資料的實際間隔**：youbike-flow 在 2026-09-29 查 2026-09-28，每站一天約 477 筆，中位間隔 2 分鐘，中間有空檔（已查證，第三方實測，[README](https://github.com/xinnians/youbike-flow)）。我沒有帳號，沒有自己量。
- **費用**：該 README 估計，全臺北一天約 86 萬筆。免費會員每月 3 點，可能連一天都查不完（第三方估計，推論）。

### 2.6 衍生統計資料集（data.gov.tw）

| 資料集 | 內容 | 標籤 |
|---|---|---|
| [135775](https://data.gov.tw/en/datasets/135775) 臺北市 YouBike 站點每月使用量 | CSV，每 1 月更新，頁面沒有欄位說明與下載連結 | 已查證 |
| [166492](https://data.gov.tw/en/datasets/166492) YouBike 起訖站統計 | 依交易資料計算各起訖站總交易數，平日與假日分開。欄位 `on_stop_id, off_stop_id, on_stop, off_stop, sum_of_txn_times, district_origin, district_destination` 有站號；不定期更新 | 已查證 |
| [174977](https://data.gov.tw/en/datasets/174977) 臺北市 YouBike 電輔車起訖站統計 | 依 2.0E 交易資料，只含 2025 年 7 月（民國 114 年 7 月） | 已查證 |
| [174976](https://data.gov.tw/en/datasets/174976) 臺北市 YouBike 使用率統計 | 定義為 06:00 到 23:59 間站點至少有 1 個空位的時間比例，只含 2025 年 7 月 | 已查證 |
| [169174](https://data.gov.tw/en/datasets/169174) 2023 年每月 YouBike 租借資料 | 英文頁欄名為 Rental time、Borrowing station、Return time、Car return station、Rental hours、Rental date，沒有下載連結 | 已查證 |
| 166491、166494、145725（搜尋結果標題與見車率、區域互補站點相關） | WebFetch 連續回報 robots.txt 無法讀取，未讀到內容 | 未找到 |
| [scidm 臺北市自行車租借紀錄](https://scidm.nchc.org.tw/en/dataset/best_wish139301) | 頁面寫這個資料集沒有資料 | 已查證 |

起訖站統計有站號，可以用來對照租借紀錄裡的站名（推論）。

---

## 3. 問題 B1 到 B5

### B1. 租借紀錄

- **欄位、粒度、月份、旅次定義**：見 2.1。
  - 時間只到小時，時長到秒（已查證，第三方實測）。
  - 月份為 2020-04 到 2026-09（已查證）。
  - 一列一筆租借，沒有 ID（已查證，第三方實測）。官方沒有給旅次定義（未找到）。
- **是否含調度、維修移車**：
  - data.taipei 資料集頁沒有提到調度（已查證）。我也沒找到任何官方說明（未找到）。
  - 資料名稱是「票證刷卡資料」，每列都有借車站和借用時長。工作人員以貨車搬車不需要用票證租借，大概不會產生這種列（推論）。
  - 但是工作人員是否用員工卡把車騎到鄰站，這種移車會不會變成一列，未找到。這要問人（見第 4 節）。
- **有記錄的排除條件**：官方沒有寫排除短旅次、同站借還或錯誤交易（未找到）。實際資料看起來沒有這類過濾（推論）：
  - 同站借還約 6.6%（kuku0508，2023-11：194,930 / 2,941,065）與 6.5%（youbike-flow，2026-05 到 07）。
  - 時長為 0 的有 362 列，超過 7 天的有 602 列（kuku0508）。
  - 這些都留在檔案裡。
- **還車時間是什麼時間**：
  - 臺大論文寫，內部票證資料的還車可以當下刷卡，也可以不刷。不刷的話，還車資訊會在下次借車靠卡時才出現，時間是靠卡當下，而且沒有站點（已查證，[常華珍 2025，p.14](https://tdr.lib.ntu.edu.tw/retrieve/a24fb379-557e-41a8-a7b0-4b340ac3ee12/ntu-113-2.pdf)）。
  - 交通局也說明有補扣款機制（已查證，[中時 2026-02-08](https://wantrich.chinatimes.com/news/20260208900086-420501)）。
  - 開放檔裡缺還車站的只有幾百列，所以開放版應該不是直接用靠卡紀錄，而是另外處理過（推論）。開放檔的還車時間是車入柱的時間還是靠卡的時間，未找到。

### B2. 即時 API

- **欄位**：見 2.2 的 18 個鍵與 data.taipei 說明（已查證）。
- **更新頻率**：文件寫每 1 分。實測整份資料約每分鐘刷新（p99 1.45 分）。2026 年各站 `infoTime` 落後抓取時間中位 1.7 分、p90 約 2 分（已查證，自測）。2024 到 2025 年各站不是每分鐘刷新（已查證，自測，見 2.3）。
- **可借車數含什麼**：
  - 含不含 2.0E：沒有官方說明（未找到）。很可能含（推論，車柱共用，且 TDX 把兩者合計再細分）。
  - 含不含故障車：沒有官方說明（未找到）。北市見車率把故障車算有車（已查證，報導者引交通局）。
  - 含不含柱外的車：不含。可借加可還從未超過總格數（已查證，自測），所以柱外的車進不來（推論）。
- **總格數**：
  - 改名為 `Quantity`（已查證）。
  - 會隨站體擴充而變，臺大有 15 / 59 站變過（已查證，自測）。
  - 23% 到 45% 的快照中，可借加可還小於總格數，從不大於（已查證，自測）。
  - 差額代表什麼，未找到。

### B3. 快照存檔

- **tses89214**：每 10 分鐘抓一次、去重、只存 `infoTime`。2024-05-03 18:50 到 2025-06-22，日檔完整，但 43 天有 1 小時以上空窗，2025-04-09 到 05-11 變稀。repo 2025-06-23 後停更（已查證，自測，見 2.3）。
- **youbike-flow**：名目每 5 分，實際每天約 4 次，從 2026-09-29 起（已查證，自測）。
- **LittleFish-Coder**：名目每 30 秒，2024-05-16 到 06-01（已查證，讀 README；間隔沒有量）。
- **TDX 歷史**：第三方實測中位 2 分鐘，自 2021-06 起，要付點數（已查證，第三方實測與原始碼；我沒有量）。

我的量測方式：
- tses89214：下載 416 個日檔全部，計算每站相鄰兩列的 `infoTime` 差，以及每個 10 分鐘區間的全市列數。
- youbike-flow：下載全部 Parquet，計算 `fetched_at − info_time`。

### B4. 會改變資料樣貌的規則

- **還到滿站**：
  - 臺北 2.0 的「滿站增時」2022-12-05 上線（已查證，[中央社 2022-11-29](https://www.cna.com.tw/news/aloc/202211290321.aspx)）。
  - 會員條款 v20251127 第 5 條寫，無法還車時可用 App 的滿站增時功能，取得免費時間去鄰站還車或在原站等待（已查證，[條款](https://en.youbike.com.tw/region/main/terms)）。條款沒寫幾分鐘。
  - 風傳媒 2024 年報導，App「無位可還」提供 15 分鐘免費緩衝（已查證，[風傳媒 2024-08-13](https://www.storm.mg/lifestyle/5221546)，新聞層級）。
  - 對資料的影響：滿站時想還車的人會被推到鄰站，或延後還車。還車紀錄記到的是實際入柱的站與時間，不是原本想還的地方（推論）。這種被截斷的還車需求，在租借紀錄裡看不見（推論）。
- **溢位停車、虛擬車柱**：條款把「還車」定義為把車停入公司支援的車柱並完成扣款（已查證，條款第 1 條）。我沒找到任何溢位停車或虛擬車柱的規定（未找到）。
- **臨時停車**：2.0 車上有鎖，可以臨時上鎖，解鎖方式與租車相同（已查證，[數位時代 2020](https://www.bnext.com.tw/article/56270/youbike2.0)；FAQ 有臨時停車解鎖的題目）。臨停時租借持續，車不在站上，臨停時間算進借用時長（推論）。
- **工作人員把車綁在或停在站旁**：
  - 臺北沒有公開的作業說明（未找到）。
  - 市府 2022 年表示，1.0 撤站空出的空間會優先設 2.0 調度區與滿站預警（已查證，[中央社 2022-11-29](https://www.cna.com.tw/news/aloc/202211290321.aspx)）。
  - 這些車在快照中看不見，因為可借數從不超過柱數（推論，依 2.2 的自測）。
- **調度時段與臺大調度模式**：
  - 臺大論文把 0 到 6 點當作車輛重新調度時間，從營運時間中排除。論文也寫臺大校內的調度模式是把車運到校外捷運站（已查證，[常華珍 2025，p.13、p.30](https://tdr.lib.ntu.edu.tw/retrieve/a24fb379-557e-41a8-a7b0-4b340ac3ee12/ntu-113-2.pdf)）。
  - 我量了臺大公館校區站在 15 分鐘內可借數變動 8 輛以上的次數，每千個區間計（已查證，自測，348 天，總格數不變的區間）：

    | 時段 | 增加 8 輛以上 | 減少 8 輛以上 |
    |---|---|---|
    | 00–05 | 6.5 | 2.7 |
    | 06–08 | 30.4 | 34.4 |
    | 15–17 | 31.8 | 36.6 |

    大跳動集中在白天，和下課尖峰重疊。快照本身分不出這是貨車還是學生（推論）。
- **其他政策時間線**：

  | 日期 | 事件 | 對資料的影響（推論） | 來源 |
  |---|---|---|---|
  | 2020-01-15 | 2.0 在公館、臺大試辦 | 開放租借紀錄 2020-04 才開始 | 已查證，[數位時代](https://www.bnext.com.tw/article/56270/youbike2.0) |
  | 2022-12 | 臺北 1.0 退場 | 之後全是 2.0 | 已查證，[北市統計年報表 168](https://www-ws.gov.taipei/001/Upload/367/relfile/48245/8011544/849b3eda-de5e-4943-bb5d-97a5529efc39.pdf) |
  | 2024-02-28 | 臺北恢復前 30 分鐘免費 | 需求水準跳升 | 已查證，[報導者](https://www.twreporter.org/a/data-reporter-taipei-youbike-free-ride-for-the-first-30-minutes) |
  | 2024-08-30 | 雙北啟用 2.0E | 2.0E 不適用前 30 分鐘免費（[主計處週報 1359](https://www-ws.gov.taipei/001/Upload/367/relfile/46908/9502476/f900974c-f968-4d49-8bf6-65d57372756c.pdf)） | 已查證，[新頭殼](https://newtalk.tw/news/view/2024-08-30/934455) |
  | 2024-11 | 月檔新增車種欄 | 可分車種 | 已查證，第三方實測 |
  | 2026-01-01 | 北北桃須投保才能租；友愛接力試辦，每次獎勵 5 元，10 分鐘內最多 2 次，還車獎勵只限一般車 | 有人刻意到滿站借、空站還 | 已查證，[中央社 2025-12-11](https://www.cna.com.tw/news/ahel/202512110100.aspx) |
  | 2026-07-01 | 友愛接力推到全台，06:00 到 24:00 適用 | 同上 | 已查證，[聯合報 2026-06-24](https://udn.com/news/story/7266/9585050)、[數位時代 2026-08-19](https://www.bnext.com.tw/article/91914/youbike-friendship-relay-voucher) |

### B5. 兩個來源能否對帳

- **研究**：我沒找到任何研究或官方說明，把臺北 2.0 快照的存量變化和每小時借還筆數對帳（未找到）。
  - 臺大論文只用借車端票證（已查證）。
  - 報導者只用快照算見車率（已查證）。
  - 報導者轉述，市府資料中心曾用起訖資料估計需求，在 11 站做調度試點（已查證，[報導者](https://www.twreporter.org/a/data-reporter-taipei-youbike-free-ride-for-the-first-30-minutes)）。方法沒有公開（未找到）。
- **可以做的對帳式**（推論）：

  站 s 在整點 h 到 h+1 之間：
  `可借(h+1) − 可借(h) = 還車數(s,h) − 借車數(s,h) + 調度淨放入 + 修好的車 − 變故障的車 + 誤差`

  借車數用借車時間歸小時，還車數用還車時間歸小時。整點的存量取整點前最後一筆快照。
- **重疊期間**：
  - tses89214 快照（2024-05-03 到 2025-06-22）和租借月檔重疊 2024-05 到 2025-06，共 14 個月（已查證，兩者的涵蓋期間）。
  - 扣掉空窗日，約有 348 個完整日可用（已查證，自測）。
- **障礙**（都是推論，各自依據前面的已查證事實）：
  1. 租借紀錄沒有從新北借來還到臺北的旅次，所以還車數偏低，對帳殘差會被誤認成調度放車。
  2. 租借紀錄的站名要對到快照的 `sno`。臺大站名的亂碼狀況需要另外檢查。
  3. 整點是捨去還是四捨五入不知道，對帳可能錯開一小時。
  4. 快照只看得到淨變化。一小時內借 5 還 5，存量不變。
  5. 殘差混合了調度、故障車狀態變化、資料錯誤與 2024-09 到 10 的車種混入問題，無法拆開。
  6. 2024 到 2025 的 `infoTime` 不是每分鐘刷新，加上爬蟲空窗，所以整點存量可能是十幾分鐘前的值。
- **結論**：可以算出每站每小時的殘差，當作「調度加其他」的上界估計。但沒有官方調度紀錄，就無法驗證殘差裡哪部分是調度（推論）。

---

## 4. 只有人能回答的問題

建議問微笑單車（YouBike 客服或營運）、臺北市交通局運輸管理科（開放資料承辦，聯絡資訊在 data.taipei 頁上），以及臺大總務處。

1. **租借紀錄是否含工作人員移車、維修試騎、客服補單？** 問微笑單車或交通局。
   - 為什麼重要：若含，需求會被高估。若不含，快照殘差就幾乎等於調度量，可以拿來校正模擬器的調度項。
2. **開放檔的還車時間，是車入柱的時間還是靠卡扣款的時間？沒刷卡的還車怎麼處理？** 問交通局。
   - 為什麼重要：論文說內部紀錄的未刷卡還車會延到下次借車才出現，而且沒有站點。如果開放檔用靠卡時間，還車的小時歸屬就會錯。
3. **整點時間是捨去還是四捨五入？跨月旅次歸哪個月，會不會被丟掉？** 問交通局。
   - 為什麼重要：決定和快照對齊時要不要位移一小時，也決定月界的需求會不會短少。
4. **2024-09、2024-10 的月檔有沒有 2.0E 旅次？桃園、新北的車騎到臺北還，算不算？** 問交通局。
   - 為什麼重要：車種欄 2024-11 才出現，這兩個月可能混入或漏掉電輔車。
5. **新北借出、還到臺大的旅次，有沒有公開來源？** 問新北市交通局。
   - 為什麼重要：臺大公館一帶隔新店溪與永和相鄰，這部分還車在臺北檔中完全缺席，會讓校內站的淨流入被低估。
6. **`available_rent_bikes` 是否含 2.0E？是否扣掉故障車、被鎖車？`Quantity − 可借 − 可還` 的差額是什麼（故障車、停用柱、紅色擋片封柱、保留柱）？** 問微笑單車。
   - 為什麼重要：這決定「站上沒車可借」的觀測定義。若故障車算在可借裡，空站會被誤判成有車，截斷需求的估計就會偏低。
7. **滿站增時或「無位可還」的申請紀錄，以及「借不到、還不了」的客訴或 App 紀錄，能否提供臺大各站逐小時統計？** 問微笑單車。
   - 為什麼重要：這是被截斷需求最直接的觀測。桃園已公開每月借不到、還不了的件數（[聯合報 2026-06-24](https://udn.com/news/story/7266/9585050)），所以系統內有這類計數。
8. **臺大校區的調度作業是什麼：時段、車次、每日搬運量、主要起訖？是否如論文所說把車運到校外捷運站？尖峰時會不會把車停在站旁或調度區，而不入柱？** 問微笑單車或臺大總務處。
   - 為什麼重要：調度是快照殘差的主要成分。柱外的車不會出現在快照中，模擬器需要另外建這部分供給。
9. **臺大各站的擴站、縮站、停用日期與原因（實測 59 站中有 15 站總格數變過）；考試週、寒暑假、校慶、施工時的站點或校門管制。** 問臺大總務處。
   - 為什麼重要：模擬器的容量與營運日曆要依日期設定，否則會把容量變化誤讀成需求變化。
10. **即時 API 的 `infoTime` 何時開始每分鐘刷新？站點在什麼條件下上傳？`total` 何時改名 `Quantity`？** 問交通局或微笑單車。
    - 為什麼重要：判讀 2024 到 2025 archive 的空白時，要分清楚是站上沒事還是資料沒到。也要知道哪個時間點起，可以把 `infoTime` 當作心跳。
11. **2026-07-10 到 07-12 等缺資料的日子，是停止營運還是資料遺失？有沒有官方的停止營運日清單？** 問交通局。
    - 為什麼重要：缺資料的日子要從分母剔除，否則平均需求會被拉低。
12. **友愛接力的紅站、橘站門檻怎麼定義（0 車、0 柱，還是剩幾輛）？能否提供臺大各站的獎勵交易數？** 問微笑單車。
    - 為什麼重要：2026 起部分借還是被獎勵誘發的，屬於使用者自發的再平衡。RL 環境若要模擬 2026 的行為，需要知道這個機制。

---

## 附錄：量測方法與重跑

程式與逐日結果在 `/mnt/user-data/outputs/survey/B_scripts/`。下載的資料沒有放進輸出。

| 程式 | 用途 | 輸入 |
|---|---|---|
| `coverage.py` | 每日列數、站數、全市 10 分鐘空窗，產生 `coverage_by_day.csv` | tses89214 repo |
| `gaps_by_day.py` | 無空窗日的每站間隔分布，產生 `gaps_by_day.csv` | tses89214 repo |
| `interval.py`、`hourly.py` | 單日間隔、每小時列數 | 指定日檔 |
| `total_check.py` | 可借加可還與總格數的關係，臺大站容量變化 | tses89214 repo |
| `jumps.py` | 臺大站 15 分鐘內大跳動依時段統計 | tses89214 repo |
| `yf_lag.py` | 抓取時間與 `info_time`、`updateTime` 的落差，總格數差額 | youbike-flow `data` 分支 |

取得資料（GitHub 公開 repo，blobless clone 後只 checkout 需要的檔）：

```bash
git clone --filter=blob:none --no-checkout https://github.com/tses89214/youbike-historical-data yb-hist
git -C yb-hist checkout HEAD -- data/slots data/sites          # 約 1.5 GB
git clone --filter=blob:none --no-checkout --single-branch --branch data https://github.com/xinnians/youbike-flow yf-data
git -C yf-data checkout HEAD -- snapshots stations
python3 B_scripts/coverage.py yb-hist && python3 B_scripts/gaps_by_day.py yb-hist
python3 B_scripts/total_check.py yb-hist && python3 B_scripts/jumps.py yb-hist
python3 B_scripts/yf_lag.py yf-data     # 需要 pyarrow
```

臺大站的定義：tses89214 任一份 `sites` 檔中 `sarea == 臺大公館校區` 的站號，共 59 個。youbike-flow 站點檔中是 65 個（2026）。

未完成的查證：
- 租借紀錄 zip 我無法下載，2.1 的欄位細節全部依賴第三方實測。
- data.gov.tw 的 150635、166491、166494、145725 頁面讀不到。
- TDX 歷史資料沒有帳號，沒有自己量。
