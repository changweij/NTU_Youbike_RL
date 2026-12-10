# F. 相鄰領域：車隊調度與重新配置的 RL 設計

調查目的：替 YouBike 2.0 台大區貨車調度的 RL 實驗（預計用 PPO）找可借用的 SAR 設計、訓練方法，以及處理「決策間隔不固定」與「多台車」的做法。
調查範圍：叫車派單與空車重新配置、汽車共享與電動滑板車、AMoD、車輛路徑 RL、庫存 RL、SMDP 與 options。自行車共享的 RL 論文由另一份調查負責，這裡不收。
資料來源：只用公開來源（arXiv、會議與期刊頁面）。調查日期 2026-12-03。

標籤定義：
- 已查證：我讀了來源的方法或實驗段落，內容和敘述相符。
- 推論：我根據來源推出的結論，來源本身沒有直接這樣說。
- 未找到：我找了，但在本次讀到的來源中沒有看到。

引文規則：每則英文引文少於 15 字，每個來源最多一則。

---

## 0. 十行摘要

1. 已上線的叫車派單系統，主流是「學每位司機狀態的價值函數，再用二分圖匹配指派」，不是端到端策略梯度（DiDi、Lyft 都是）。
2. 空車重新配置的研究多用 DQN 或 A2C，並讓所有車共享同一組參數；車數上千時才用 mean-field 或階層式 MARL。
3. PPO 在這些領域出現於兩種形式：中央規劃者一次指派一台車的 atomic 分解，以及共享策略的多代理設定。
4. AMoD 最強的模式是「RL 輸出目標車輛分布，LP 或 IP 算出實際調度」。端到端 RL 在同一問題只達 oracle 的 17%，混合法達 94.9%。
5. 決策間隔不固定時，標準做法是 SMDP：折扣用 γ^Δt，區間內的報酬先折現再累加。Menda et al. 把 GAE 改成依實際時間差折扣，可直接套進 PPO。
6. 多車共用一條時間軸時，相鄰決策的 Δt 會變很小，有效折扣趨近 1，訓練變不穩。Holler et al. 因此把 γ 降到 0.9。
7. 動作設計常見三種：選鄰近區域或停留、選目的地節點並加遮罩、輸出目標分布再交給求解器。
8. 獎勵多為系統層級的收入或成本；需要分給個別車時，常用「各車獎勵加總等於系統獎勵」的分解，避免信用分配問題。
9. 評估慣例是一天長的 episode、留出測試日、對照簡單規則與 oracle（MPC、fluid LP 上界或小問題的最佳解）。很多論文沒報 seed 數。
10. 對 YouBike 小環境最值得搬的是：事件驅動的 SMDP-PPO、以秒為單位的折扣、目的地加數量的遮罩動作、共享貨車策略、在 3 站環境算出 oracle。二分圖匹配、mean-field、離線學歷史紀錄這三項不適用。

---

## F1. 各領域主流方法與原因

### 叫車派單（order dispatch）

- DiDi 的 Xu et al. 2018 用表格式 TD(0) 學價值函數，再用 Hungarian 演算法做匹配（[Qin et al. survey](https://arxiv.org/abs/2105.01099)，已查證）。
- CVNet 把價值函數換成深度網路，仍用 KM 演算法解二分圖指派，司機之間的協調只靠匹配步驟，不靠聯合學習（[Tang et al. 2019](https://arxiv.org/abs/2106.04493v1)，已查證）。
- V1D3 用同一個中央價值函數同時做派單與重新配置，作者說 "a global centralized value function is all you need for both dispatching and repositioning"（[Tang et al. 2021](https://arxiv.org/pdf/2105.08791v3)，已查證）。
- Eshkevari et al. 用線上表格式價值更新加 Hungarian 匹配，已在 DiDi 平台上線（[Eshkevari et al. 2022](https://arxiv.org/abs/2202.05118)，已查證）。
- Lyft 用線上近似價值迭代，價值函數是線性模型。作者評估過深度學習，但認為對即時關鍵元件太不透明（[Azagirre et al. 2024](https://arxiv.org/abs/2310.13810v2)，已查證）。
- 原因：派單有「一單一車」的硬限制，交給組合最佳化處理比交給 RL 策略容易；價值函數只看單一司機狀態，車數再多也能算（[Qin et al. survey](https://arxiv.org/abs/2105.01099)，推論）。

### 空車重新配置（idle vehicle repositioning）

- Lin et al. 提出 contextual DQN 與 contextual multi-agent actor-critic（cA2C），並在評估時加一層 LP（LP-cA2C）（[Lin et al. 2018](https://arxiv.org/abs/1802.06444v2)，已查證）。
- Li et al. 用 mean-field actor-critic，每台車的 critic 只看鄰近車的平均動作（[Li et al. 2019](https://arxiv.org/pdf/1901.11454)，已查證）。
- CoRide 用 FeUdal 式階層 MARL：manager 管一區，worker 管一格，DDPG 式訓練（[Jin et al. 2019](https://arxiv.org/pdf/1905.11353)，已查證）。
- Holler et al. 同時試 DQN 與 PPO。DQN 較省樣本，PPO 較能處理系統層級獎勵（[Holler et al. 2019](https://arxiv.org/pdf/1911.11260)，已查證）。
- Jiao et al. 用歷史資料離線學價值網路，再在決策當下做一步前瞻規劃，並做了真實道路測試（[Jiao et al. 2021](https://ar5iv.labs.arxiv.org/html/2103.04555)，已查證）。
- Feng et al. 用 PPO，把整個車隊的動作拆成一台一台的 atomic 動作（[Feng et al. 2021](https://arxiv.org/abs/2009.14679v1)，已查證）。後續 Atomic-PPO 把同一招用在電動 robo-taxi 加充電（[Atomic-PPO 2025](https://arxiv.org/abs/2502.13392v2)，已查證）。
- Kullman et al. 用深度 Q 值近似做電動車叫車的指派、充電與重新配置（[Kullman et al. 2022](https://ideas.repec.org/a/inm/ortrsc/v56y2022i3p775-794.html)，已查證，只讀到摘要）。

### AMoD 與共乘

- Gammelli et al. 2021 用 A2C 加圖神經網路（GNN），策略輸出 Dirichlet 分布，代表各站的目標閒置車比例，再用最小成本整數規劃算出調度量（[Gammelli et al. 2021](https://arxiv.org/abs/2104.11434v2)，已查證）。
- Gammelli et al. 2023 把這個做法推廣成 bi-level 架構：RL 給「下一個理想狀態」，凸最佳化負責可行性。作者說這帶來 "implicit inductive bias towards feasible, high-quality solutions"（[Gammelli et al. 2023](https://arxiv.org/pdf/2305.09129)，已查證）。
- 同篇的車輛重新配置實驗中，Graph-RL 達 oracle 的 94.9%（紐約），端到端 RL 只有 17.2%（[Gammelli et al. 2023](https://arxiv.org/pdf/2305.09129)，已查證）。
- Enders et al. 用多代理 Soft Actor-Critic：每個「請求與車」的配對是一個代理，輸出分數，再用 Hungarian 解最大權重匹配（[Enders et al. 2023](https://arxiv.org/pdf/2212.07313)，已查證）。
- NeurADP 用神經網路近似 post-decision 價值，把聯合價值拆成各車價值之和，再用 ILP 指派（[Shah et al. 2020](https://arxiv.org/pdf/1911.08842)，已查證）。
- Skordilis et al. 用 PPO 加 CNN，把既有派單規則當成環境的一部分，RL 只發出重新配置請求（[Skordilis et al.](https://arxiv.org/abs/2105.13284)，已查證）。
- Wen et al. 是早期的 DQN 重新配置工作，倫敦案例中車隊規模減少 14%（[Wen et al. 2017](https://mobility.mit.edu/biblio/wen-rebalancing-shared-mobility-demand-systems-reinforcement-learning-approach)，已查證，只讀到摘要）。
- 原因：動作空間是「每條邊的流量」，直接學太大；讓 RL 只輸出每個節點的目標量，維度降為節點數（[Gammelli et al. 2023](https://arxiv.org/pdf/2305.09129)，已查證）。

### 汽車共享與電動滑板車

- Luo et al. 用 ac-PPO（action cascading）做共享電動車重新配置：先選格，再在格內選站，所有格共享策略與價值網路（[Luo et al. 2022](https://arxiv.org/abs/2211.06136v1)，已查證）。
- Losapio et al. 用 Rainbow DQN 決定滑板車使用者的取還車誘因，每筆租借請求觸發一次決策（[Losapio et al. 2021](https://ceur-ws.org/Vol-2963/paper16.pdf)，已查證）。
- 同領域仍有不少工作不用 RL。例如 Szwed et al. 的汽車共享重新配置用排序啟發式，並以 MIP 當上界（[Szwed et al. 2026](https://arxiv.org/html/2511.07724v1)，已查證）。

### 車輛路徑（VRP）

- Kool et al. 的 attention model 用 REINFORCE，baseline 是凍結模型的 greedy rollout。作者說這比學 critic 更有效率（[Kool et al. 2019](https://arxiv.org/abs/1803.08475v3)，已查證）。
- Nazari et al. 用 policy gradient 加 actor 與 critic，輸入分成靜態與動態元素（[Nazari et al. 2018](https://arxiv.org/abs/1802.04240v2)，已查證）。
- 動態 VRP 的 Joe & Lau 用類 DQN 的 TD 學狀態價值，再用模擬退火搜尋路線修改（[Joe & Lau 2020](https://ojs.aaai.org/index.php/ICAPS/article/view/6685)，已查證）。
- 多代理 VRP 環境庫 MAEnvs4VRP 的基準用 REINFORCE 加 critic baseline 與 attention 網路，不是 PPO（[MAEnvs4VRP](https://arxiv.org/html/2411.14411v1)，已查證）。
- 原因：靜態 VRP 的一個 episode 就是一條路線，greedy rollout 能直接給低變異的 baseline（[Kool et al. 2019](https://arxiv.org/abs/1803.08475v3)，推論）。

### 庫存

- Gijsbrechts et al. 用 A3C 解 lost sales、dual sourcing、多層級庫存。作者坦言 A3C "does not outperform all heuristic policies"（[Gijsbrechts et al. 2022](https://lirias.kuleuven.be/retrieve/638853)，已查證）。
- Gammelli et al. 2023 的 bi-level Graph-RL 在供應鏈庫存問題達 oracle 的 96.0% 到 99.5%，端到端 RL 在最大設定不收斂（[Gammelli et al. 2023](https://arxiv.org/pdf/2305.09129)，已查證）。

### SMDP、options 與多代理通用方法

- Options 定義為（啟動集合、策略、終止條件）。作者證明 "any MDP with a fixed set of options is an SMDP"（[Sutton et al. 1999](https://people.cs.umass.edu/~barto/courses/cs687/Sutton-Precup-Singh-AIJ99.pdf)，已查證）。
- Menda et al. 用參數共享的 TRPO 加修改版 GAE，處理事件驅動、非同步的多代理決策（[Menda et al. 2019](https://arxiv.org/abs/1709.06656v1)，已查證）。
- Xiao et al. 提出 macro-action 版的去中心與中心化 DQN，報告 "much higher performance than learning with primitive actions"（[Xiao et al. 2019](https://arxiv.org/abs/2004.08646v2)，已查證）。
- MAPPO 論文的結論是 "simple PPO-based methods can be a strong baseline in cooperative multi-agent reinforcement learning"（[Yu et al. 2022](https://arxiv.org/abs/2103.01955)，已查證，只讀到摘要）。
- 本次讀的車隊論文中，沒有一篇用 QMIX 或 MAPPO 當主方法（未找到）。最接近 CTDE 的是 Li et al. 的 mean-field critic 與 Enders et al. 的中心化 critic（[Li et al. 2019](https://arxiv.org/pdf/1901.11454)、[Enders et al. 2023](https://arxiv.org/pdf/2212.07313)，已查證）。

### 小結：方法與原因對照

| 方法家族 | 代表 | 為何被選 |
|---|---|---|
| 價值函數加組合最佳化 | CVNet、V1D3、Lyft、NeurADP | 硬限制交給求解器；可用歷史紀錄離線學；易解釋（已查證，見上） |
| 共享參數 DQN 或 A2C | Lin、Holler、Wen | 車都是同質的，一組參數服務所有車（已查證） |
| Mean-field 或階層 MARL | Li、CoRide | 車數上千，需要固定大小的鄰居摘要（已查證） |
| PPO | Feng、Atomic-PPO、Skordilis、Luo、Holler | 訓練穩定；作者引用其單調改善保證（Atomic-PPO，已查證） |
| RL 提議，LP 求解 | Gammelli 2021 與 2023、LP-cA2C | 動作維度降為節點數，可行性由求解器保證（已查證） |
| 價值加搜尋 | Jiao、Joe & Lau | 動作集合隨狀態改變，學 V 比學 Q 好用（Joe & Lau，已查證） |

---

## F2. State 設計與大車隊的可處理性

### 常見 state 元素

- 空間離散：六角格是業界標準（[Qin et al. survey](https://arxiv.org/abs/2105.01099)，已查證）。Lin et al. 用六角格，一天分成 144 個 10 分鐘時段（[Lin et al. 2018](https://arxiv.org/abs/1802.06444v2)，已查證）。
- 供需計數：各格可用車數與訂單數，加上 one-hot 的時間與自身格 ID（[Lin et al. 2018](https://arxiv.org/abs/1802.06444v2)，已查證）。
- 預測需求：Gammelli et al. 的節點特徵含目前與預估的未來需求、預估未來可用車數、票價與成本（[Gammelli et al. 2021](https://arxiv.org/abs/2104.11434v2)，已查證）。Luo et al. 也放入預期未來訂單數與訂單價值（[Luo et al. 2022](https://arxiv.org/abs/2211.06136v1)，已查證）。
- 時間：CVNet 的 state 是（位置、時間戳、情境特徵），情境特徵含週幾與假日（[Tang et al. 2019](https://arxiv.org/abs/2106.04493v1)，已查證）。Feng et al. 用 360 類的時段嵌入層（[Feng et al. 2021](https://arxiv.org/abs/2009.14679v1)，已查證）。Atomic-PPO 每個時段各用一個淺層價值網路（[Atomic-PPO 2025](https://arxiv.org/abs/2502.13392v2)，已查證）。
- 車的在途狀態：Feng et al. 依「最終目的地與剩餘行駛時間」分組計數車輛（[Feng et al. 2021](https://arxiv.org/abs/2009.14679v1)，已查證）。Holler et al. 對每台車記錄位置、移動方向、完成目前任務的剩餘時間（[Holler et al. 2019](https://arxiv.org/pdf/1911.11260)，已查證）。
- 自身狀態：Jiao et al. 實際規劃只用（位置、時間）兩項（[Jiao et al. 2021](https://ar5iv.labs.arxiv.org/html/2103.04555)，已查證）。
- 載具內部量：Atomic-PPO 把電量分成低中高三級以縮小狀態（[Atomic-PPO 2025](https://arxiv.org/abs/2502.13392v2)，已查證）。Nazari et al. 把車上剩餘載量放在動態元素（[Nazari et al. 2018](https://arxiv.org/abs/1802.04240v2)，已查證）。

### 大車隊如何變得可處理

- 共享策略：Lin et al. 讓同格同時段的車共用策略（[Lin et al. 2018](https://arxiv.org/abs/1802.06444v2)，已查證）。Menda et al. 所有代理共用一組去中心策略參數（[Menda et al. 2019](https://arxiv.org/abs/1709.06656v1)，已查證）。Luo et al. 所有格共享策略與價值網路（[Luo et al. 2022](https://arxiv.org/abs/2211.06136v1)，已查證）。
- 單網路加「被選中的車」：Holler et al. 一次只為一台可用車選動作，網路輸入是該車，加上其他車與訂單當情境（[Holler et al. 2019](https://arxiv.org/pdf/1911.11260)，已查證）。
- 可變數量的池化：Holler et al. 用學出的加權池化把所有車與訂單壓成固定長度向量（[Holler et al. 2019](https://arxiv.org/pdf/1911.11260)，已查證）。Enders et al. 用 attention 池化，訓練用 50 台車，直接套到 100 台車效能沒有下降，作者稱方法 "non-parametric w.r.t. the number of agents"（[Enders et al. 2023](https://arxiv.org/pdf/2212.07313)，已查證）。
- Mean-field：Li et al. 用鄰居平均動作當 critic 輸入。原因是車數一直變，"a naive concatenation of all other agents' actions cannot form a valid input"（[Li et al. 2019](https://arxiv.org/pdf/1901.11454)，已查證）。
- GNN：Gammelli et al. 的 A2C-GNN 對節點數與連接數線性擴展；在 4×4 格訓練的策略零樣本套到其他城市，差距在 2.5% 以內（[Gammelli et al. 2021](https://arxiv.org/abs/2104.11434v2)，已查證）。
- Atomic 分解：策略輸出大小取決於區域數平方，不取決於車數（[Feng et al. 2021](https://arxiv.org/abs/2009.14679v1)，已查證）。
- 價值分解：NeurADP 把聯合價值拆成各車價值之和，網路評估次數與車數成線性（[Shah et al. 2020](https://arxiv.org/pdf/1911.08842)，已查證）。
- 聚合狀態：Skordilis et al. 的 state 只有 5×5 格的閒置車數、等待請求數與時間；同一策略不重訓直接套到 1,000 與 10,000 台車（[Skordilis et al.](https://arxiv.org/abs/2105.13284)，已查證）。

---

## F3. Action 設計與不固定決策間隔

### Action 模式

- 選鄰格或停留：Lin et al. 每台車 7 個動作，6 個鄰格加停留（[Lin et al. 2018](https://arxiv.org/abs/1802.06444v2)，已查證）。Jiao et al. 也是目前格加 6 鄰格（[Jiao et al. 2021](https://ar5iv.labs.arxiv.org/html/2103.04555)，已查證）。Holler et al. 用 8 方向固定時長移動加原地等待（[Holler et al. 2019](https://arxiv.org/pdf/1911.11260)，已查證）。
- 選目的地區域：Feng et al. 的 atomic 動作是一組起訖區對（o, d），d 等於 o 代表不動（[Feng et al. 2021](https://arxiv.org/abs/2009.14679v1)，已查證）。V1D3 從車附近的格子抽候選目的地，永遠包含原地（[Tang et al. 2021](https://arxiv.org/pdf/2105.08791v3)，已查證）。
- 分層動作：Luo et al. 先選格（自己加 6 鄰格），再由第二個網路在格內排序站點（[Luo et al. 2022](https://arxiv.org/abs/2211.06136v1)，已查證）。
- 目標分布加求解器：Gammelli et al. 的動作 "defines the percentage of currently idle vehicles to be rebalanced towards station"，再由最小成本 IP 轉成各邊流量（[Gammelli et al. 2021](https://arxiv.org/abs/2104.11434v2)，已查證）。Skordilis et al. 的動作是每格的重新配置請求數矩陣，交給既有派單器執行（[Skordilis et al.](https://arxiv.org/abs/2105.13284)，已查證）。
- 打分加匹配：Enders et al. 每個配對輸出接受或拒絕機率，再用 Hungarian 決定最終指派（[Enders et al. 2023](https://arxiv.org/pdf/2212.07313)，已查證）。
- 選下一個節點：Kool et al. 的 decoder 一次選一個節點，已拜訪節點被遮掉（[Kool et al. 2019](https://arxiv.org/abs/1803.08475v3)，已查證）。
- 縮小數量動作：Gijsbrechts et al. 在多層級庫存把「訂購量」改成「base-stock 水準」以控制動作空間（[Gijsbrechts et al. 2022](https://lirias.kuleuven.be/retrieve/638853)，已查證）。

### 遮罩（masking）

- Lin et al. 的 geographic context 遮掉邊界與湖泊等無效格；collaborative context 只保留價值不低於停留的鄰格，避免兩車互相交換位置（[Lin et al. 2018](https://arxiv.org/abs/1802.06444v2)，已查證）。
- Nazari et al. 三條遮罩規則：需求為零的點不可去、載量為零時遮掉所有客戶、需求超過剩餘載量的客戶遮掉（[Nazari et al. 2018](https://arxiv.org/abs/1802.04240v2)，已查證）。
- Feng et al. 若起點 L 分鐘內沒有可用車，該動作機率設為零（[Feng et al. 2021](https://arxiv.org/abs/2009.14679v1)，已查證）。
- Holler et al. 在司機廣播半徑內有訂單時，關掉重新配置動作（[Holler et al. 2019](https://arxiv.org/pdf/1911.11260)，已查證）。
- Losapio et al. 不遮罩，改成對無效動作給大懲罰並扣「生命數」（[Losapio et al. 2021](https://ceur-ws.org/Vol-2963/paper16.pdf)，已查證）。

### 不固定的決策間隔

固定步長的論文：Lin et al. 10 分鐘（[Lin et al. 2018](https://arxiv.org/abs/1802.06444v2)）、Enders et al. 1 分鐘（[Enders et al. 2023](https://arxiv.org/pdf/2212.07313)）、Feng et al. 每分鐘一個決策時點（[Feng et al. 2021](https://arxiv.org/abs/2009.14679v1)）、Atomic-PPO 5 分鐘（[Atomic-PPO 2025](https://arxiv.org/abs/2502.13392v2)）、Luo et al. 10 分鐘（[Luo et al. 2022](https://arxiv.org/abs/2211.06136v1)）（皆已查證）。

事件驅動或 SMDP 的做法：

- SMDP Q-learning：option 從 s 走 k 步到 s′，目標值是區間內折現後的累積報酬加 γ^k max Q(s′, o′)（[Sutton et al. 1999](https://people.cs.umass.edu/~barto/courses/cs687/Sutton-Precup-Singh-AIJ99.pdf)，已查證）。
- CVNet 的 TD 目標是 R̃ + γ^k V(s′)。車資被視為平均分攤在 k 步內再折現，R̃ = R(γ^k − 1) / (k(γ − 1))。作者說這樣能處理 "temporally extended courses of action over a broad range of time scales"（[Tang et al. 2019](https://arxiv.org/abs/2106.04493v1)，已查證）。
- V1D3 同樣以 γ^Δt 折扣 Bellman 與 TD 更新（[Tang et al. 2021](https://arxiv.org/pdf/2105.08791v3)，已查證）。
- Jiao et al. 用 options 表示重新配置與載客，各有持續時間；司機閒置超過 L 分鐘（通常 5 到 10 分鐘）才觸發重新配置。作者寫 "Repositioning is reviewed at much coarser time intervals, e.g., every 100 seconds."（[Jiao et al. 2021](https://ar5iv.labs.arxiv.org/html/2103.04555)，已查證）。
- Holler et al. 的決策時點是司機變成可用、送完訂單或完成重新配置。每步折扣是 γ^(t′ − t)（[Holler et al. 2019](https://arxiv.org/pdf/1911.11260)，已查證）。
- Holler et al. 也發現車越多，相鄰決策的時間差越小，有效折扣趨近 1，於是把 γ 降到 0.9。作者寫 "Training with a discount factor close to one can make the training unstable"（[Holler et al. 2019](https://arxiv.org/pdf/1911.11260)，已查證）。
- Holler et al. 在重新配置時長加小雜訊，讓司機很少在同一時刻要動作（[Holler et al. 2019](https://arxiv.org/pdf/1911.11260)，已查證）。
- Menda et al. 的模擬器可以 "step the environment from event to event"。區間內的離散報酬以 e^(−βΔτ) 加權累加，TD 誤差是 δ = r + e^(−βΔt) V(o′) − V(o)；GAE 的權重依實際決策時間差衰減，稱為 M-GAE。原文用 γ 當連續時間折扣率，這裡改寫成 β（[Menda et al. 2019](https://arxiv.org/abs/1709.06656v1)，已查證）。
- Menda et al. 的野火實驗中，固定步長小於 1 秒時效能接近事件驅動，大於 1 秒時明顯變差。要讓衝突機率維持 0.1，固定步長需隨代理數約以 N^2.2 縮小（[Menda et al. 2019](https://arxiv.org/abs/1709.06656v1)，已查證）。
- Xiao et al. 的去中心學習者只在自己的 macro-action 結束時更新，報酬以 γ^(t − t_m) 累加；中心學習者在任一代理結束時更新，只對還在執行的代理取 max（[Xiao et al. 2019](https://arxiv.org/abs/2004.08646v2)，已查證）。
- MAEnvs4VRP 的 SmallestTimeAgentSelector "selects the agent with the smallest acumulated time since departure from the depot"，一步只讓一台車動作（[MAEnvs4VRP](https://arxiv.org/html/2411.14411v1)，已查證）。
- Joe & Lau 的動態 VRP 則仍是固定時點，"A decision epoch or decision point k occurs at every time step t(k)"（[Joe & Lau 2020](https://ojs.aaai.org/index.php/ICAPS/article/view/6685)，已查證）。

---

## F4. Reward 設計與多代理信用分配

### Reward 模式

- 收入：CVNet 的獎勵是車資，空車移動為零（[Tang et al. 2019](https://arxiv.org/abs/2106.04493v1)，已查證）。Holler et al. 指派訂單得到票價，重新配置為零（[Holler et al. 2019](https://arxiv.org/pdf/1911.11260)，已查證）。
- 收入減移動成本：Gammelli et al. 是配對行程利潤減重新配置成本（[Gammelli et al. 2021](https://arxiv.org/abs/2104.11434v2)，已查證）。Lin et al. 把每次移動成本設為 0.6，約 1.2 公里乘每公里 0.5 元（[Lin et al. 2018](https://arxiv.org/abs/1802.06444v2)，已查證）。Feng et al. 空車移動給負成本，不動為零（[Feng et al. 2021](https://arxiv.org/abs/2009.14679v1)，已查證）。
- 服務數：NeurADP 的獎勵是服務的請求數（[Shah et al. 2020](https://arxiv.org/pdf/1911.08842)，已查證）。
- 等待時間：Skordilis et al. 的獎勵是負的總顧客等待時間（[Skordilis et al.](https://arxiv.org/abs/2105.13284)，已查證）。
- 成本增量：Joe & Lau 的獎勵是兩次決策之間總成本（行駛、等待、時間窗懲罰）的變化量（[Joe & Lau 2020](https://ojs.aaai.org/index.php/ICAPS/article/view/6685)，已查證）。
- 塑形項：Luo et al. 的獎勵是供需缺口項加訂單價值加空站獎勵，減去重新配置距離的平方，權重 1、2、0.3（[Luo et al. 2022](https://arxiv.org/abs/2211.06136v1)，已查證）。Li et al. 在個人收入上加目的地供需差（DP）與接駕距離項（[Li et al. 2019](https://arxiv.org/pdf/1901.11454)，已查證）。
- 平滑：Eshkevari et al. 用每格滾動平均平滑車資，降低臨時補貼與動態定價帶來的雜訊（[Eshkevari et al. 2022](https://arxiv.org/abs/2202.05118)，已查證）。
- 路徑問題：Nazari et al. 的獎勵是負的總行駛距離（[Nazari et al. 2018](https://arxiv.org/abs/1802.04240v2)，已查證）。Kool et al. 以期望路線長度為目標，獎勵等同負路線長度（[Kool et al. 2019](https://arxiv.org/abs/1803.08475v3)，推論）。
- 庫存：Gijsbrechts et al. 的成本含訂購、持有與每單位缺貨懲罰（[Gijsbrechts et al. 2022](https://lirias.kuleuven.be/retrieve/638853)，已查證）。

### 多代理信用分配

- 平均獎勵：Lin et al. 讓同一格同一時段抵達的所有車共享平均收入（[Lin et al. 2018](https://arxiv.org/abs/1802.06444v2)，已查證）。
- 個人獎勵較好：Li et al. 的實驗中，個人收入比共享平均收入好；個人收入加 DP 最好（[Li et al. 2019](https://arxiv.org/pdf/1901.11454)，已查證）。
- 可加總的分解：Enders et al. 每個代理拿自己配對的利潤，未被選上就是零，各代理獎勵加總等於系統獎勵，作者以此避開信用分配問題（[Enders et al. 2023](https://arxiv.org/pdf/2212.07313)，已查證）。
- 司機中心與系統中心：Holler et al. 的司機中心訓練通常較穩；PPO 較能處理系統中心獎勵（[Holler et al. 2019](https://arxiv.org/pdf/1911.11260)，已查證）。
- 階層：CoRide 只給 manager 環境獎勵，worker 拿內在獎勵，即近期狀態變化與 manager 目標的 cosine 相似度（[Jin et al. 2019](https://arxiv.org/pdf/1905.11353)，已查證）。
- 共享聯合獎勵：Menda et al. 的代理共享同一個聯合獎勵（[Menda et al. 2019](https://arxiv.org/abs/1709.06656v1)，已查證）。原文沒有細講其他代理觸發的事件如何歸入某代理的區間（[Menda et al. 2019](https://arxiv.org/abs/1709.06656v1)，未找到）。

---

## F5. 訓練與評估慣例

### 模擬器與資料

- DiDi 以真實資料校準的格網模擬器，被 Lin、Li、CoRide 沿用；CoRide 報告模擬與真實司機收入的 Pearson 相關 0.9853（[Jin et al. 2019](https://arxiv.org/pdf/1905.11353)，已查證）。
- KDD Cup 2020 的 DiDi 平台可重播整天的交易，含取消模型；V1D3 用它評估（[Tang et al. 2021](https://arxiv.org/pdf/2105.08791v3)，已查證）。Survey 指出該平台未開源，並列出 AMoDeus、MATSim 等工具（[Qin et al. survey](https://arxiv.org/abs/2105.01099)，已查證）。
- 公開資料重播：紐約計程車（[Enders et al. 2023](https://arxiv.org/pdf/2212.07313)、[Shah et al. 2020](https://arxiv.org/pdf/1911.08842)、[Atomic-PPO 2025](https://arxiv.org/abs/2502.13392v2)）、芝加哥 TNP（[Skordilis et al.](https://arxiv.org/abs/2105.13284)）、路易維爾滑板車（[Losapio et al. 2021](https://ceur-ws.org/Vol-2963/paper16.pdf)）（皆已查證）。
- Luo et al. 把上海共享電動車模擬器開源（[Luo et al. 2022](https://arxiv.org/abs/2211.06136v1)，已查證）。
- NeurADP 在曼哈頓路網上跑，4,373 個路口、9,540 條邊（[Shah et al. 2020](https://arxiv.org/pdf/1911.08842)，已查證）。

### Episode 長度與訓練量

- 一天 144 步（10 分鐘一步）（[Lin et al. 2018](https://arxiv.org/abs/1802.06444v2)，已查證；episode 等於一天屬推論）。
- 60 步（[Gammelli et al. 2021](https://arxiv.org/abs/2104.11434v2)，已查證）。
- 早尖峰 8:30 到 9:30 共 60 步（[Enders et al. 2023](https://arxiv.org/pdf/2212.07313)，已查證）。
- 360 分鐘工作日；75 次策略迭代，每次 300 個 episode；clip 從 0.2 線性衰減到 0.01（[Feng et al. 2021](https://arxiv.org/abs/2009.14679v1)，已查證）。
- 24 小時 1,440 步，重新配置每 60 分鐘一次（[Skordilis et al.](https://arxiv.org/abs/2105.13284)，已查證）。
- 每天 288 步；約 10 次策略迭代收斂，每次在 30 顆 CPU 上 15 到 20 分鐘（[Atomic-PPO 2025](https://arxiv.org/abs/2502.13392v2)，已查證）。
- 調參成本：Gijsbrechts et al. 每個問題約試 250 組超參數，總計約 3,000 次執行、約 2,500 美元雲端運算（[Gijsbrechts et al. 2022](https://lirias.kuleuven.be/retrieve/638853)，已查證）。

### Baseline 與上界

- 簡單規則：隨機、greedy、需求導向、不調度（[Lin et al. 2018](https://arxiv.org/abs/1802.06444v2)、[Holler et al. 2019](https://arxiv.org/pdf/1911.11260)、[Skordilis et al.](https://arxiv.org/abs/2105.13284)，已查證）。
- 完美資訊 oracle：Gammelli et al. 用 MPC-tri-level，A2C-GNN 在成都與紐約分別差 oracle 2.2% 與 1.6%（[Gammelli et al. 2021](https://arxiv.org/abs/2104.11434v2)，已查證）。
- Fluid LP 上界：Atomic-PPO 達上界的 91%，power-of-k 規則 71%（[Atomic-PPO 2025](https://arxiv.org/abs/2502.13392v2)，已查證）。
- 小問題最佳解：Gijsbrechts et al. 在 dual sourcing 六個可算最佳解的設定中都在 2% 以內（[Gijsbrechts et al. 2022](https://lirias.kuleuven.be/retrieve/638853)，已查證）。
- Dual bound：Kullman et al. 用 Benders 分解算完美資訊下界（[Kullman et al. 2022](https://ideas.repec.org/a/inm/ortrsc/v56y2022i3p775-794.html)，已查證）。
- 求解器：Nazari et al. 對照 Clarke-Wright、Sweep、OR-Tools（[Nazari et al. 2018](https://arxiv.org/abs/1802.04240v2)，已查證）。Kool et al. 的 baseline 在訓練時 "we force the result to be deterministic by selecting greedily"（[Kool et al. 2019](https://arxiv.org/abs/1803.08475v3)，已查證）。

### Seed、資料切分與指標

- Lin et al. 其他方法平均 3 次執行，DQN 取 6 次中最好的 3 次（[Lin et al. 2018](https://arxiv.org/abs/1802.06444v2)，已查證）。
- Enders et al. 依日期切成 200 天訓練、25 天驗證、20 天測試（[Enders et al. 2023](https://arxiv.org/pdf/2212.07313)，已查證）。
- Feng et al. 每次評估平均 300 個工作日（[Feng et al. 2021](https://arxiv.org/abs/2009.14679v1)，已查證）。
- Gammelli et al. 2021 沒報 seed 或測試 episode 數（[Gammelli et al. 2021](https://arxiv.org/abs/2104.11434v2)，未找到）。Feng et al. 也沒報 seed 數（[Feng et al. 2021](https://arxiv.org/abs/2009.14679v1)，未找到）。
- 常見指標：GMV、訂單回應率（ORR）、司機總收入（TDI）、服務需求數、重新配置成本或次數、達 oracle 百分比（[Lin et al. 2018](https://arxiv.org/abs/1802.06444v2)、[Gammelli et al. 2021](https://arxiv.org/abs/2104.11434v2)，已查證）。
- 重新配置次數值得報：LP-cA2C 的重新配置次數約為 DQN 的一半（304,752 對 606,932），GMV 反而較高（[Lin et al. 2018](https://arxiv.org/abs/1802.06444v2)，已查證）。

### 真實部署

- CVNet Basic 在三個城市的線上 A/B 測試，回應率、完成率、司機收入提升 0.5% 到 2%（[Tang et al. 2019](https://arxiv.org/abs/2106.04493v1)，已查證）。
- Eshkevari et al. 的 A/B 測試司機總收入提升 1.3% 以上，全面上線後主要指標最高提升 5.3%（[Eshkevari et al. 2022](https://arxiv.org/abs/2202.05118)，已查證）。
- Lyft 用 switchback 實驗，因為隨機分用戶會透過共用司機互相干擾；無車可派的請求減少 13%，年化增量營收超過 3,000 萬美元（[Azagirre et al. 2024](https://arxiv.org/abs/2310.13810v2)，已查證）。
- Lyft 早期版本忽略取消、換司機與車種，導致不少錯誤決策；效果要 2 到 3 小時才穩定，所以實驗桶要超過 4 小時（[Azagirre et al. 2024](https://arxiv.org/abs/2310.13810v2)，已查證）。
- Jiao et al. 的方法當作司機助手，在真實平台上和自行判斷的資深司機比較（[Jiao et al. 2021](https://ar5iv.labs.arxiv.org/html/2103.04555)，已查證）。
- Survey 結論是目前沒有公開模擬器真實到可以直接部署，已部署的系統改用離線 RL 加線上規劃，"Sim2real transfer algorithms for ridesharing agents are urgently sought after."（[Qin et al. survey](https://arxiv.org/abs/2105.01099)，已查證）。

---

## F6. 哪些能搬到小型自行車調度，哪些不能

對照的設定：事件驅動、連續時間；貨車抵達某處或裝卸完成時要指令；間隔不固定；真實路網；找不到車的人走去下一站，沒人放棄；成本是步行公尺數加等待秒數乘步行速度；先做 3 站 1 車，之後 60 到 80 站、數台車。

### 可以搬的

1. 事件驅動的 SMDP-PPO。把每台貨車的一次指令當成一個 option，區間報酬是區間內步行成本增量的折現和，GAE 用 M-GAE 依實際秒數折扣（[Menda et al. 2019](https://arxiv.org/abs/1709.06656v1)、[Sutton et al. 1999](https://people.cs.umass.edu/~barto/courses/cs687/Sutton-Precup-Singh-AIJ99.pdf)，推論）。
2. 折扣用「每秒」定義，不用「每次決策」定義。例如半衰期 1 小時時 γ_秒 = 0.5^(1/3600)，再取 γ_秒^Δt。這樣裝卸 2 分鐘和跨區開 15 分鐘會有不同折扣（[Tang et al. 2019](https://arxiv.org/abs/2106.04493v1)、[Holler et al. 2019](https://arxiv.org/pdf/1911.11260)，推論）。
3. 多台車時，每台車保留自己的軌跡與自己的 Δt，不要把所有車的決策排成一條共用時間軸。否則會遇到 Holler et al. 的「Δt 變小、γ 趨近 1、訓練不穩」問題（[Holler et al. 2019](https://arxiv.org/pdf/1911.11260)、[Xiao et al. 2019](https://arxiv.org/abs/2004.08646v2)，推論）。
4. 一次只讓一台要指令的貨車決策，這和事件驅動模擬器天然吻合。做法同 Holler et al. 的「被選中的車」與 MAEnvs4VRP 的最早時間選擇器；同一時刻多車要指令時，按順序決策並讓前一台的指令先寫進 state，如 atomic 分解（[Holler et al. 2019](https://arxiv.org/pdf/1911.11260)、[MAEnvs4VRP](https://arxiv.org/html/2411.14411v1)、[Feng et al. 2021](https://arxiv.org/abs/2009.14679v1)，推論）。
5. 所有貨車共享一組 PPO 參數，state 放自身資訊（位置、載量、要指令的原因）加全域站點資訊加其他車的目的地與預計抵達時間。Holler et al. 也把其他車的剩餘任務時間放進輸入（[Holler et al. 2019](https://arxiv.org/pdf/1911.11260)、[Lin et al. 2018](https://arxiv.org/abs/1802.06444v2)，推論）。
6. State 加入時間特徵與短期預測需求。週期性需求可以用時段嵌入或週幾特徵（[Tang et al. 2019](https://arxiv.org/abs/2106.04493v1)、[Feng et al. 2021](https://arxiv.org/abs/2009.14679v1)、[Gammelli et al. 2021](https://arxiv.org/abs/2104.11434v2)，推論）。
7. 動作拆成「目的地站」與「裝卸量」兩段，像 Luo et al. 的先選格再選站。裝卸量也可以改成「目標庫存水準」，由規則算出實際件數，如 Gijsbrechts et al. 用 base-stock 水準取代訂購量（[Luo et al. 2022](https://arxiv.org/abs/2211.06136v1)、[Gijsbrechts et al. 2022](https://lirias.kuleuven.be/retrieve/638853)，推論）。
8. 遮罩要涵蓋貨車載量、站點空位與現有車數、目前位置，規則可照 Nazari et al. 的載量遮罩寫。60 到 80 站時，可只開放路網行駛時間最近的 k 站，類似 V1D3 的候選目的地與 Feng et al. 的 L 分鐘限制（[Nazari et al. 2018](https://arxiv.org/abs/1802.04240v2)、[Tang et al. 2021](https://arxiv.org/pdf/2105.08791v3)、[Feng et al. 2021](https://arxiv.org/abs/2009.14679v1)，推論）。
9. Reward 用負的步行成本增量，結構上接近 Skordilis et al. 的負等待時間與 Joe & Lau 的成本增量。數台車時先用共享團隊獎勵加中心化 critic（MAPPO 風格）。步行成本是全系統的，很難像 Enders et al. 那樣拆成可加總的個別獎勵（[Skordilis et al.](https://arxiv.org/abs/2105.13284)、[Joe & Lau 2020](https://ojs.aaai.org/index.php/ICAPS/article/view/6685)、[Enders et al. 2023](https://arxiv.org/pdf/2212.07313)、[Yu et al. 2022](https://arxiv.org/abs/2103.01955)，推論）。
10. 3 站 1 車的小環境應該算出 oracle，例如完美需求資訊下的窮舉或 DP，報「達 oracle 百分比」。這是 Gammelli（MPC oracle）、Atomic-PPO（fluid 上界）與 Gijsbrechts（小問題最佳解）的共同做法（[Gammelli et al. 2021](https://arxiv.org/abs/2104.11434v2)、[Atomic-PPO 2025](https://arxiv.org/abs/2502.13392v2)、[Gijsbrechts et al. 2022](https://lirias.kuleuven.be/retrieve/638853)，推論）。
11. Baseline 至少放「不調度」與一個門檻式啟發規則，評估用留出的日子，報多個 seed 與調度次數（[Enders et al. 2023](https://arxiv.org/pdf/2212.07313)、[Lin et al. 2018](https://arxiv.org/abs/1802.06444v2)，推論）。
12. 擴到 60 到 80 站時，「RL 給各站目標量，求解器排路線」值得當第二方案比較。Gammelli et al. 2023 在 AMoD 上大幅勝過端到端 RL。但貨車有裝卸時間與載量，求解器會變成 VRP 類問題，不再是單純 LP（[Gammelli et al. 2023](https://arxiv.org/pdf/2305.09129)，推論）。
13. 保留事件驅動模擬，不要改成固定步長。Menda et al. 顯示步長大於事件尺度時效能明顯下降，且固定步長的計算量隨代理數快速增加（[Menda et al. 2019](https://arxiv.org/abs/1709.06656v1)，推論）。

### 不能搬或不划算的

1. 二分圖匹配派單。叫車的核心是「車對乘客」一對一配對；貨車調度沒有乘客請求要配對（[Qin et al. survey](https://arxiv.org/abs/2105.01099)，推論）。
2. 從大量歷史紀錄離線學價值函數。DiDi 與 Lyft 有大量司機軌跡；YouBike 團隊沒有貨車決策紀錄可學（[Jiao et al. 2021](https://ar5iv.labs.arxiv.org/html/2103.04555)、[Azagirre et al. 2024](https://arxiv.org/abs/2310.13810v2)，推論）。
3. Mean-field。它要很多同質代理才有意義，Li et al. 的格網模擬器約 7,000 位司機；幾台貨車用不到（[Li et al. 2019](https://arxiv.org/pdf/1901.11454)，推論）。
4. 六角格加鄰格移動。貨車在路網上站對站行駛，行駛時間不固定，鄰格一步的動作太局部（[Lin et al. 2018](https://arxiv.org/abs/1802.06444v2)，推論）。
5. 以收入或訂單回應率為獎勵與指標。YouBike 設定裡沒人放棄，沒有「流失需求」，未滿足需求全部變成步行公尺數（推論，依任務設定）。
6. 線上 A/B 與 switchback 部署。課程專案不會上線；只有「使用者互相干擾會讓隨機分組失效」這個觀念值得記住（[Azagirre et al. 2024](https://arxiv.org/abs/2310.13810v2)，推論）。
7. 階層式 MARL（CoRide）。為上百格設計，3 站 1 車無層級可分（[Jin et al. 2019](https://arxiv.org/pdf/1905.11353)，推論）。
8. 期待 RL 一定勝過啟發式。庫存領域的 A3C 也沒全面勝過啟發規則，且調參很貴（[Gijsbrechts et al. 2022](https://lirias.kuleuven.be/retrieve/638853)，推論）。

### 叫車與自行車調度的結構差異

- 叫車車輛不載庫存，只載一位乘客；自行車貨車要決定裝卸幾台，這比較像 VRP 的載量與庫存的訂購量（[Nazari et al. 2018](https://arxiv.org/abs/1802.04240v2)、[Gijsbrechts et al. 2022](https://lirias.kuleuven.be/retrieve/638853)，推論）。
- 叫車的獎勵是行程結束時才拿到的正收入；YouBike 的成本在每個使用者走路時持續發生，所以區間內累加與折現比「車資平均分攤」更直接（[Tang et al. 2019](https://arxiv.org/abs/2106.04493v1)、[Menda et al. 2019](https://arxiv.org/abs/1709.06656v1)，推論）。

---

## 論文表

| 文獻 | 連結 | 領域 | 演算法 | State | Action | Reward | 決策時機 | 多代理處理 | 模擬器 / 資料 | 部署 |
|---|---|---|---|---|---|---|---|---|---|---|
| Lin et al. 2018, Efficient Large-Scale Fleet Management via Multi-Agent Deep Reinforcement Learning (KDD) | [arXiv 1802.06444](https://arxiv.org/abs/1802.06444v2) | 叫車重新配置 | cDQN, cA2C, LP-cA2C | 各格車數與訂單數、時間、自身格 | 6 鄰格或停留，含遮罩 | 同格同時段平均收入，可含移動成本 | 固定 10 分鐘 | 共享策略，collaborative context 避免衝突 | DiDi 校準格網模擬器，含 Wuhan | 未找到 |
| Xu et al. 2018, Large-Scale Order Dispatch in On-Demand Ride-Hailing Platforms (KDD) | [經 survey 轉述](https://arxiv.org/abs/2105.01099) | 叫車派單 | 表格 TD(0) 加 Hungarian | 位置、時間 | 指派訂單 | 車資 | 派單視窗 | 價值函數加二分圖匹配 | DiDi | 是（survey 所述） |
| Tang et al. 2019, A Deep Value-network Based Approach for Multi-Driver Order Dispatching (KDD) | [arXiv 2106.04493](https://arxiv.org/abs/2106.04493v1) | 叫車派單 | CVNet（SMDP 價值網路，Lipschitz 正則） | 位置、時間、供需情境 | option：載客或空車移動 | 車資分攤後折現 | SMDP，γ^k | 匹配步驟協調 | DiDi 模擬器，3 到 4 城 | 是，A/B 提升 0.5% 到 2% |
| Tang et al. 2021, Value Function is All You Need (V1D3, KDD) | [arXiv 2105.08791](https://arxiv.org/pdf/2105.08791v3) | 叫車派單加重新配置 | 共享價值函數 | 位置、時間 | 匹配；候選目的地 | 車資，空車為零 | SMDP，γ^Δt | 中央價值函數 | KDD Cup 2020 平台 | 否，作者稱進行中 |
| Jiao et al. 2021, Real-world ride-hailing vehicle repositioning using deep RL | [arXiv 2103.04555](https://ar5iv.labs.arxiv.org/html/2103.04555) | 叫車重新配置 | 離線價值網路加決策時規劃 | 位置、時間（可加供需） | 目前格或 6 鄰格 | 車資減移動成本，目標為每小時收入 | 閒置超過 L 分鐘觸發 | 小車隊各自獨立 | 歷史資料 | 是，真實道路測試 |
| Holler et al. 2019, Deep RL for Multi-Driver Vehicle Dispatching and Repositioning (ICDM) | [arXiv 1911.11260](https://arxiv.org/pdf/1911.11260) | 叫車派單加重新配置 | DQN, PPO | 時間、被選中的車、所有車與訂單 | 鄰近訂單或 8 方向移動或等待 | 票價 | 事件驅動，γ^(t′−t) | 單網路一次一台車，加權池化 | 自建連續座標模擬器，成都 GAIA 資料 | 否 |
| Li et al. 2019, Efficient Ridesharing Order Dispatching with Mean Field MARL (WWW) | [arXiv 1901.11454](https://arxiv.org/pdf/1901.11454) | 叫車派單 | mean-field actor-critic | 格、時間、在途旗標 | 從鄰近訂單選一筆 | 個人收入加 DP 與接駕距離 | 固定 10 分鐘 | mean-field，CTDE | DiDi 格網與座標模擬器 | 未找到 |
| Jin et al. 2019, CoRide (CIKM) | [arXiv 1905.11353](https://arxiv.org/pdf/1905.11353) | 派單加重新配置 | 階層 MARL，DDPG 式 | 格內車數、訂單數、熵、訂單特徵 | 對真假訂單打排序權重 | manager 外在獎勵，worker 內在獎勵 | 固定 10 分鐘 | manager 與 worker，attention 通訊 | DiDi 格網，3 城 | 未找到 |
| Eshkevari et al. 2022, RL in the Wild (KDD) | [arXiv 2202.05118](https://arxiv.org/abs/2202.05118) | 叫車派單 | 線上表格價值更新加 Hungarian | 格 | 匹配 | 平滑後車資 | 每 2 秒匹配 | 匹配協調 | DiDi 模擬器 | 是，A/B 加 1.3% 以上 |
| Azagirre et al. 2024, A Better Match for Drivers and Riders (Lyft) | [arXiv 2310.13810](https://arxiv.org/abs/2310.13810v2) | 叫車派單 | 線上近似價值迭代，線性模型 | 位置、時間、供需 | 匹配 | 折現車資 | SMDP，每幾秒匹配 | 匹配協調 | 模擬器僅粗估 | 是，switchback，無車率減 13% |
| Shah et al. 2020, NeurADP (AAAI) | [arXiv 1911.08842](https://arxiv.org/pdf/1911.08842) | 共乘 | 神經 ADP 加 ILP | 位置、時間、已排行程、附近車數 | 可行請求組合 | 服務請求數 | 固定 60 秒 | 價值拆成各車和 | 紐約計程車，曼哈頓路網 | 否 |
| Feng, Gluzman, Dai 2021, Scalable Deep RL for Ride-Hailing | [arXiv 2009.14679](https://arxiv.org/abs/2009.14679v1) | 叫車派單加空車移動 | PPO，atomic 分解 | 時間、各區車與乘客計數 | 起訖區對，含遮罩 | 載客獎勵減空車成本 | 每分鐘一個決策時點 | 中央規劃者逐台決策 | DiDi 資料，5 區 1,000 車 | 否 |
| Atomic-PPO 2025, Electric Robo-Taxi Dispatch and Charger Allocation | [arXiv 2502.13392](https://arxiv.org/abs/2502.13392v2) | 電動 robo-taxi | PPO，atomic 分解 | 各狀態車數、等待訂單、充電樁 | 載客、移動、充電、略過 | 車資減移動與充電成本 | 固定 5 分鐘 | 逐台決策 | 紐約 TLC，10 區 300 車 | 否 |
| Kullman et al. 2022, Dynamic Ride-Hailing with Electric Vehicles (Transp. Sci.) | [IDEAS](https://ideas.repec.org/a/inm/ortrsc/v56y2022i3p775-794.html) | 電動車叫車 | 深度 Q 值近似 | 未找到（只讀摘要） | 指派、充電、重新配置 | 利潤 | 未找到 | 未找到 | 曼哈頓資料 | 否 |
| Wen, Zhao, Jaillet 2017 (ITSC workshop) | [MIT 頁面](https://mobility.mit.edu/biblio/wen-rebalancing-shared-mobility-demand-systems-reinforcement-learning-approach) | MoD 重新配置 | DQN | 未找到 | 移動閒置車 | 未找到 | 未找到 | 未找到 | 倫敦代理人模擬 | 否 |
| Gammelli et al. 2021, GNN RL for AMoD (CDC) | [arXiv 2104.11434](https://arxiv.org/abs/2104.11434v2) | AMoD | A2C 加 GNN，Dirichlet 策略 | 閒置車、預估可用車、需求與預測、價格成本 | 目標閒置車分布，IP 轉流量 | 利潤減重新配置成本 | 固定步長，60 步 | 中央策略，GNN | 成都與紐約，16 站 | 否 |
| Gammelli et al. 2023, Graph RL for Network Control via Bi-Level Optimization (ICML) | [arXiv 2305.09129](https://arxiv.org/pdf/2305.09129) | AMoD、庫存、流量 | A2C 加 GNN，bi-level | 節點庫存或車數、需求預測、邊成本 | 理想下一狀態，凸規劃求動作 | 營收減成本 | 固定步長 | 中央策略 | 紐約、深圳、合成供應鏈 | 否 |
| Enders et al. 2023, Hybrid Multi-agent DRL for AMoD (L4DC) | [arXiv 2212.07313](https://arxiv.org/pdf/2212.07313) | AMoD | 多代理 SAC 加 Hungarian | 請求、車、全域 attention 情境 | 每個請求車配對接受或拒絕 | 個別利潤，加總等於系統 | 固定 1 分鐘 | 共享參數，中心化 critic | 紐約計程車，8 到 250 車 | 否 |
| Skordilis et al., Modular and Transferable RL for Fleet Rebalancing | [arXiv 2105.13284](https://arxiv.org/abs/2105.13284) | 車隊重新配置 | PPO 加 CNN | 5×5 格閒置車、等待請求、時間 | 每格重新配置請求數 | 負總等待時間 | 每 60 分鐘 | 中央策略，包住既有派單器 | 芝加哥 TNP | 否 |
| Luo et al. 2022, Fleet Rebalancing for Expanding Shared e-Mobility Systems | [arXiv 2211.06136](https://arxiv.org/abs/2211.06136v1) | 共享電動車 | ac-PPO | 站點車數、空位、電量、預期訂單 | 先選格再選站 | 供需缺口加訂單價值減距離平方 | 固定 10 分鐘 | 每格一代理，共享網路 | 上海資料，開源模擬器 | 否 |
| Losapio et al. 2021, Smart Balancing of E-scooter Sharing Systems via DRL (WOA) | [CEUR](https://ceur-ws.org/Vol-2963/paper16.pdf) | 電動滑板車誘因 | Rainbow DQN | 各區可用車、缺口、起訖區 | 9 鄰區之一 | 缺口與需求相關；無效動作懲罰 | 每筆租借事件 | 取車與還車兩代理 | 路易維爾資料，SimPy | 否 |
| Szwed et al. 2026, Ranking-Based Optimization for Vehicle Relocation (TR-C) | [arXiv 2511.07724](https://arxiv.org/html/2511.07724v1) | 汽車共享（非 RL 對照） | 排序啟發式，MIP 上界 | 各區車數、預測需求、行駛時間 | 指派人員搬車 | 總行程時間 | 固定 15 分鐘 | 中央規則 | 克拉科夫資料 | 未找到 |
| Kool et al. 2019, Attention, Learn to Solve Routing Problems! (ICLR) | [arXiv 1803.08475](https://arxiv.org/abs/1803.08475v3) | VRP | REINFORCE 加 greedy rollout baseline | 節點嵌入、部分路線 | 下一節點，遮罩 | 負路線長度 | 每選一點一步 | 單車 | 合成實例 | 否 |
| Nazari et al. 2018, RL for Solving the VRP (NeurIPS) | [arXiv 1802.04240](https://arxiv.org/abs/1802.04240v2) | VRP | policy gradient，actor-critic | 靜態座標、動態需求與載量 | 下一節點，三條遮罩 | 負總距離 | 每選一點一步 | 單車 | 合成 VRP10 到 100 | 否 |
| Joe & Lau 2020, DRL for DVRP with Stochastic Customers (ICAPS) | [ICAPS](https://ojs.aaai.org/index.php/ICAPS/article/view/6685) | 動態 VRP | 類 DQN 的 V 學習加模擬退火 | 時間、各車剩餘路線成本與懲罰 | 修改指派車的路線 | 成本增量 | 固定時點 | 新單插入單一車 | 合成同日配送，2 到 4 車 | 否 |
| MAEnvs4VRP 2024, Multi-Agent Environments for VRP | [arXiv 2411.14411](https://arxiv.org/html/2411.14411v1) | 多車 VRP 環境庫 | REINFORCE 加 critic，attention | 靜態與動態節點、自身、其他車、全域 | 下一節點，遮罩 | 負距離加未服務懲罰 | 一步一車，可選最早時間 | 代理選擇器 | 7 種 VRP 環境 | 否 |
| Gijsbrechts et al. 2022, Can DRL Improve Inventory Management? (MSOM) | [KU Leuven](https://lirias.kuleuven.be/retrieve/638853) | 庫存 | A3C | 在庫加在途訂單 | 訂購量或 base-stock 水準 | 負成本 | 每期 | 多層級用 base-stock 簡化 | 合成加真實消費品資料 | 否 |
| Menda et al. 2019, DRL for Event-Driven Multi-Agent Decision Processes (IEEE T-ITS) | [arXiv 1709.06656](https://arxiv.org/abs/1709.06656v1) | 事件驅動 MARL | PS-TRPO 加 M-GAE | 各代理觀測 | macro-action | 共享聯合獎勵，區間內折現累加 | 事件驅動，e^(−βΔt) | 參數共享，各自軌跡 | 公車滯留、無人機滅火 | 否 |
| Xiao et al. 2019, Macro-Action-Based Deep MARL (CoRL) | [arXiv 2004.08646](https://arxiv.org/abs/2004.08646v2) | 非同步 MARL | Dec-HDDRQN, DDRQN | 各代理觀測歷史 | macro-action | 區間累積折現 | 非同步，γ^τ | 去中心與中心化兩版 | 倉儲送工具等 | 否 |
| Sutton, Precup, Singh 1999, Between MDPs and semi-MDPs (AIJ) | [PDF](https://people.cs.umass.edu/~barto/courses/cs687/Sutton-Precup-Singh-AIJ99.pdf) | 理論 | SMDP Q-learning, intra-option | 一般 | option | 區間累積折現 | γ^k | 不適用 | 不適用 | 不適用 |
| Yu et al. 2022, The Surprising Effectiveness of PPO in Cooperative Multi-Agent Games (NeurIPS) | [arXiv 2103.01955](https://arxiv.org/abs/2103.01955) | 通用 MARL | MAPPO | 依環境 | 依環境 | 團隊獎勵 | 同步步長 | 中心化價值函數 | SMAC 等 | 否 |
| Qin, Zhu, Ye, RL for Ridesharing: An Extended Survey | [arXiv 2105.01099](https://arxiv.org/abs/2105.01099) | 叫車綜述 | 綜述 | 六角格為業界標準 | 格或路網節點 | 依論文 | 依論文 | 依論文 | KDD Cup 2020、AMoDeus、MATSim | 指出已部署者用離線 RL 加線上規劃 |

表格中「未找到」表示我在讀到的段落中沒有看到該欄資訊。Kullman et al. 與 Wen et al. 只讀到摘要。MAPPO 只讀到摘要。
