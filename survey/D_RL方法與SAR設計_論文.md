# D. 自行車共享再平衡的 RL 方法與 SAR 設計：論文調查

調查日期：2026-12-03。只用公開來源。

**讀法。** 每篇論文都用 WebFetch 讀全文的方法與實驗章節，不只讀摘要。例外列在第 10 節。

**標籤。** 已查證：在來源全文中讀到。推論：由來源內容推得，或由表中數字自行計算。未找到：在本次讀過的來源中沒有找到。

**引用代號。** P1 至 P19 是自行車或微型運具論文。A1 至 A5 是叫車或 AMoD 的相鄰論文，只用來補 SMDP 與多車協調的寫法。連結定義在文末。

## 1. 十行摘要

1. 共讀 19 篇自行車或微型運具再平衡的 RL 論文，另讀 5 篇叫車或 AMoD 的相鄰論文（P1 至 P19、A1 至 A5，第 9 節）。
2. DQN 家族最多（7 篇），PPO 及其變體 4 篇，另有 REINFORCE、DDPG 類、QMIX 類與表格 Q-learning（第 2 節，已查證；篇數是推論）。
3. 調度車在空閒或抵達時才決策的有 Li 2018、Liang 2025、Bogyrbayeva 2022、CABRA 2025、AVD 2026（[P1] [P11] [P7] [P12] [P16] 已查證）。
4. 有寫出折扣形式的自行車論文都按決策步數或固定時格折扣，依經過時間 τ 折扣的自行車論文未找到（[P11] 已查證）。
5. 依時間折扣 γ^Δt 的 SMDP 寫法只在叫車論文找到（[A3] [A2] 已查證）。
6. 動作多為（站點, 數量）組合，數量用固定級距、容量比例或 [−κ, κ] 整數（[P1] [P11] [P12] [P10] 已查證）。
7. 站多時都靠遮罩或剪枝；不剪枝時 CABRA 四城有三城不如隨機，Li 2018 在 45 個 epoch 內幾乎沒有改善（[P12] [P1] 已查證）。
8. Reward 多為負的流失需求，部分再扣車程或距離成本；把使用者步行距離寫進 reward 的論文未找到（第 5 節）。
9. 多車常用單一共享策略加已指派站點遮罩，AVD 用 QMIX 類價值分解處理非同步與車數變動（[P10] [P7] [P16] 已查證；「常用」是推論）。
10. 只有 CABRA、Scarpel 2026、SmartFlow 附公開程式碼連結，多數論文沒報 seed 數（[P12] [P17] [P19] 已查證）。

## 2. D1 演算法與選用理由

### 2.1 Value-based（DQN 家族）

- Li 2018 用深度網路估計 Q*(S, A, θ)，搭配 sample pool、另一組目標參數 θ⁻ 與 ε-greedy。論文沒有說它是 DQN，只說狀態與動作空間太大，需要函數近似。（[P1] 已查證；歸為 DQN 類是推論）
- Liang 2025 用 DQN。SPRL 是單一 DQN 同時決定數量與下一站。DPRL 拆成兩個 DQN，一個管站內存量，一個管路線。拆開的理由是車在站內裝卸時，其他站的存量仍在變，抵達時決定的路線可能已過時。（[P11] 已查證）
- DeepBike 用 Double DQN，理由是 "to avoid the overestimation of Q-values"。（[P10] 已查證）
- Scarpel 2026 用 n-step Double DQN 加上 GAT 圖編碼。論文沒有比較為何不用 PPO。（[P17] 已查證）
- SmartFlow 用 DQN，理由只說表格法無法表示大狀態空間。（[P19] 已查證）
- Losapio 2021 用 Rainbow 的部分元件：double Q、distributional Q、prioritized replay。（[P6] 已查證）
- AVD 2026 是 QMIX 類價值分解。理由是避免聯合動作空間隨車數指數成長。（[P16] 已查證）
- 相鄰領域：Lin 2018 的 cDQN 讓所有前往同一格的動作共用同一個價值。理由是獨立 DQN "repositions too many vehicles"。（[A1] 已查證）

### 2.2 Policy gradient 與 actor-critic

- CABRA 用 PPO，共用主幹再接 policy head 與 value head。理由是 PPO 在穩定更新與效能提升之間取得平衡。論文也說這個做法不需要準確的需求預測。（[P12] 已查證）
- HAG-PS 用 PPO 加 GAE，並在群組間共用參數。論文沒有給選 PPO 的理由。（[P13] 已查證）
- SMART（BuildSys 2025）上下兩層都用 PPO，理由是交替更新較穩定。（[P14] 已查證）
- Li 2025（IJCAI，電池調度）用 Wasserstein 懲罰版 PPO，並以 SAC 為對照。（[P15] 已查證）
- Bogyrbayeva 2022 用 REINFORCE 加 baseline（critic 估初始狀態價值），actor 是 LSTM 解碼器加注意力。理由是直接學路線、處理延遲 reward、推論快。（[P7] 已查證）
- Betkier 2026 用 REINFORCE 加 baseline 的 actor-critic，先以行為複製（BC）從啟發式老師暖啟動。理由是稀疏 reward 下從零學不穩定。（[P18] 已查證）
- Pan 2019 的 HRP 建在 DDPG 上，把全區 Q 值分解成各區子 Q 值。理由是原始 DDPG 在高維輸入下會發散。（[P2] 已查證）
- Duan 2019 延伸 HRP 的 actor-critic，用兩個 actor 分別輸出起點與終點誘因。（[P3] 已查證）

### 2.3 多代理、階層、表格與其他

- 多代理：AVD（QMIX 類）、HAG-PS（分組參數共享的 PPO）、RECOMMEND（每區一個代理，以 MADDPG 為對照）、MORL-BD（每台卡車一個多目標 Q 學習代理）、Xiao 2018（每站一個表格 Q-learning 代理）。（[P16] [P13] [P9] [P5] [P4] 已查證）
- 階層：Pan 2019（區域子代理）、Betkier 2026（區域間與站間兩層）、SMART（每日配置與每小時移動兩層）。CABRA 反而報告階層版的初步實驗比集中式差。（[P2] [P18] [P14] [P12] 已查證）
- 表格法：Xiao 2018 只做 3 站，每站一張 Q 表，訓練 100,000 回合。（[P4] 已查證）
- ADP：Seo 2022 用即時動態規劃與 RL，每 10 分鐘建議一次作業。只讀到摘要。（[P8] 摘要層級已查證）
- Model-based RL：在自行車再平衡論文中未找到。RECOMMEND 用預測需求建模擬器並篩動作，SMART 把預測需求放進 state，但兩者的學習本身仍是 model-free。（[P9] [P14] 已查證；歸類是推論）
- Offline RL：在自行車再平衡論文中未找到。叫車的 Jiao 2021 用歷史資料做 offline batch learning，理由是沒有可訓練的模擬器且要即時延遲。（[A2] 已查證）
- SAC、TD3 用於卡車再平衡：未找到。SAC 只在 IJCAI 2025 電池論文中當對照。（[P15] 已查證）

## 3. D2 State 設計

### 3.1 特徵

- **站點存量。** 所有論文都有。DeepBike 同時放每站車數與空樁數。Li 2018 放每區的車與樁可用量。（[P10] [P1] 已查證）
- **容量。** CABRA 用容量比例定義「危急站」，δ = 0.2。Liang 的數量動作以容量比例的填滿水位表示。Betkier 用壓力比 ρ = x/C，超過 1 的部分取對數壓縮。（[P12] [P11] [P18] 已查證）
- **預測需求。** Li 2018 放下一時段的租車與還車預測。DeepBike 放下一小時每格的淨需求預測。RECOMMEND 與 SMART 放預測需求。（[P1] [P10] [P9] [P14] 已查證）
- **不放預測需求。** CABRA 明說不需要準確預測。Liang 的狀態只有時間、存量與車輛狀態。（[P12] [P11] 已查證）
- **時間。** CABRA 用小時、星期、月份的 one-hot。HAG-PS 與 Betkier 用 sin 與 cos 編碼。Liang 直接放時間 t。（[P12] [P13] [P18] [P11] 已查證）
- **本車狀態。** Liang 放所在或出發站 b、目的站 g、載量 p、距下次決策的預估時間 m、剩餘作業 o。DPRL 再加一個旗標，標示這次是存量決策還是路線決策。（[P11] 已查證）
- **其他車。** Li 2018 放其他三輪車待執行的裝卸，但為求簡單省略它們的載量與抵達時間。CABRA 放所有卡車的載量、位置、忙碌旗標，再加一個 one-hot 標示這次替哪台車決策。AVD 放每台活躍車的站點、載量與目前動作的進度（0 到 1）。（[P1] [P12] [P16] 已查證）

### 3.2 編碼

- **向量加全連接。** CABRA、Liang、Li 2018 都是。CABRA 用 tanh 全連接，共用層 {512, 512}。Liang 用 1024 與 512 兩層。（[P12] [P11] [P1] 已查證）
- **GNN。** Scarpel 2026 用三層 GAT 加全域注意力池化，再與卡車特徵的 MLP 串接。（[P17] 已查證）
- **車輛之間的注意力。** AVD 對車輛狀態做 multi-head attention，讓網路吃任意車數。（[P16] 已查證）
- **格點 CNN。** DeepBike 用 51×51 兩通道（全域與以車為中心的局部）。Betkier 用 16×16 三通道。（[P10] [P18] 已查證）
- **CNN 的實際效益不一致。** Betkier 的消融中，CNN 混合版的服務率沒有顯著優於純向量版。叫車的 Skordilis 2021 則報告卷積層明顯勝過參數量相近的全連接層。（[P18] [A4] 已查證）
- **距離特徵有幫助。** Bogyrbayeva 2022 報告放入到各節點的距離可大幅縮短訓練時間並提高 reward。（[P7] 已查證）

### 3.3 正規化與可觀測性

- CABRA 把所有特徵縮放到 [0, 1]。Losapio 對存量與缺口做 z-normalization。Li 2018、Liang、HAG-PS 沒寫正規化。DeepBike 把正規化放在補充資料，主文沒寫。（[P12] [P6] [P1] [P11] [P13] [P10] 已查證）
- AVD 寫明採完全可觀測設定："we adopt a fully observable MARL setting in this work"。CABRA 也假設代理掌握全系統。（[P16] [P12] 已查證）
- 把問題寫成 POMDP 或用 RNN 處理部分可觀測的卡車再平衡論文：未找到。Pan 2019 用 GRU 處理過去 8 步的時間序列，但目的是時間相依，不是部分可觀測。（[P2] 已查證）

## 4. D3 Action 設計與決策時機

### 4.1 動作形式

- **只選目標站。** Bogyrbayeva 只選下一個節點，數量由規則決定。Liang 的 DPRL 把路線（選站）與存量（選水位）拆成兩個決策。（[P7] [P11] 已查證）
- **（站點, 數量）聯合。** Li 2018 選目標區與帶正負號的數量。Liang 的 SPRL 選 (l, z)。DeepBike 輸出 441×7 的聯合 Q 表。AVD 選最近 15 站之一與 −5 至 5 的數量，共 165 個動作。（[P1] [P11] [P10] [P16] 已查證）
- **分解成兩個頭。** CABRA 的輸出層有 K 個站點單元與 2κ+1 個數量單元，兩個獨立的離散分布共用一組參數。Betkier 拆成「做或不做」、來源站、目的站、數量四個頭，聯合機率是邊際機率相乘。（[P12] [P18] 已查證）
- **連續或比例。** Pan 2019 每區輸出連續價格。RECOMMEND 輸出比例，不是整數。HAG-PS 輸出往東西南北四鄰區搬運的數量。（[P2] [P9] [P13] 已查證）

### 4.2 數量離散化

- 固定級距：Li 2018 級距為 5。DeepBike 有 7 種：不動、±5、±10、全部卸下、全部裝上。Xiao 2018 有 11 種，從 −30 到 30。（[P1] [P10] [P4] 已查證）
- 容量比例：Liang 用三個填滿水位 μ1、μ2、μ3，再按車剩餘容量、載量與站存量截斷。（[P11] 已查證）
- 整數區間：CABRA 用 [−κ, κ]；AVD 用 [−5, 5]，車容量 5。（[P12] [P16] 已查證）

### 4.3 遮罩與剪枝

- CABRA 只讓「危急站」進候選。沒有危急站時強制等待。同一台車的裝與卸必須交替。（[P12] 已查證）
- DeepBike 遮掉沒有站的格、已指派給別台車的站、存量或空位不足的動作。（[P10] 已查證）
- Bogyrbayeva 依車上有無司機決定可去節點，並對其他車遮掉已指派給某車的節點。（[P7] 已查證）
- Betkier 把不合法動作的 logit 設為 −∞。（[P18] 已查證）
- Li 2018 用兩條剪枝規則：預測嚴重缺車的區一定卸車，嚴重滿樁的區一定裝車；目標只從最近的 top-k 區選。（[P1] 已查證）
- 用懲罰代替遮罩：Scarpel、Losapio、SmartFlow 都對不合法動作給負 reward，環境不阻擋。（[P17] [P6] [P19] 已查證）
- Liang 沒寫是否遮罩，不可行情況交給模擬器處理。它的短版論文寫明兩台車不能同時前往同一站。（[P11] [P11b] 已查證）
- 相鄰領域：Lin 2018 用地理遮罩去掉出界動作，再用「協作遮罩」只允許往價值不低於本格的鄰格移動，避免兩格互換車輛。（[A1] 已查證）

### 4.4 階層動作

- Betkier 上層選區域對區域的搬運與數量級距，下層在區內選站對站。上層的遮罩擋住車不夠的來源區與空位不夠的目的區。（[P18] 已查證）
- Li 2018 先把站分群，每群派幾台三輪車，群內再用 RL。這是空間分解，不是學習出來的階層策略。（[P1] 已查證；歸類是推論）
- CABRA 報告：區域分拆的階層設計在初步實驗中比集中式模型差。（[P12] 已查證）

### 4.5 決策時機與變動時距

- **事件觸發。** Li 2018 在三輪車完成上一個任務時決策："Each time a trike completes its last reposition"。旅行時間 = 距離 ÷ 200 m/min + 3 分鐘裝卸 + N(0, 3) 雜訊。（[P1] 已查證）
- **事件觸發。** Liang 在車抵達站時開始新的一步。DPRL 在抵達時決定存量，離開時決定路線，讓路線決策看到最新狀態。（[P11] [P11b] 已查證）
- **事件觸發。** Bogyrbayeva 在任一車完成動作時結束一步，再依序替空閒車選動作。時鐘依旅行或等待時間前進。（[P7] 已查證）
- **固定時格加忙碌期。** CABRA 每格 10 分鐘，空閒卡車才索取計畫，忙碌時間 τ = 距離 ÷ 速度 + 數量 × 裝卸時間。論文說 "there might occur time steps in which all trucks are busy"。（[P12] 已查證）
- **固定時格加非同步。** AVD 每格 10 分鐘，車只有在前一個動作完成時才選新動作。（[P16] 已查證）
- **黏著動作。** Scarpel 用 sticky action，多步動作完成前不能再決策。（[P17] 已查證）
- **固定時格且忽略執行時間。** DeepBike 每小時一步並省略執行時間。Betkier 每 30 分鐘一步，假設搬運在同一格內完成。（[P10] [P18] 已查證）
- **折扣。** Liang 的回報式用 γ^j，j 是步數索引，不是經過時間。CABRA 的 γ = 0.9，時格是 10 分鐘。若每個時格都算一步，折扣就等於按時間計算，但論文沒寫明軌跡怎麼切。Li 2018 沒報 γ 值。（[P11] [P12] [P1] 已查證；CABRA 的時間解讀是推論）
- **依經過時間折扣的自行車論文。** 未找到。
- **相鄰領域的 SMDP 寫法。** DROP 把重新定位寫成 SMDP，用 γ^Δt 折扣，並對區間內的 reward 折扣。Jiao 2021 用 γ^k 跨 k 步，並把 reward 按持續時間縮放。（[A3] [A2] 已查證）

## 5. D4 Reward 設計

### 5.1 主要項目

- **負的流失需求。** Li 2018：每步 reward 是負的顧客流失，流失 = 借不到車 + 還不了車。（[P1] 已查證）
- **負的流失需求。** Liang：兩步之間全網流失租車與流失還車的負值，沒有成本項。（[P11] 已查證）
- **滿足的需求數。** Pan 2019 用全區該步滿足的請求數。Duan 2019 用滿足的使用者數。（[P2] [P3] 已查證）
- **分攤責任的短缺。** CABRA 的每車 reward 是 ω_shortages × 代理造成的短缺 + ω_env × 環境造成的缺口 + ω_repositioning × 正規化的作業時間。拆成兩類短缺是為了降低回饋雜訊。權重數值論文沒給。（[P12] 已查證；權重未找到）
- **對照組差值。** DeepBike 的 reward 是 α ×（本策略下目標站流失 − 不調度時的流失）− β × 里程成本，α 是一趟 3.3 美元。照式子寫，流失減少反而讓第一項變負，論文沒有處理這個符號問題。（[P10] 已查證）
- **成功與失敗計數加成本。** Betkier：r = 50 × 成功 − 50 × 失敗 −（100 × 有動作 + 5 × 搬運數 + 1.0 × 公里數 × 車數）。（[P18] 已查證）
- **比例型。** HAG-PS 用未滿足需求比例與動作 L1 範數。SMART 只在回合結束給一次「滿足需求 ÷ 總需求」。電池論文用各站 SBUR 的最小值。（[P13] [P14] [P15] 已查證）
- **營收型。** RECOMMEND：行程營收 − α × 充電次數 − β × 卡車里程。（[P9] 已查證）
- **時間型。** Bogyrbayeva：負的總經過時間，沒有服務需求項。（[P7] 已查證）

### 5.2 Shaping 與稀疏

- Scarpel 的 reward 大量 shaping：依「危急度」給分，卸到危急格 +1，卸後恢復穩定 +2，卸到過剩格 −0.5；另罰重訪、無謂的空動作、不合法動作、空車，再加全域危急度變化項與固定步懲罰。（[P17] 已查證）
- Betkier 報告：密集 shaping 會讓策略「過動」，大量來回搬運卻沒有提高服務率。（[P18] 已查證）
- Losapio 指出：不合法動作的懲罰要比合法動作的最低 reward 小一個數量級。（[P6] 已查證）
- 稀疏例子：SMART 只在回合末給 reward，論文自己承認下層代理面對稀疏 reward。（[P14] 已查證）

### 5.3 正規化

- CABRA 把作業時間正規化。HAG-PS 用比例。Lin 2018 讓每台車拿到抵達同格所有車的平均營收，而不是總營收。（[P12] [P13] [A1] 已查證）
- Lin 2018 的消融：平均 reward 的 GMV 為 115.27，用原始總 reward 只有 105.75。（[A1] 已查證）

### 5.4 使用者步行

- 把步行公尺數或等待時間寫進 reward 的論文：未找到。
- 步行出現在使用者模型中。Pan 2019 的步行成本是 α × 距離平方，只考慮相鄰區，其他區成本無限大。（[P2] 已查證）
- Duan 2019 的繞路成本是 C + η × δ²，只考慮四個相鄰區。（[P3] 已查證）
- Scarpel 2026 的模擬器允許行程在步行距離 d_walk 內改到別處。（[P17] 已查證）
- Liang 與 DeepBike 把還不了車的人導到最近有空位的站，借不到車的人直接流失。（[P11] [P10] 已查證）
- 推論：這些論文的 reward 都把「借不到車」算成一次流失，沒有區分走去鄰站後成功借到的情況。

## 6. D5 多車協調

- **集中式單一策略，逐台決策。** CABRA 由一個邏輯集中的代理替每台索取計畫的卡車決策，以 one-hot 標示本車。每台車拿自己的 reward，以利功勞分配。（[P12] 已查證）
- **集中式單一策略，非同步。** Li 2018 群內三輪車共用一個策略，各自完成任務就決策，不等其他車。論文說動作空間因此從 O((n·c)^k) 降到 O(n·c)。協調靠把其他車的狀態放進 state。（[P1] 已查證）
- **集中式單一策略，無溝通。** Liang 每台車在抵達時各自決策，沒有直接溝通。reward 是全網流失，可視為共享目標。（[P11] 已查證；共享目標的說法是推論）
- **共享網路加遮罩。** DeepBike 所有車共用一個 DQN，同一時格內不准兩台車去同一站。論文承認單一共享策略讓所有車行為相同。（[P10] 已查證）
- **集中控制、共同 reward。** Bogyrbayeva 用單一中央控制器與共同 reward，理由是避免多代理的非平穩性與溝通成本。（[P7] 已查證）
- **價值分解。** AVD 用 QMIX 類混合網路，以 |w| 保持單調性；用注意力處理變動車數。它測過尖峰 4 台、離峰 2 台的排程，也測過用 4 台訓練、3 台測試的零樣本轉移。（[P16] 已查證）
- **防止策略同質化。** AVD 讓各車從空間分散的站群出發，並在車輛嵌入加高斯雜訊。（[P16] 已查證）
- **分組參數共享。** HAG-PS 的結果：完全獨立的 PPO 服務率 51.18%，完全共享只有 43.84%，分組共享 77.21%。（[P13] 已查證）
- **CTDE。** SMART 的所有自駕車共用一個策略，集中訓練、分散執行。（[P14] 已查證）
- **獨立代理。** MORL-BD 每台卡車一個代理，要求路線不重疊。Xiao 2018 每站一個代理。（[P5] [P4] 已查證）
- **獨立學習的退化。** AVD 報告 IDQN 比貪婪法差，車越多越差。（[P16] 已查證）
- **衝突處理。** 已指派站點遮罩：DeepBike、Bogyrbayeva、Liang 短版。事件依先到先服務排序：Liang。協作遮罩：Lin 2018。（[P10] [P7] [P11b] [P11] [A1] 已查證）
- **不學協調。** Betkier 的輸出是區域間搬運量，留給下游 VRP 排車："naturally interpretable as input to a downstream vehicle routing problem (VRP)"。（[P18] 已查證）
- **不同車種（卡車加三輪車）混編。** 未找到。

## 7. D6 訓練細節

### 7.1 模擬器與需求

- 幾乎所有論文都自建模擬器。CABRA 直接在紀錄資料上套用代理的動作。AVD 重播租借紀錄，沒車時丟棄請求，車速以歐氏距離 12 km/h 計。（[P12] [P16] 已查證）
- Li 2018 用兩個預測器生成需求：O-Model 用 KNN 找相似歷史時段預測租車，租車以 Poisson 過程生成；I-Model 預測目的地與抵達時間。（[P1] 已查證）
- Liang 用依天氣與時段生成的合成行程，共 150 天，前 100 天訓練、後 50 天測試。（[P11] 已查證）
- Scarpel 用 Markov 調變的 Poisson 過程，從 BlueBikes 資料估速率，再以反距離加權內插到無樁節點。（[P17] 已查證）
- Liang 的模擬器是連續時間事件驅動，先到先服務，事件佇列包含租車、還車、再平衡。（[P11] 已查證）

### 7.2 回合長度、訓練量、超參數、seed

| 論文 | 回合 | 訓練量 | 主要超參數 | seed 或重複次數 |
| --- | --- | --- | --- | --- |
| Li 2018 [P1] | 早上尖峰 7 至 11 時 | 每 epoch 500 回合，約 30 epoch 後勝過最佳基線 | γ 值未報 | 未報 |
| Liang 2025 [P11] | 7 至 11 時，4 小時 | 3,000,000 步，單張 V100 約 18 小時 | lr 2.5e-4、buffer 10,000、γ 0.99、batch 256、ε 由 1 降到 0.05 | 未報 |
| CABRA [P12] | 未明定，依序走過訓練資料 | 800 至 2,000 次迭代，每次 rollout 2,048 | γ 0.9、clip 0.2、entropy 0.05、10 epochs、lr 3e-4 或 3e-3 | 10 次不同初始狀態 |
| DeepBike [P10] | 24 小時 | 6,500 回合、156,000 步，兩張 P100 共 168 小時 | buffer 40,000、batch 128、γ 0.9 | 10 次 |
| Scarpel [P17] | 一週，56 個 3 小時時段 | 200 回合 | lr 1e-4、batch 64、buffer 1e5、γ 0.95 | 訓練 seed 未報；評估 10 個一週回合 |
| AVD [P16] | 早上 7 至 13 時，或下午 13 至 20 時 | 未報 | γ 0.99、lr 5e-4、注意力維度 32 | 未報 |
| Betkier [P18] | 訓練用短 rollout；評估連續六個月 | 上層 100 老師回合、20 BC epoch、300 RL 回合 | lr 1e-3、γ 0.99 | 上層 5、下層 3 |
| HAG-PS [P13] | 31 天，每天一步 | 每 epoch 64 回合，總量未報 | γ 0.995、GAE 0.95、lr 3e-4 與 1e-3 | 未報，看似單次 |
| Pan 2019 [P2] | 24N 步（N 天） | 100 回合，不到 6 分鐘 | 沿用 DDPG 預設，γ 0.99 | 未報 |
| Xiao 2018 [P4] | 24 小時 | 100,000 回合 | 未報 | 未報 |
| SmartFlow [P19] | 未明定 | 1,000,000 步 | lr 1e-4、buffer 50,000 | 3 |

（表內數字皆為 已查證；「看似單次」是推論。）

### 7.3 基線與結果量級

- Li 2018 在 C1 群的流失：不調度 267、預測貪婪 157、最佳化模型 190、STRL 113。合計：不調度 553、預測貪婪 395、STRL 291。（[P1] 已查證）由此算出比不調度少約 47%，比最佳基線少約 26%。（推論）
- Liang 2025 在 GT1 的流失：靜態 MIP 112.8、每 30 分鐘 MIP 44.8、SPRL 35.1、DPRL 23.1。論文報告 DPRL 比 DR30 少 48.4%（GT1）與 72.8%（GT2）。（[P11] 已查證）
- CABRA 報告比第二名多出至少 27%（Dublin）、24%（London）、42%（New York）。Paris 輸給 Constrained Greedy。（[P12] 已查證）
- DeepBike 每週流失減少量：DeepBike 1,942、GOAH 1,232、LDD-MIP 920、Greedy 707。但車行距離比 LDD-MIP 多 137.57%。（[P10] 已查證）
- AVD 在 London 4 台車、初始存量 30% 的租借數：AVD 8,445、VDN+ 8,277、OPT 8,266、不動作 7,858。（[P16] 已查證）
- Scarpel 在 500 台車時每日失敗數：靜態基線 51、DRL 12。（[P17] 數字已查證；哪個數字對應哪個方法是依上下文判讀，推論）
- Betkier 的服務率：不動作 89.21%、BC 加 RL 89.36%、RL 從零 85.61% ± 8.58%。差距很小，論文自稱成對檢定只是支持性證據，不是決定性證據。（[P18] 已查證）
- Pan 2019 報告未服務率在不同預算下降低 43% 至 63%。（[P2] 已查證）
- Bogyrbayeva 在 100 節點、1 台車的簡單實例：啟發式 34.20、RL 22.18，計算時間 152.15 秒對 0.16 秒。（[P7] 已查證）

### 7.4 評估指標

- 流失需求或顧客流失：Li 2018、Liang、DeepBike、Seo。（[P1] [P11] [P10] [P8] 已查證）
- 累積 reward 與子指標（短缺、缺口、成本）：CABRA。（[P12] 已查證）
- 服務率或滿足率：Betkier、HAG-PS、RECOMMEND、SMART。（[P18] [P13] [P9] [P14] 已查證）
- 作業量（搬運車數、距離、介入次數）：Betkier、DeepBike、HAG-PS。（[P18] [P10] [P13] 已查證）

### 7.5 程式碼

- 有公開連結：CABRA（github.com/AlessandroStaffolani/cabra-paper，MIT）、Scarpel（github.com/edos08/BSS-DynamicRebalancing-RL）、SmartFlow（github.com/AdityaSreevatsaK/SmartFlow）。（[P12] [P17] [P19] 已查證）
- Xiao 2018 說程式碼在 GitHub，但內文沒有網址。Losapio 說可來信索取。（[P4] [P6] 已查證）
- Bogyrbayeva：論文沒提。搜尋結果出現 github.com/aigerimb/FFEVSS，本次沒有開啟確認。（推論）
- 其他論文：未找到。

## 8. D7 論文報告的教訓與失敗模式

- **動作空間太大。** CABRA 不剪枝的 PPO-FS 除 Dublin 外都不如隨機策略。Li 2018 不剪枝時 45 個 epoch 內幾乎沒有改善。（[P12] [P1] 已查證）
- **剪枝的代價。** CABRA 的強制動作規則讓代理不能選擇等待，提高作業成本。（[P12] 已查證）
- **高維輸入發散。** Pan 2019 說 DDPG "diverges due to high-dimensional input spaces"；把子 MDP 當獨立的 HRA 發散得更嚴重。（[P2] 已查證）
- **懶惰與過動。** Betkier：作業成本權重太高，策略收斂到不動作；shaping 太密，策略大量來回搬運。從零訓練的 RL 在不同 seed 間有時崩成不動作，有時過動。下層策略在確定性評估下六個月零介入。（[P18] 已查證）
- **初始化與網路深度。** Liang：路線 DQN 用隨機初始化時，對探索雜訊很脆弱，所以改用距離與失衡混合的啟發式分布初始化。加深到 3 至 5 層在 ε = 0 時略好，在 ε = 0.05 時常變差。（[P11] 已查證）
- **不合法動作很多。** Losapio：只有 60.6% 的鄰區組合合法，訓練初期滿足率反而下降，約 25 次迭代後才穩定。（[P6] 已查證）
- **需求難預測時 RL 優勢消失。** CABRA 在 Paris 只追平貪婪法，論文把原因歸於該市需求的近似熵較高（0.657 對約 0.51 至 0.54）。（[P12] 已查證）
- **車隊規模極端時方法差異消失。** CABRA 報告車隊很小或很大時所有策略差不多。DeepBike 報告週末需求低，各策略相近。（[P12] [P10] 已查證）
- **車少時學得慢。** Scarpel 在 300 台車時收斂超過 100 回合，收斂後也較不穩，700 台車時約 40 回合。（[P17] 已查證）
- **多代理的兩個極端都不好。** HAG-PS：完全共享比完全獨立更差。AVD：獨立 DQN 隨車數增加而變差。（[P13] [P16] 已查證）
- **過度反應。** 叫車的 Jiao 2021 指出多台車同時湧向同一目的地會造成過度供給。Lin 2018 移除協作遮罩後，搬運次數從 460,586 增到 704,568。（[A2] [A1] 已查證）
- **資料低估潛在需求。** DeepBike 指出借不到車而放棄的人不會出現在行程紀錄中。Li 2018 用站點狀態資料估需求。（[P10] [P1] 已查證）
- **基線不統一。** Scarpel 說 "no standard dynamic rebalancing baseline exists yet"。（[P17] 已查證）
- **報告品質。** DeepBike 的 reward 符號矛盾。HAG-PS 把 γ 同時當折扣與 reward 權重。HAG-PS、AVD、SmartFlow 沒有變異數或只做單次。（[P10] [P13] [P16] [P19] 已查證）
- **EV 搬運規則化。** Bogyrbayeva 承認其 RL 結果 "do not solve for optimal relocation of EVs"，因為搬運由規則決定。（[P7] 已查證）

## 9. 論文總表

表中內容除標 推論 或 未找到 者外，皆為 已查證。

| 引用 | 連結 | 演算法 | State | Action | Reward | 決策時機 | 多車處理 | 模擬器與資料 | 基線 | 程式碼 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Li, Zheng, Yang, KDD 2018, Dynamic Bike Reposition: A Spatio-Temporal Reinforcement Learning Approach | [P1] | 深度價值網路，ε-greedy，目標參數（DQN 類，推論） | 各區車與樁、下一時段租還預測、他車待辦、本車位置與載量、時間 | 目標區 + 正負數量，級距 5；兩條剪枝規則 | 負顧客流失（借不到 + 還不了） | 三輪車完成任務時觸發 | 群內共享策略，非同步 | 兩個預測器生成需求；Citi Bike 2016，389 站，4 群，C1 有 4 台三輪車 | 不調度、隨機、貪婪、預測貪婪、最佳化模型 | 未找到 |
| Pan et al., AAAI 2019, A Deep Reinforcement Learning Framework for Rebalancing Dockless Bike Sharing Systems | [P2] | HRP，以 DDPG 為基礎的階層式 | 各區供給、前期需求與到達、支出、剩餘預算、未服務率，過去 8 步，GRU | 每區連續價格（使用者誘因） | 該步滿足請求數 | 每小時 | 每區子代理，鄰區修正 | Mobike 上海 2016；步行成本 α × 距離平方 | 隨機、OPT-FIX、DBP-UCB、DDPG、HRA、離線最佳 | 未找到 |
| Duan & Wu, 2019（MDM 2019 是由檔名推論）, Optimizing Rebalance Scheme for Dock-less Bike Sharing Systems with Adaptive User Incentive | [P3] | actor-critic，延伸 HRP | 車分布、前期租還、兩種剩餘預算、停擺事件 | 起點與終點價格，兩個 actor | 滿足使用者數 | 每天 24 時段 | 不適用（誘因） | Mobike 上海；繞路成本 C + η × δ² | HRP、DBP-UCB、隨機 | 未找到 |
| Xiao, 2018（年份由 arXiv 編號推論）, A Distributed Reinforcement Learning Solution With Knowledge Transfer Capability for A Bike Rebalancing Problem | [P4] | 每站表格 Q-learning，知識庫轉移 | 該站該小時存量 | 本站搬運數，11 個值 | 淨 reward，無明確公式 | 每小時 | 每站獨立代理 | 3 站，隨機流量 −20 至 20 | 有無轉移的比較 | 說有 GitHub，無網址 |
| Chen et al., 2021（年份由 arXiv 編號推論）, Dynamic Bicycle Dispatching of Dockless Public Bicycle-sharing Systems using Multi-objective Reinforcement Learning | [P5] | 多代理多目標 Q 學習類 | 各卡車的任務集合 | （點位, 調度數） | 4 維向量：成本、初始載量、工作量平衡、供需平衡；Pareto 保留 | 隱含於抵達點位時 | 每車一代理，路線不重疊 | 北京資料，GGNN 預測布局；9 台卡車 | NSGA-II、MOEA/D、MOPSO | 未找到 |
| Losapio et al., WOA 2021, Smart Balancing of E-scooter Sharing Systems via Deep Reinforcement Learning | [P6] | Rainbow 部分元件的 DQN，兩個代理 | n × 3：可用車、缺口、行程起訖 | 9 個鄰區之一（建議改起點或終點） | 依缺口與需求的 shaped reward；不合法給懲罰 | 每個行程請求事件 | 不選車；工作人員路線由 TSP 排 | Louisville 電動滑板車，279 區，SimPy | 無誘因 | 來信索取 |
| Bogyrbayeva et al., IEEE T-ITS 2022, A Reinforcement Learning Approach for Rebalancing Electric Vehicle Sharing Systems | [P7] | REINFORCE + baseline，LSTM 解碼加注意力 | 節點座標、EV 數、車上司機數、到各點距離、預期到達旗標 | 下一個節點；遮罩含他車已指派節點 | 負總經過時間 | 任一車完成即觸發 | 中央控制器，共同 reward | 合成 23 至 100 節點；Amsterdam car2go | Sim 啟發式 | 論文未提；見 7.5 |
| Seo et al., J. Adv. Transp. 2022, Rebalancing Docked Bicycle Sharing System with Approximate Dynamic Programming and Reinforcement Learning | [P8] | 即時 DP 與 RL（只讀摘要） | 系統狀態與隨機森林需求預測 | 作業建議；以優先序縮小候選 | 最小化期望未滿足需求 | 每 10 分鐘 | 未找到 | 未找到 | 短期再平衡、靜態前瞻 | 未找到 |
| Tan et al., CIKM 2023, RECOMMEND (Joint Rebalancing and Charging for Shared Electric Micromobility Vehicles with Energy-informed Demand) | [P9] | 每區一代理的 MARL，演算法未具名 | 各電量級的可用車、預測需求 | 搬運比例與搬運加充電比例；預測淨營收為負者設 0 | 營收 − α × 充電 − β × 里程 | 每 12 小時 | 共同目標，各代理 reward | New Brunswick 營運資料，一個月訓練一個月測試 | 不調度、固定門檻、MADDPG、Record | 未找到 |
| Yin, Kou, Cai, 2024 預印本, DeepBike: A Deep Reinforcement Learning Based Model for Large-scale Online Bike Share Rebalancing | [P10] | Double DQN | 站車數與空樁、各車載量與空位與位置、下一小時淨需求預測；51×51 雙通道 | 441 目標 × 7 數量聯合；遮罩 | α ×（流失 − 不調度流失）− β × 里程 | 每小時，忽略執行時間 | 共享 DQN，同格不重複指派 | Divvy 芝加哥 2019，451 格站，16 台車 | 不調度、貪婪、LDD-MIP、GOAH | 未找到 |
| Liang et al., arXiv 2402.03589 v2（2025）, Single- vs. Dual-Policy Reinforcement Learning for Dynamic Bike Rebalancing；短版 arXiv 2406.00868 | [P11] [P11b] | DQN；SPRL 單網路，DPRL 雙網路 | 時間、全站存量、各車（位置、目的、載量、距下次決策時間、剩餘作業）、決策類型旗標 | SPRL：(數量, 下一站)；DPRL：存量選 3 水位，路線選站 | 兩步間負流失（租與還） | 車抵達站時觸發；DPRL 抵達定存量、離開定路線 | 每車各自決策，全網 reward；短版禁止兩車同站 | 事件驅動連續時間；60 站合成資料，4 台車，容量 40 | 靜態 MIP、DR30、DR60、半 RL 混合 | 未找到 |
| Staffolani et al., IEEE T-ITS 2025, A Cost-Aware Adaptive Bike Repositioning Agent Using Deep Reinforcement Learning（CABRA） | [P12] | PPO | 各站車數與位置、所有卡車載量位置忙碌、本車 one-hot、時間 one-hot；[0, 1] 正規化 | 站點頭 K + 數量頭 2κ+1；只留危急站；裝卸交替 | 代理短缺 + 環境缺口 + 作業時間，加權 | 10 分鐘時格，空閒卡車索取 | 集中式逐台決策，每車 reward | Dublin、London、Paris、New York 紀錄資料 | 隨機、不動、受限隨機、受限貪婪、PPO-FS、SA | 有 |
| Nooshi & He, arXiv 2025, Multi-Agent Reinforcement Learning for Dynamic Mobility Resource Allocation with Hierarchical Adaptive Grouping（HAG-PS） | [P13] | PPO，分組參數共享 | 時間 sin 與 cos、各區車數、近期需求均值與標準差、OSM 特徵 | 往東西南北四鄰區的搬運量 | 未滿足比例與動作 L1 懲罰 | 每天一步 | 每區一代理，動態分組 | NYC 2024 年 1 月，106 區 | 獨立 PPO、完全共享、CDS、SePS、DyPS | 未找到 |
| Tan et al., BuildSys 2025, Small Fleet, Big Impact (SMART) | [P14] | 兩層 PPO | 上層：既定車分布與預測需求；下層：自駕車位置與分布 | 上層：每區放幾台；下層：下一個位置 | 回合末一次的滿足率 | 上層每天、下層每小時 | CTDE 共享策略 | 芝加哥電動滑板車，77 區 | SDSM、GA、RECOMMEND、IAVS、MIP | 未找到 |
| Li et al., IJCAI 2025, Optimizing the Battery-Swapping Problem in Urban E-Bike Systems with Reinforcement Learning | [P15] | Wasserstein 懲罰版 PPO | 夜、晨、次夜三段的電池數 | 每站取放電池 [−n, n]，路線淨和為零 | 各站 SBUR 的最小值 | 每天一次 | 每車負責一條循環路線 | 企業歷史資料 | 無懲罰 PPO、clip PPO、KL PPO、SAC | 未找到 |
| Li et al., arXiv 2602.13309（2026，由參考文獻推論）, Adaptive Value Decomposition: Coordinating a Varying Number of Agents in Urban Systems（AVD） | [P16] | QMIX 類價值分解，注意力 | 全站存量、時間；各車站點、載量、動作進度 | 最近 15 站 × 數量 −5 至 5 | 未找到（本次沒讀到 reward 式）；評估指標為累積租借數 | 10 分鐘時格，非同步 | 單調混合網路，變動車數 | 重播 London 與 Washington DC 紀錄 | 不動、合作貪婪、OPT、IDQN、VDN+、QMIX | 說有釋出模擬器，無網址 |
| Scarpel et al., arXiv 2605.14501（2026）, Fully Dynamic Rebalancing in Dockless Bike-Sharing Systems via Deep Reinforcement Learning | [P17] | n-step Double DQN + GAT | 卡車載量、上個動作、位置；每格存在旗標、充飽車數、距上次造訪時間、危急度 | 卸、取或充電、移到鄰格、不動 | 危急度 shaping + 多種懲罰 + 全域項 + 步懲罰 | 黏著動作；3 小時時段 | 單一卡車 | 自建離散事件模擬器；Cambridge MA，BlueBikes 2022 | 理想化靜態再平衡 | 有 |
| Betkier et al., Applied Soft Computing 2026, Service-Effort Trade-Offs in Large-Scale Bike-Sharing Rebalancing: A Hierarchical Reinforcement Learning Framework with Imitation-Based Warm-Starting | [P18] | 兩層 actor-critic（REINFORCE + baseline），BC 暖啟動 | 下層 16×16 三通道 CNN；上層各區填滿率、淨流、時間 | 上層區對區 + 數量級距；下層站對站；−∞ 遮罩 | 50 × 成功 − 50 × 失敗 − 作業成本 | 每 30 分鐘，搬運瞬間完成 | 不處理，交給下游 VRP | 重播華沙 2023 紀錄，365 站 | 不動、壓力貪婪老師、只 BC、從零 RL | 未找到（可見部分） |
| Sreevatsa K et al., arXiv 2601.00868（2025 投稿）, SmartFlow: Reinforcement Learning and Agentic AI for Bike-Sharing Optimisation | [P19] | DQN | 各站車數、小時 | 一次搬一台車 i 到 j | shaped，無公式；不合法給懲罰 | 每小時 | 單代理，後接規則排車 | 自建 Gymnasium；Citi Bike | 無實驗基線 | 有 |
| Lin et al., KDD 2018, Efficient Large-Scale Fleet Management via Multi-Agent Deep Reinforcement Learning（叫車） | [A1] | cDQN、cA2C | 各格車數與訂單、時間 one-hot、本格 ID | 6 鄰格或留下；地理與協作遮罩 | 同格平均營收 | 10 分鐘 | 共享價值，協作遮罩 | 滴滴成都、武漢 | 不管理、規則、價值迭代、表格 Q、DQN | 未找到 |
| Jiao et al., arXiv 2021, Real-world Ride-hailing Vehicle Repositioning using Deep Reinforcement Learning（叫車） | [A2] | 價值策略搜尋、deep SARSA，離線學習 | 位置、時間、供需特徵 | 6 鄰格或留下 | 車資與定位成本 | SMDP，γ^k 並按時長縮放 reward | 供需注意力、隨機策略 | 滴滴多城 | 隨機、貪婪、UCB1 | 未找到 |
| Qian, Guo, Aggarwal, arXiv 2021, DROP: Deep relocating option policy for optimal ride-hailing vehicle repositioning（叫車） | [A3] | 階層 DQN，options | 全域供需 + 本車時間與位置 | 原始移動或多步 option | 車資 − 時間與距離成本 | SMDP，γ^Δt | 共享 DQN，非同步 | NYC 計程車 2016 | DQN | 未找到 |
| Skordilis et al., arXiv 2021, A Modular and Transferable Reinforcement Learning Framework for the Fleet Rebalancing Problem（叫車） | [A4] | PPO（RLlib），CNN | 5×5 空車數、等待請求數、時間 | 5×5 再平衡請求數 | 負總等待時間 | 每 60 分鐘 | 集中式，派遣器當環境 | 芝加哥 TNP | 不再平衡、隨機、完美預測 SAR | 未找到 |
| Chen et al., IEEE T-ITS 2025, T2BR: A Hierarchical Repositioning Approach for Autonomous Mobility on Demand Systems（AMoD） | [A5] | 上層多代理 actor-critic，下層 MCTS | 各格車與訂單、時間、格 ID | 上層選區，下層 MCTS 選路線 | 區域與路段收益加權 | 區間式，閒置過久觸發 | 共享 critic | Manhattan 訂單 | 隨機、貪婪、MP、MCTS、DA2C、D3QN 等 | 未找到 |

## 10. 對我們的設定最相關的 3 到 5 種設計

以下只列做法、為何貼近、哪裡不貼近。是否採用由團隊決定。

### 10.1 事件觸發、集中式單一策略，替「剛空閒的那台車」決策

- **做法。** 車完成任務時觸發。一個共享策略替這台車決策，state 放所有車的狀態與「本車是誰」。（[P1] [P11] [P12] 已查證）
- **為何貼近。** 你們的模擬器只在卡車空閒時決策，與 Li 2018、Liang 2025 的觸發方式相同。CABRA 的 PPO 版本證明這種寫法可接 PPO。（[P1] [P11] [P12] 已查證）
- **為何貼近。** 1 台車時這就是單代理問題。換成多台車時，只要在 state 加上本車 one-hot 與他車狀態，網路結構不用換。（推論）
- **不貼近處。** CABRA 仍跑在 10 分鐘時格上，空閒車在下一個時格才決策。你們是連續時間，沒有時格。（[P12] 已查證；差異是推論）
- **不貼近處。** 這三篇都沒有寫出按經過時間折扣的形式。決策間隔差很多時，按步數折扣會讓長任務與短任務的未來價值權重相同。（[P11] 已查證；影響是推論）

### 10.2 SMDP 折扣 γ^τ，並把區間內成本累積成一次 reward

- **做法。** DROP 以 γ^Δt 折扣下一個決策點的價值，並把區間內的 reward 一起折扣。Jiao 2021 用 γ^k 跨 k 步，並按持續時間縮放 reward。（[A3] [A2] 已查證）
- **為何貼近。** 你們的決策間隔隨路網旅行時間與裝卸量變動。步行與等待成本在兩次決策之間連續累積，正好是區間 reward。（推論）
- **不貼近處。** 兩篇都是叫車，不是自行車。自行車論文中沒有找到這個寫法。（[A3] [A2] 已查證；自行車部分未找到）
- **不貼近處。** PPO 的 GAE 預設按步計算。若要用 γ^τ，GAE 的 γ 與 λ 也要改成依時間的版本。這一點在讀過的 PPO 論文中未找到。（推論）

### 10.3 分解的（站點, 數量）動作，加可行性遮罩

- **做法。** CABRA 用站點頭與數量頭兩個分布；DeepBike 用聯合表加遮罩；Liang 用容量比例的三個水位；AVD 只看最近 15 站。（[P12] [P10] [P11] [P16] 已查證）
- **為何貼近。** 3 站時動作數很小。60 到 80 站時，站點頭 80 個加數量頭 2κ+1 個，仍遠小於聯合表。（推論）
- **為何貼近。** 遮罩可擋掉載量不足、空位不足、他車已前往的站，這些都是你們模擬器可直接算出的。（推論）
- **不貼近處。** CABRA 的「只留危急站」剪枝把啟發式寫進動作空間，也讓代理不能主動選擇等待，提高作業成本。（[P12] 已查證）
- **不貼近處。** 兩個頭獨立抽樣時，數量不會依選到的站調整。CABRA 沒有討論這點。（推論）
- **證據。** 不剪枝或不遮罩時，CABRA 與 Li 2018 都報告學不起來。（[P12] [P1] 已查證）

### 10.4 Reward 用「可歸責的流失」或對照組差值，再加作業成本

- **做法。** Li 2018 與 Liang 用負的流失需求。CABRA 把短缺分成代理造成與環境造成兩類，再加作業時間。DeepBike 用本策略流失減去不調度流失。（[P1] [P11] [P12] [P10] 已查證）
- **為何貼近。** 你們的成本是步行公尺加等待秒數乘步行速度，結構上是「服務品質損失」，與流失需求同類。（推論）
- **為何貼近。** 對照組差值或歸責拆分，可降低「無論怎麼做都會發生的成本」帶來的雜訊。你們的模擬器可同時跑一份不調度的影子模擬。（CABRA 降雜訊的說法已查證；影子模擬的可行性是推論）
- **不貼近處。** 沒有論文用步行距離當 reward，所以沒有現成的尺度或權重可參考。（未找到）
- **不貼近處。** Betkier 報告成本權重太高會收斂到不動作，shaping 太密會過動。加入作業成本項時有這兩種風險。（[P18] 已查證）

### 10.5 多車非同步的價值分解或共享策略加衝突遮罩

- **做法。** AVD 用 QMIX 類混合網路與注意力，車只在前一動作完成時決策，可處理車數變動。DeepBike 與 Bogyrbayeva 用共享策略加「已指派站點」遮罩。（[P16] [P10] [P7] 已查證）
- **為何貼近。** 你們之後有多台卡車與電動三輪車，決策時間彼此錯開。AVD 是讀到的論文中唯一明確處理非同步加變動車數的自行車論文。（[P16] 已查證；「唯一」是本次範圍內的推論）
- **不貼近處。** AVD 是 value-based，不是 PPO。若用 PPO，相近的做法是 HAG-PS 的分組參數共享，但它是每天一步的區域代理，不是卡車。（[P16] [P13] 已查證）
- **不貼近處。** 卡車與三輪車容量與速度不同。混合車種的再平衡 RL 論文未找到。（未找到）
- **不貼近處。** AVD 沒報 seed 與變異數，IDQN 隨車數變差的結論也只有單次結果。（[P16] 已查證）

## 11. 讀取限制

- arXiv 從本機 shell 連不到，全部改用 WebFetch。WebFetch 回傳的是小模型對頁面的整理，引號內文字是它標為原文的片段。
- Liang 2025（[P11]）分三段讀完。Scarpel 2026（[P17]）分兩段讀完。Betkier 2026（[P18]）只讀前段，附錄與程式碼聲明可能在未讀部分。Liang 短版（[P11b]）只讀前段。
- Seo 2022（[P8]）的出版社頁面無法取得，只讀到 DOAJ 摘要。
- ITSC 2022 的 Dynamic Repositioning in Dock-less Bike-sharing System: A Multi-agent Reinforcement Learning Approach 在 IEEE 與 dblp 都無法讀取，未納入。
- SSRN 5037025（Yu et al., Dynamic Bike Repositioning Optimization Based on Full Coupling Analysis and Reinforcement Learning with Heuristics）無法讀取，未納入。
- CABRA 的 reward 權重在論文中沒有數值，GitHub 頁面因限流沒讀到。

## 參考連結

[P1]: http://urban-computing.com/pdf/KDD2018dynamic-bike-reposition.pdf
[P2]: https://www.arxiv.org/pdf/1802.04592
[P3]: https://cis.temple.edu/~wu/research/publications/Publication_files/duan_mdm_2019.pdf
[P4]: https://arxiv.org/pdf/1810.04058
[P5]: https://arxiv.org/pdf/2101.07437
[P6]: https://ceur-ws.org/Vol-2963/paper16.pdf
[P7]: https://arxiv.org/pdf/2010.02369
[P8]: https://doaj.org/article/b58c49742e4e4aeb977abe96ef436ba9
[P9]: https://par.nsf.gov/servlets/purl/10495091
[P10]: https://assets-eu.researchsquare.com/files/rs-3998473/v1_covered_2f3e5b57-935c-4d98-9d01-907b9a688ef0.pdf
[P11]: https://arxiv.org/html/2402.03589v2
[P11b]: https://arxiv.org/html/2406.00868v1
[P12]: https://www.mircomusolesi.org/papers/tist25_cabra.pdf
[P13]: https://arxiv.org/pdf/2507.20377
[P14]: https://arxiv.org/html/2510.04271v1
[P15]: https://www.ijcai.org/proceedings/2025/1029.pdf
[P16]: https://arxiv.org/pdf/2602.13309
[P17]: https://arxiv.org/html/2605.14501v1
[P18]: https://eprints.gla.ac.uk/392986/1/392986.pdf
[P19]: https://arxiv.org/pdf/2601.00868
[A1]: https://arxiv.org/pdf/1802.06444
[A2]: https://arxiv.org/pdf/2103.04555v1
[A3]: https://arxiv.org/pdf/2109.04149.pdf
[A4]: https://arxiv.org/pdf/2105.13284
[A5]: https://ira.lib.polyu.edu.hk/bitstream/10397/118606/1/Chen_T2BR_Hierarchical_Repositioning.pdf
