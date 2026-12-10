# E. 開源程式碼調查：單車與共享載具調度 RL 的訓練方式與 SAR 寫法

調查日期 2026-12-03。所有 GitHub 連結都固定到我讀過的 commit，所以行號不會漂移。我沒有執行任何儲存庫的程式碼，只讀檔案。

標記規則：

- [已查證] 我讀了連結指向的檔案、issue 或論文頁面。
- [推論] 我根據程式碼推出的結論，原作者沒有明寫。
- [未找到] 我找過，沒找到。

## 摘要

1. 我讀了 18 個儲存庫的原始碼，其中 6 個逐檔細讀。另有約 17 個只看 README 或檔案清單，或判定為不相關。學術論文多半沒有公開程式碼。
2. 和你們設定最像的是 edos08/BSS-DynamicRebalancing-RL、zhangchi9/toronto_bike_share_rl、DeveloperAmrit/rebike。三者都是貨車閒下來才問一次策略。
3. 框架分兩派。SB3 與 sb3-contrib 用在 Toronto、rebike、learning-to-rebalance、SmartFlow、iREbikeLANCE。自寫 PyTorch 用在 edos08、CABRA、Gammelli 系列。單車調度用 RLlib、CleanRL、PettingZoo 的實作我沒找到。
4. 介面幾乎都是單一 Gymnasium `Env`。多台貨車最常見的做法是同一個 policy 依序詢問每台閒置車，沒有人用 PettingZoo。
5. 動作有三種寫法：下一站乘搬運量、目標填充率、先選分區再選站。rebike 把 (站, 填充率) 攤平成 `Discrete(N*K)` 配 MaskablePPO，遮罩在單一種子下多拿約 14 return。
6. rebike 和 Toronto 都報告，最有用的獎勵改動是「減去同一天無貨車影子模擬的結果」，並讓所有策略面對同一批騎乘者。
7. 半馬可夫折扣幾乎沒人做對。SB3 只接受常數 `gamma`。edos08 有用 `gamma ** steps`，但自己的 issue #164 承認時長錯位一步，也把時間截斷當成終止。
8. 訓練設定集中在 PPO `lr=3e-4`、`n_steps` 256 到 2048、`batch` 256 到 512、`gamma=0.99`、1M 到 3M steps、3 個種子。Toronto 用 3 個種子比 6 種演算法，DQN 平均最好，但和 MaskablePPO 的差距不顯著。
9. 品質訊號普遍弱。納入比較的 repo 裡只有 edos08、MARO、SmartFlow 有 CI。MARO 已封存，citi_bike 情境只有 greedy 和 LP 範例，沒有 RL 範例。多數研究碼種子數未報告或只有一個。
10. 建議：保持模擬器不認識 RL，外掛一個 Gymnasium adapter，每次 TruckIdle 回傳一步，`info` 帶經過秒數。先在 3 站上用 DQN 和 MaskablePPO 各跑 3 個種子，再自寫一版用 `gamma ** dt` 的目標值做對照。

## E1 找到的儲存庫

搜尋方式：GitHub repository search、GitHub code search (關鍵字如 `MaskablePPO bike`、`truck_idle`、`semi-MDP`)、一般網頁搜尋論文附的程式碼。我把 38 個候選以 `git clone --depth 1` 只取程式碼檔，放在 `/tmp/survey_e/`。

### A 組：和你們的設定最像，原始碼已細讀

| 儲存庫 | 內容 | 標記 |
|---|---|---|
| [edos08/BSS-DynamicRebalancing-RL](https://github.com/edos08/BSS-DynamicRebalancing-RL/blob/790a3e052c/README.md) | 無樁電動單車，一台貨車，自寫 DDQN 加 GAT 圖網路。正在把模擬器改寫成不認識 RL 的 v2，RL 變成外掛 adapter。論文 [arXiv 2605.14501](https://arxiv.org/abs/2605.14501)。 | [已查證] |
| [zhangchi9/toronto_bike_share_rl](https://github.com/zhangchi9/toronto_bike_share_rl/blob/14887d77cd/README.md) | 多倫多約 1,070 站分成約 20 區，貨車閒置才決策，SB3 比較 6 種演算法，各 3 種子。課程專案但很完整。 | [已查證] |
| [DeveloperAmrit/rebike](https://github.com/DeveloperAmrit/rebike/blob/4e38406f25/README.md) | Jersey City 60 站，一台貨車，事件驅動，MaskablePPO，目標填充率動作，影子日差額獎勵。課程作業。 | [已查證] |
| [AlessandroStaffolani/cabra-paper](https://github.com/AlessandroStaffolani/cabra-paper/blob/b2c1f85738/README.md) | CABRA，IEEE T-ITS 2025 論文附碼。自寫 PPO，兩層決策，最多 40 台貨車共用一個 policy。 | [已查證] |
| [microsoft/maro](https://github.com/microsoft/maro/tree/34c2dc9cae/maro/simulator/scenarios/citi_bike) | 微軟的事件驅動模擬平台，有 citi_bike 情境。沒有貨車，自行車直接在站間轉移。RL 範例只有貨櫃與 VM 情境。已封存。 | [已查證] |

### B 組：研究原始碼，相近問題

| 儲存庫 | 內容 | 標記 |
|---|---|---|
| [DanieleGammelli/gnn-rl-for-amod](https://github.com/DanieleGammelli/gnn-rl-for-amod/blob/6e8ec2353b/README.md) | 自駕車隊再平衡。GNN 輸出 Dirichlet 分佈當「期望車輛分佈」，再用 CPLEX 線性規劃算實際流量。論文 [arXiv 2104.11434](https://arxiv.org/abs/2104.11434)。 | [已查證] |
| [DanieleGammelli/graph-rl-for-network-optimization](https://github.com/DanieleGammelli/graph-rl-for-network-optimization/blob/1d8b94d86a/README.md) | 同一作者 ICML 2023 的雙層框架，含動態車輛路徑。 | [已查證] |
| [StanfordASL/graph-rl-for-eamod](https://github.com/StanfordASL/graph-rl-for-eamod/blob/569df00edb/README.md) | 電動自駕車隊版本，SAC-GNN 加 Gurobi。只讀 README。 | [已查證] README |
| [bhatiaabhinav/gym-BSS](https://github.com/bhatiaabhinav/gym-BSS/blob/436890b8f4/gym_BSS/envs/supriyo_implementation/env.py) | 早期 Gym 環境，95 區，動作是各區目標配置。 | [已查證] |
| [upupsheep/DDPG-With-EnvBSS](https://github.com/upupsheep/DDPG-With-EnvBSS/blob/ccc0511e37/ddpg_func_optlayer.py) | 在 gym-BSS 上跑 DDPG，用 cvxpy 投影層強制滿足容量限制。 | [已查證] |
| [mcederle99/FairMSS](https://github.com/mcederle99/FairMSS/blob/f654df980b/README.md) | ACC 2025 論文附碼，公平性導向的表格式 Q-learning。論文 [arXiv 2403.15780](https://arxiv.org/pdf/2403.15780v2)。 | [已查證] |
| [lorypota/FRLMR-public](https://github.com/lorypota/FRLMR-public/blob/56190d32cb/README.md) | 延伸 FairMSS，加入受限 MDP 拉格朗日乘數。 | [已查證] |
| [DiTo97/odysseus-escooter-dqn](https://github.com/DiTo97/odysseus-escooter-dqn/blob/ad2305a6fd/README.md) | 電動滑板車，JAX 版 DQN Zoo Rainbow，兩個代理人分別管取車與放車。論文 [CEUR Vol-2963](https://ceur-ws.org/Vol-2963/paper16.pdf)。 | [已查證] |
| [manluow/ev-simulator](https://github.com/manluow/ev-simulator/blob/e6eb3c41be/README.md) | 電動車共享的模擬器，論文是多代理 DRL，但 repo 只放模擬器，沒有 RL 程式碼。 | [已查證] |
| [mingyxu/MAMR](https://github.com/mingyxu/MAMR) | 叫車平台的派單與車輛重新定位 MARL，PyTorch。只讀 README。 | [已查證] README |

### C 組：課程或個人專案

| 儲存庫 | 內容 | 標記 |
|---|---|---|
| [shamathmika/learning-to-rebalance](https://github.com/shamathmika/learning-to-rebalance/blob/4c72ec1952/README.md) | 舊金山 20 站，一台車，固定 30 分鐘一步，SB3 PPO 與 DQN 加表格 Q-learning，多種子。 | [已查證] |
| [AdityaSreevatsaK/SmartFlow](https://github.com/AdityaSreevatsaK/SmartFlow/blob/d1289be544/src/library_based/train.py) | 30 站，SB3 DQN，一步搬一台車。論文 [arXiv 2601.00868](https://arxiv.org/pdf/2601.00868)。 | [已查證] |
| [betanddontcare/iREbikeLANCE](https://github.com/betanddontcare/iREbikeLANCE/blob/6a2b72a788/README.md) | 華沙資料，SB3 PPO 預設參數，附 React 介面。 | [已查證] |
| [lindsaymorgan/Mobike-...](https://github.com/lindsaymorgan/Mobike-Bike-Sharing-System-Dispatch-Optimization-Using-Reinforcement-Learning/blob/6c8a329fae/fake-very-small-test/pytorch_bike_dqn_test_multicar_new_reliab_final.py) | 自寫 PyTorch DQN，多台車輪流決策。 | [已查證] |
| [ianxxiao/reinforcement_learning_project](https://github.com/ianxxiao/reinforcement_learning_project/blob/07847232ef/README.md) | 2018 年 Citi Bike 單站玩具問題。相關論文 [arXiv 1810.04058](https://arxiv.org/pdf/1810.04058)。 | [已查證] |
| [MattScho/ReinforcementLearning_UserIncentivization...](https://github.com/MattScho/ReinforcementLearning_UserIncentivizationForBikeshareRebalancing/blob/497ca1383b/Bikeshare-RL/experiments/global_model_environment_test_suite.py) | 用使用者誘因而非貨車，舊版 stable_baselines `PPO2` 預設參數。 | [已查證] |
| [rqhu1995/BRP-Reinforcement-Learning](https://github.com/rqhu1995/BRP-Reinforcement-Learning/blob/19a12b6ea4/README.md) | 靜態調度，改寫 VRP-RL 的指標網路。 | [已查證] README |
| [talvi1/ECE1724](https://github.com/talvi1/ECE1724/blob/df5756cd55/Project/bike_share_env.py) | 多倫多大學課程專案，連續動作，SB3 A2C。 | [已查證] |

其他小型專案我只看了檔案清單，沒有深入：Cookie460/citibike-rl (兩站)、YUUKIGZC/bike-sharing-rl (畢業專題)、thienanbui、cory1219、theethatp、747399yyyyyy-sys、ZrjZL、dan-whelan。[已查證] 檔案清單

### D 組：有論文但沒找到程式碼

| 論文 | 重點 | 標記 |
|---|---|---|
| Liang 等，[arXiv 2402.03589](https://arxiv.org/html/2402.03589v1) | 60 站，多車，事件驅動，車輛到站才決策，DQN。論文內沒有程式碼連結。 | [未找到] 程式碼 |
| Liang 等，[arXiv 2406.00868](https://arxiv.org/html/2406.00868v1) | 同組的雙 policy 版本，存貨與路徑分開學。 | [未找到] 程式碼，網頁內容在附錄前截斷 |
| Pan 等，AAAI 2019，[arXiv 1802.04592](https://arxiv.org/pdf/1802.04592) | 無樁單車，價格誘因，DDPG 延伸。 | [未找到] 程式碼 |
| [arXiv 2105.13284](https://arxiv.org/pdf/2105.13284) | 車隊再平衡，RLlib PPO 包住黑盒派車器。 | [未找到] 程式碼 |

### 搜到但排除

- [ungkuamer/COMP3931-Improved](https://github.com/ungkuamer/COMP3931-Improved/blob/8999380318/README.md) 雖然用 MaskablePPO，但題目是自行車道擴建，不是調度。[已查證]
- [jasmine9-cmu-F26/BikeFlowAI](https://github.com/jasmine9-cmu-F26/BikeFlowAI/blob/5348dfe3ff/README.md) 是騎乘者的行程規劃器。[已查證]
- [yuanmingchen922/Ebike_battey_swap](https://github.com/yuanmingchen922/Ebike_battey_swap/blob/b07959819f/README.md) 是換電站選址。[已查證]
- [Roberock/OptimalRelocationRL](https://github.com/Roberock/OptimalRelocationRL/blob/5eaf9a36f4/README.md) 只有 README 和 LICENSE。[已查證]
- CityLearn 我沒查。它的領域是建築能源，和貨車調度無關。[推論]

## E2 框架、介面與 SAR 的程式碼寫法

### 框架與介面總覽

| 類別 | 儲存庫 | 標記 |
|---|---|---|
| SB3 加 sb3-contrib | Toronto、rebike、learning-to-rebalance、SmartFlow、iREbikeLANCE、ECE1724 | [已查證] |
| 舊版 stable_baselines (TF1) | MattScho | [已查證] |
| 自寫 PyTorch | edos08、CABRA、Gammelli 系列、Mobike | [已查證] |
| 自寫 PyTorch 加 PyTorch Geometric | edos08 (GATv2)、Gammelli (GCN) | [已查證] |
| JAX 加 DQN Zoo，介面是 dm_env | ESBDQN | [已查證] |
| 平台自帶 RL 工具 | MARO 的 `maro.rl` | [已查證] |
| 表格式 Q-learning | FairMSS、FRLMR | [已查證] |
| RLlib、CleanRL、Tianshou、PettingZoo | 單車調度用例 | [未找到] |

### edos08/BSS-DynamicRebalancing-RL

- 介面：自寫 `gymnasium.Env`。但 `step` 回傳順序是 `(observation, reward, done, terminated, info)`，第四個值代表「3 小時時段結束」，不是 Gymnasium 的 `truncated`。[已查證] [fully_dynamic_env.py#L718-L918](https://github.com/edos08/BSS-DynamicRebalancing-RL/blob/790a3e052c/src/bss_rebalancing/gymnasium_env/src/gymnasium_env/envs/fully_dynamic_env.py#L718-L918)
- 狀態：環境回傳的向量有 `17 + 2 * len(cells)` 維，含前一個動作 one-hot、貨車所在格 one-hot、各格是否危急、邊界旗標、系統車輛比例等。[已查證] [fully_dynamic_env.py#L313-L319](https://github.com/edos08/BSS-DynamicRebalancing-RL/blob/790a3e052c/src/bss_rebalancing/gymnasium_env/src/gymnasium_env/envs/fully_dynamic_env.py#L313-L319)、[#L1259-L1310](https://github.com/edos08/BSS-DynamicRebalancing-RL/blob/790a3e052c/src/bss_rebalancing/gymnasium_env/src/gymnasium_env/envs/fully_dynamic_env.py#L1259-L1310)。訓練迴圈另外從 `info["cell_dict"]` 建一張格子圖，節點特徵是 `truck_cell`、`critic_score`、`eligibility_score`、`total_bikes`。[已查證] [train.py#L443-L470](https://github.com/edos08/BSS-DynamicRebalancing-RL/blob/790a3e052c/src/bss_rebalancing/rl_training/src/rl_training/train.py#L443-L470)
- 動作：`Discrete(8)`，STAY、上下左右、DROP_BIKE、PICK_UP_BIKE、CHARGE_BIKE。沒有遮罩，無效動作給懲罰。[已查證] [utils.py#L70-L78](https://github.com/edos08/BSS-DynamicRebalancing-RL/blob/790a3e052c/src/bss_rebalancing/gymnasium_env/src/gymnasium_env/simulator/utils.py#L70-L78)
- 獎勵：手調的塑形常數，例如每步 `BASE_COST=-0.1`、`INVALID_ACTION=-1.0`、放到危急格 `+1.0`、讓危急格恢復 `+2.0`。回合結束再扣「總失敗數除以時段數」。[已查證] [fully_dynamic_env.py#L126-L177](https://github.com/edos08/BSS-DynamicRebalancing-RL/blob/790a3e052c/src/bss_rebalancing/gymnasium_env/src/gymnasium_env/envs/fully_dynamic_env.py#L126-L177)、[#L909-L910](https://github.com/edos08/BSS-DynamicRebalancing-RL/blob/790a3e052c/src/bss_rebalancing/gymnasium_env/src/gymnasium_env/envs/fully_dynamic_env.py#L909-L910)
- 決策間隔：每個動作耗時換算成 30 秒的 tick 數，放在 `info["steps"]`。DQN 目標值用 `discount = self.gamma ** batch.steps`。[已查證] [dqn_agent.py#L166-L167](https://github.com/edos08/BSS-DynamicRebalancing-RL/blob/790a3e052c/src/bss_rebalancing/rl_training/src/rl_training/agents/dqn_agent.py#L166-L167)
- 但 replay buffer 存的是 `state.steps`，也就是「進入這個狀態的上一個動作」的時長。[已查證] [replay_buffer.py#L66](https://github.com/edos08/BSS-DynamicRebalancing-RL/blob/790a3e052c/src/bss_rebalancing/rl_training/src/rl_training/memory/replay_buffer.py#L66)。作者在 [issue #164](https://github.com/edos08/BSS-DynamicRebalancing-RL/issues/164) 承認這個錯位，原文是 "every transition is discounted with the previous action's duration"。同一 issue 也列出時間截斷被當成終止、動作期間的每步獎勵沒有折扣。[已查證]
- 多車：v1 只有一台車。[已查證] v2 規格支援多台車，每台車有指令佇列，閒置時發出 `TruckIdle` 通知。[已查證] [SPEC.md#L36-L43](https://github.com/edos08/BSS-DynamicRebalancing-RL/blob/790a3e052c/docs/sim-v2/SPEC.md#L36-L43)
- 架構重點：v2 規格第一條目標是 "A simulator that knows nothing about RL."，RL、啟發式和基準都是同一 API 的客戶端。[已查證] [SPEC.md#L13-L25](https://github.com/edos08/BSS-DynamicRebalancing-RL/blob/790a3e052c/docs/sim-v2/SPEC.md#L13-L25)。adapter 規劃是每次 `TruckIdle` 一步、`info["elapsed_s"]`、標準 `terminated` 與 `truncated`。[已查證] [SPEC.md#L625-L632](https://github.com/edos08/BSS-DynamicRebalancing-RL/blob/790a3e052c/docs/sim-v2/SPEC.md#L625-L632)。這個 adapter (`bss_gym.GridZoneEnv`) 在我讀的 commit 還沒有程式碼，只有 [issue #165](https://github.com/edos08/BSS-DynamicRebalancing-RL/issues/165)。[未找到] 程式碼
- 控制器介面：`Controller.reset(sim)` 與 `Controller.act(sim, notes)`，`run_episode` 跑到 `truck_idle`、`wakeup` 或 `truck_resumed` 通知才交還控制。[已查證] [base.py#L17-L80](https://github.com/edos08/BSS-DynamicRebalancing-RL/blob/790a3e052c/src/bss_rebalancing/policies/src/bss_policies/base.py#L17-L74)

### zhangchi9/toronto_bike_share_rl

- 介面：`RebalanceEnv(gym.Env)` 包住底層 `BikeShareEnv`，docstring 寫明它是模擬器的「RL 視角」。[已查證] [wrapper.py#L1-L12](https://github.com/zhangchi9/toronto_bike_share_rl/blob/14887d77cd/rl/wrapper.py#L1-L12)
- 決策間隔：`_advance` 每分鐘模擬一次，直到有貨車閒置才回傳，期間把每分鐘的塑形獎勵直接加總，沒有折扣。[已查證] [wrapper.py#L212-L224](https://github.com/zhangchi9/toronto_bike_share_rl/blob/14887d77cd/rl/wrapper.py#L212-L224)。`gamma=0.999` 是每次決策的常數。[已查證] [train.py#L33](https://github.com/zhangchi9/toronto_bike_share_rl/blob/14887d77cd/rl/train.py#L33)。註解說是「每分鐘決策」，但貨車執行多站任務時兩次決策間隔遠大於一分鐘，所以實際折扣時距會隨任務長度變。[推論]
- 多車：同一分鐘有多台閒置車時，依序詢問，前幾台的回合獎勵回傳 0，最後一台問完才模擬這一分鐘。後問的車能在觀測中看到前面車的待執行指令。[已查證] [wrapper.py#L226-L237](https://github.com/zhangchi9/toronto_bike_share_rl/blob/14887d77cd/rl/wrapper.py#L226-L237)
- 狀態：每區的滿空狀態與趨勢、梯度提升模型的短期需求預測、時間、所有貨車位置與載量，另加四組工程特徵。[已查證] [README.md](https://github.com/zhangchi9/toronto_bike_share_rl/blob/14887d77cd/README.md)
- 動作：`Discrete`，區到區的移動或等待，任務內依預估需求逐站搬最多 5 台。[已查證] README 與 [wrapper.py#L1-L12](https://github.com/zhangchi9/toronto_bike_share_rl/blob/14887d77cd/rl/wrapper.py#L1-L12)
- 遮罩：`action_masks()` 給 MaskablePPO 用，遮掉從空區搬出和搬入滿區。[已查證] [wrapper.py#L239-L241](https://github.com/zhangchi9/toronto_bike_share_rl/blob/14887d77cd/rl/wrapper.py#L239-L241)、[report.md#L440-L442](https://github.com/zhangchi9/toronto_bike_share_rl/blob/14887d77cd/docs/report.md#L440-L442)
- 獎勵：每分鐘的金額結果減去無貨車基準在同一分鐘的結果，再加回每天固定的貨車租金，最後除以 `reward_scale`。[已查證] [wrapper.py#L1-L12](https://github.com/zhangchi9/toronto_bike_share_rl/blob/14887d77cd/rl/wrapper.py#L1-L12)

### DeveloperAmrit/rebike

- 介面：`gymnasium.Env`，有 `action_masks()`，配 sb3-contrib `MaskablePPO`。[已查證] [env.py#L127-L150](https://github.com/DeveloperAmrit/rebike/blob/4e38406f25/src/rebike/env.py#L127-L150)
- 狀態：`6N+3` 維，N=60 時 363 維。含各站填充率、貨車位置 one-hot、載量、時間的 sin 與 cos、下一小時預期淨流入、30 分鐘內到站的在途車、到各站的行車時間、一小時後的預估填充率。[已查證] [README.md](https://github.com/DeveloperAmrit/rebike/blob/4e38406f25/README.md)
- 動作：`Discrete(N*K)`，60 站乘 6 檔 (5 個目標填充率加上「開過去但不搬」)，共 360 個。貨車到站後自動搬到目標填充率。[已查證] README 與 [configs/default.yaml](https://github.com/DeveloperAmrit/rebike/blob/4e38406f25/configs/default.yaml)
- 獎勵：`-(lost - lost_shadow) - 0.2*km - 0.25*(failed - failed_shadow)`。影子日是同一天、同一批預先抽好的騎乘者、沒有貨車。[已查證] [env.py#L207-L247](https://github.com/DeveloperAmrit/rebike/blob/4e38406f25/src/rebike/env.py#L207-L247)
- 決策間隔：每個動作的行車加裝卸分鐘數換算成 5 分鐘 tick，期間逐 tick 模擬需求，獎勵直接加總。`gamma` 是常數 0.99。[已查證] [env.py#L207-L247](https://github.com/DeveloperAmrit/rebike/blob/4e38406f25/src/rebike/env.py#L207-L247)、[default.yaml](https://github.com/DeveloperAmrit/rebike/blob/4e38406f25/configs/default.yaml)
- 多車：單一貨車。[已查證]

### AlessandroStaffolani/cabra-paper (CABRA)

- 介面：自寫環境包裝器，不是 Gym。動作帶遮罩，用 `np.ma.masked_array` 實作。[已查證] [action_space.py#L185-L214](https://github.com/AlessandroStaffolani/cabra-paper/blob/b2c1f85738/cabra/environment/action_space.py#L185-L214)
- 動作：兩層。先由 zone policy 選區，再由 reposition policy 選區內節點與搬運量 (0 到 19)。[已查證] [zones_env_wrapper.py#L77-L91](https://github.com/AlessandroStaffolani/cabra-paper/blob/b2c1f85738/cabra/environment/zones_env_wrapper.py#L77-L91)、[設定檔 L43-L68](https://github.com/AlessandroStaffolani/cabra-paper/blob/b2c1f85738/config/training/new-york/cabra/1_7322afb5-7cf5-4a0e-b5ae-2452d08ef7f0.yaml#L43-L68)
- 狀態：設定檔列出 `current-zone`、`current-truck`、`truck-features` (位置、載量、是否忙碌)、`dataset-time`、各區特徵。[已查證] [設定檔 L252-L275](https://github.com/AlessandroStaffolani/cabra-paper/blob/b2c1f85738/config/training/new-york/cabra/1_7322afb5-7cf5-4a0e-b5ae-2452d08ef7f0.yaml#L252-L275)
- 獎勵：`-(w_env*env_shortages) - w_s*shortages - w_c*cost + bonus + penalty`，無效動作罰 -100。[已查證] [reward.py#L122-L131](https://github.com/AlessandroStaffolani/cabra-paper/blob/b2c1f85738/cabra/environment/reward.py#L122-L131)、[設定檔 L240-L251](https://github.com/AlessandroStaffolani/cabra-paper/blob/b2c1f85738/config/training/new-york/cabra/1_7322afb5-7cf5-4a0e-b5ae-2452d08ef7f0.yaml#L240-L251)
- 決策間隔：固定 600 秒一步。只有閒置車會被問。全部車都忙時呼叫 `empty_step`，把這段時間的缺車數累積到下一次轉移的獎勵。[已查證] [rollout_sampler.py#L58-L155](https://github.com/AlessandroStaffolani/cabra-paper/blob/b2c1f85738/cabra/run/runner/rollout_sampler.py#L58-L155)、[wrapper.py#L387-L397](https://github.com/AlessandroStaffolani/cabra-paper/blob/b2c1f85738/cabra/environment/wrapper.py#L387-L397)。折扣仍是每次轉移乘一次 `gamma=0.9`。[推論]
- 多車：同一個 policy 依序處理 `idle_trucks(step)`，每處理完一台就更新下一台看到的狀態。紐約設定 40 台、1,765 節點。[已查證] [rollout_sampler.py#L66-L117](https://github.com/AlessandroStaffolani/cabra-paper/blob/b2c1f85738/cabra/run/runner/rollout_sampler.py#L66-L117)、[設定檔 L282-L294](https://github.com/AlessandroStaffolani/cabra-paper/blob/b2c1f85738/config/training/new-york/cabra/1_7322afb5-7cf5-4a0e-b5ae-2452d08ef7f0.yaml#L282-L294)

### microsoft/maro

- citi_bike 決策：每 `resolution` 個 tick 檢查一次，填充率 ≥ 0.8 的站發 Supply 決策，≤ 0.2 的站發 Demand 決策。[已查證] [decision_strategy.py#L218-L251](https://github.com/microsoft/maro/blob/34c2dc9cae/maro/simulator/scenarios/citi_bike/decision_strategy.py#L218-L251)
- 動作：`Action(from_station_idx, to_station_idx, number)`，可選目的站來自 `DecisionEvent.action_scope`，也就是平台自帶的可行集合。[已查證] [common.py#L68-L160](https://github.com/microsoft/maro/blob/34c2dc9cae/maro/simulator/scenarios/citi_bike/common.py#L68-L160)
- 沒有貨車。自行車在站間轉移，耗時從常態分佈抽樣 (toy 設定 mean 20、std 5 tick)。[已查證] [toy.3s_4t/config.yml](https://github.com/microsoft/maro/blob/34c2dc9cae/maro/simulator/scenarios/citi_bike/topologies/toy.3s_4t/config.yml)
- 介面：`env.step(action)` 回傳 `(metrics, decision_event, is_done)`，不是 Gym。[已查證] [hello.py](https://github.com/microsoft/maro/blob/34c2dc9cae/examples/hello_world/citi_bike/hello.py)
- citi_bike 範例只有 `greedy` 與 `online_lp`。[已查證] [examples/citi_bike](https://github.com/microsoft/maro/tree/34c2dc9cae/examples/citi_bike)。RL 範例只有 CIM 與 VM 排程。[已查證] [examples/rl/README.md](https://github.com/microsoft/maro/blob/34c2dc9cae/examples/rl/README.md)
- 值得參考的是 CIM 範例的 adapter 寫法：`AbsEnvSampler` 子類別實作 `_get_global_and_agent_state_impl`、`_translate_to_env_action`、`_get_reward` 三個方法。獎勵用決策後 99 個 tick 的滿足與短缺加權和，靠 `reward_eval_delay` 延後計算，PPO 的 `reward_discount=0.0`。[已查證] [env_sampler.py#L65-L80](https://github.com/microsoft/maro/blob/34c2dc9cae/examples/cim/rl/env_sampler.py#L65-L80)、[ppo.py#L19-L24](https://github.com/microsoft/maro/blob/34c2dc9cae/examples/cim/rl/algorithms/ppo.py#L19-L24)、[rl_component_bundle.py](https://github.com/microsoft/maro/blob/34c2dc9cae/examples/cim/rl/rl_component_bundle.py)
- 多代理：每個港口一個 policy，用 `agent2policy` 對應。[已查證] [rl_component_bundle.py](https://github.com/microsoft/maro/blob/34c2dc9cae/examples/cim/rl/rl_component_bundle.py)

### shamathmika/learning-to-rebalance

- 介面：`gymnasium.Env`，觀測是 `Dict`，動作是 `MultiDiscrete([N_STATIONS, 2*MAX_TRANSFER+1])`。[已查證] [bike_rebalance_env.py#L55-L66](https://github.com/shamathmika/learning-to-rebalance/blob/4c72ec1952/bike_rebalance_env.py#L55-L66)
- 決策間隔：固定 30 分鐘一步，一天 48 步。貨車移動沒有行車時間，只扣距離。不可行的搬運量用 `np.clip` 截斷，沒有遮罩。[已查證] [bike_rebalance_env.py#L89-L119](https://github.com/shamathmika/learning-to-rebalance/blob/4c72ec1952/bike_rebalance_env.py#L89-L119)
- 獎勵：`-lost - distance_penalty*km`。程式碼註解承認一步內的借還被淨額相抵，會低估流失。[已查證] [bike_rebalance_env.py#L103](https://github.com/shamathmika/learning-to-rebalance/blob/4c72ec1952/bike_rebalance_env.py#L103)
- `FlatObservation` wrapper 把 Dict 轉成正規化向量，DQN 另用 `FlatAction` 攤平動作。[已查證] [wrappers.py](https://github.com/shamathmika/learning-to-rebalance/blob/4c72ec1952/wrappers.py)

### Gammelli 系列 (gnn-rl-for-amod、graph-rl-for-network-optimization)

- 狀態：每區目前車數、未來 T 步預估可用車數、未來 T 步需求乘票價，組成 GCN 節點特徵。[已查證] [a2c_gnn.py#L47-L57](https://github.com/DanieleGammelli/gnn-rl-for-amod/blob/6e8ec2353b/src/algos/a2c_gnn.py#L47-L57)
- 動作：actor 輸出 Dirichlet 濃度參數，取樣得到各區期望車輛比例，乘總車數後交給 CPLEX 求最小成本調度流量。[已查證] [a2c_gnn.py#L157](https://github.com/DanieleGammelli/gnn-rl-for-amod/blob/6e8ec2353b/src/algos/a2c_gnn.py#L157)、[main.py#L66-L95](https://github.com/DanieleGammelli/gnn-rl-for-amod/blob/6e8ec2353b/main.py#L66-L95)
- 獎勵：乘客收入減調度成本。[已查證] [main.py#L66-L95](https://github.com/DanieleGammelli/gnn-rl-for-amod/blob/6e8ec2353b/main.py#L66-L95)
- 決策間隔：固定步長。多車：單一集中式代理人輸出整體分佈。[已查證]
- 姊妹 repo 的 issue 質疑狀態用了未來需求，可能資訊外洩。[已查證] [issue #3](https://github.com/DanieleGammelli/graph-rl-for-network-optimization/issues/3)、[issue #4](https://github.com/DanieleGammelli/graph-rl-for-network-optimization/issues/4)。另有 [issue #2](https://github.com/DanieleGammelli/graph-rl-for-network-optimization/issues/2) 回報 `dvr_env.py` 用 `=` 覆蓋了乘客流量。[已查證] issue 內容；是否真的是錯誤 [推論] 可信，我沒逐行驗證。

### 其他

- gym-BSS：觀測是上期需求、目前配置與時間，動作是 `Box` 的各區目標配置，獎勵 `-(lost_pickup + lost_dropoff)`，一集 12 步。[已查證] [env.py#L10-L35](https://github.com/bhatiaabhinav/gym-BSS/blob/436890b8f4/gym_BSS/envs/supriyo_implementation/env.py#L10-L35)、[#L274-L281](https://github.com/bhatiaabhinav/gym-BSS/blob/436890b8f4/gym_BSS/envs/supriyo_implementation/env.py#L274-L281)
- FairMSS 與 FRLMR：每類站共用一張 Q 表，狀態是每站兩個整數，動作是增減 5 台為一檔、範圍 ±30，`available_actions` 只列可行動作，等於用建構方式做遮罩。沒有貨車，自行車直接傳送。[已查證] [FairMSS training.py#L76-L139](https://github.com/mcederle99/FairMSS/blob/f654df980b/training.py#L76-L139)、[FRLMR av_actions.py](https://github.com/lorypota/FRLMR-public/blob/56190d32cb/common/av_actions.py)、[FRLMR cmdp/environment.py#L86-L120](https://github.com/lorypota/FRLMR-public/blob/56190d32cb/cmdp/environment.py#L86-L120)
- ESBDQN：dm_env 介面，`TimeStep` 每步帶 `discount`，取車與放車兩個代理人各有獎勵與折扣。折扣目前寫死為中間步 1、最後一步 0，旁邊註解 `TODO: Choose discount value`。[已查證] [escooter_simulator.py#L68-L106](https://github.com/DiTo97/odysseus-escooter-dqn/blob/ad2305a6fd/esbdqn/escooter_simulator.py#L68-L106)、[#L145-L163](https://github.com/DiTo97/odysseus-escooter-dqn/blob/ad2305a6fd/esbdqn/escooter_simulator.py#L145-L163)
- SmartFlow：動作是所有 (來源站, 目的站) 配對，每步只搬一台，獎勵依來源過剩與目的缺口塑形，不可行 -10。[已查證] [environment.py#L11-L45](https://github.com/AdityaSreevatsaK/SmartFlow/blob/d1289be544/src/library_based/environment.py#L11-L45)
- iREbikeLANCE：`MultiDiscrete([num_stations, num_stations, 20])`，沒有遮罩。[已查證] [environment.py#L163-L169](https://github.com/betanddontcare/iREbikeLANCE/blob/6a2b72a788/backend/environment.py#L163-L169)
- Mobike：多台車用 `t % car_num` 輪流決策，獎勵是可靠度的前後差。[已查證] [final.py#L125-L180](https://github.com/lindsaymorgan/Mobike-Bike-Sharing-System-Dispatch-Optimization-Using-Reinforcement-Learning/blob/6c8a329fae/fake-very-small-test/pytorch_bike_dqn_test_multicar_new_reliab_final.py#L125-L180)

### 決策間隔不固定時各家的做法

| 儲存庫 | 決策時機 | 兩次決策之間的獎勵 | 折扣 | 標記 |
|---|---|---|---|---|
| edos08 v1 | 每個動作結束，時長以 30 秒 tick 計 | 塑形獎勵，結束時扣總失敗 | `gamma ** steps`，但時長錯位一步 | [已查證] |
| edos08 v2 規格 | 每次 `TruckIdle` | `info["step_rewards"]` 逐步給 | 規劃中的 `R = sum gamma^i r_i`、`gamma^tau` | [已查證] 規格與 issue，[未找到] 程式碼 |
| Toronto | 有閒置車的那一分鐘 | 每分鐘獎勵直接加總 | 每次決策常數 0.999 | [已查證] |
| rebike | 每個動作結束，5 分鐘 tick | 逐 tick 加總 | 每次決策常數 0.99 | [已查證] |
| CABRA | 固定 10 分鐘，只問閒置車 | 忙碌期間的缺車數累積到下一次 | 每次轉移常數 0.9 | [已查證]，折扣部分 [推論] |
| MARO CIM | 船到港事件 | 決策後固定 99 tick 窗口、每 tick 衰減 0.97 | PPO 折扣 0 | [已查證] |
| MARO citi_bike | 固定 resolution 的 tick | 平台不定義獎勵 | 無 | [已查證] |
| ESBDQN | 模擬器每步 | 模擬器給 | dm_env 每步 `discount`，目前寫死 | [已查證] |
| learning-to-rebalance、Gammelli、gym-BSS、SmartFlow | 固定步長 | 每步 | 常數 | [已查證] |

SB3 的 PPO 在 GAE 裡用的是純量 `self.gamma`。[已查證] [buffers.py#L433-L434](https://github.com/DLR-RM/stable-baselines3/blob/95a40163c7/stable_baselines3/common/buffers.py#L433-L434)。所以用 SB3 時，`gamma ** dt` 沒有內建開關，要嘛接受每次決策常數折扣，要嘛自己改 rollout buffer。[推論]

### 多車處理

| 做法 | 儲存庫 | 標記 |
|---|---|---|
| 單一貨車 | edos08 v1、rebike、learning-to-rebalance | [已查證] |
| 共用一個 policy，依序問每台閒置車，後問者看得到前者的決定 | Toronto、CABRA | [已查證] |
| 輪流決策 `t % car_num` | Mobike | [已查證] |
| 每個代理人一個 policy | MARO CIM (每港一個)、ESBDQN (取車與放車)、FairMSS (每類站一張 Q 表) | [已查證] |
| 集中式輸出全域配置，再交給最佳化求解 | Gammelli 系列、gym-BSS | [已查證] |
| 分區各自獨立 | Toronto 的 2 車分區版本 | [已查證] README |

## E3 訓練設定

| 儲存庫 | 演算法 | 網路 | lr | batch 或 rollout | gamma | 步數 | 種子 | 評估方式 | 基準 | 標記 |
|---|---|---|---|---|---|---|---|---|---|---|
| edos08 | 自寫 Double DQN，SGD，Smooth L1，梯度裁切 10 | 3 層 GATv2 加注意力池化，另一支 MLP 處理貨車向量 | 1e-4 | batch 64，buffer 1e5 | 0.95 | 140 集，每集 56 個 3 小時時段 | 預設 42，每集 `seed+episode` | `validate.py`，論文平均 10 個一週集 | 論文：靜態調度；v2：DoNothing、StaticTSP、GreedyDeficit | [已查證] [train.py#L58-L84](https://github.com/edos08/BSS-DynamicRebalancing-RL/blob/790a3e052c/src/bss_rebalancing/rl_training/src/rl_training/train.py#L58-L84)、[dqn.py](https://github.com/edos08/BSS-DynamicRebalancing-RL/blob/790a3e052c/src/bss_rebalancing/rl_training/src/rl_training/networks/dqn.py)、[baselines.md](https://github.com/edos08/BSS-DynamicRebalancing-RL/blob/790a3e052c/docs/sim-v2/reports/baselines.md) |
| Toronto | DQN、PPO、A2C、QR-DQN、MaskablePPO、Rainbow 式 DQN | MLP [256, 256] | DQN 1e-4 | DQN batch 256、buffer 200k、learning_starts 20k；PPO n_steps 2048、batch 256、ent 0.01 | 0.999 | 1M 次決策 | 每種演算法 3 個 | 51 天連續重播，訓練與驗證都沒看過 | 無貨車、固定接駁、DQN 加前瞻規劃 | [已查證] [train.py#L32-L86](https://github.com/zhangchi9/toronto_bike_share_rl/blob/14887d77cd/rl/train.py#L32-L86)、[report.md#L436-L475](https://github.com/zhangchi9/toronto_bike_share_rl/blob/14887d77cd/docs/report.md#L436-L475) |
| rebike | MaskablePPO | MLP [256, 256] | 3e-4 線性降到 10% | 8 env 乘 256 步，batch 512，10 epochs | 0.99 | 2M | 1 個 (seed 0) | 10 月 30 個保留日，所有策略面對同一批騎乘者，成對比較 | 不調度、預設與調參後的門檻策略 | [已查證] [default.yaml](https://github.com/DeveloperAmrit/rebike/blob/4e38406f25/configs/default.yaml)、[README.md](https://github.com/DeveloperAmrit/rebike/blob/4e38406f25/README.md) |
| CABRA | 自寫 PPO，兩層 | 共用 512-512 tanh 加 BatchNorm，policy 128-64 | 節點層 0.003，區層 3e-6 | n_steps 2048，batch 128，10 epochs，ent 0.05，clip 0.2 | 0.9 | `training_steps: 800` | 10 個 (10 到 19)，評估種子 1000 | 每 10 次迭代評估，保留最佳 | random、oracle、constrained、模擬退火 | [已查證] [設定檔 L166-L212](https://github.com/AlessandroStaffolani/cabra-paper/blob/b2c1f85738/config/training/new-york/cabra/1_7322afb5-7cf5-4a0e-b5ae-2452d08ef7f0.yaml#L166-L212)、[L365-L394](https://github.com/AlessandroStaffolani/cabra-paper/blob/b2c1f85738/config/training/new-york/cabra/1_7322afb5-7cf5-4a0e-b5ae-2452d08ef7f0.yaml#L365-L394)、[baseline 目錄](https://github.com/AlessandroStaffolani/cabra-paper/tree/b2c1f85738/cabra/environment/agent/baseline) |
| learning-to-rebalance | SB3 PPO、DQN、表格 Q | MLP [256, 256] | 3e-4 | 8 env 乘 512 步，batch 256，10 epochs | 0.99 | 1M 或 3M | PPO 3 個，DQN 與 Q 5 個 | 保留測試日 | 不調度、greedy | [已查證] [train_ppo.py#L66-L82](https://github.com/shamathmika/learning-to-rebalance/blob/4c72ec1952/train_ppo.py#L66-L82)、[README.md](https://github.com/shamathmika/learning-to-rebalance/blob/4c72ec1952/README.md) |
| MARO CIM | DQN、AC、PPO、離散 MADDPG | 例如 [256, 128, 64] | 依演算法 | PPO grad_iters 10，DQN batch 32 | PPO 0，獎勵另有 0.97 時間衰減 | 30 集 | 未在範例設定 | 每 5 集評估 | 無內建 | [已查證] [config.py](https://github.com/microsoft/maro/blob/34c2dc9cae/examples/cim/rl/config.py)、[cim.yml](https://github.com/microsoft/maro/blob/34c2dc9cae/examples/rl/cim.yml) |
| gnn-rl-for-amod | A2C | GCN 1 層加 MLP 32-32 | Adam 1e-3 | 每集更新一次 | 0.97 | 16k 集，每集 60 步 | 預設 10 | 測試模式 | 論文另比 MPC | [已查證] [a2c_gnn.py#L29](https://github.com/DanieleGammelli/gnn-rl-for-amod/blob/6e8ec2353b/src/algos/a2c_gnn.py#L29)、[#L207-L208](https://github.com/DanieleGammelli/gnn-rl-for-amod/blob/6e8ec2353b/src/algos/a2c_gnn.py#L207-L208)、[README.md](https://github.com/DanieleGammelli/gnn-rl-for-amod/blob/6e8ec2353b/README.md) |
| ESBDQN | Rainbow (3 步回報、51 atoms) | DQN Zoo 網路 | 0.00025/4 | batch 32，replay 5.2e3 | dm_env 給 | 48 次迭代 | 預設 1 | 每次迭代評估 | 見論文 | [已查證] [train.py#L97-L121](https://github.com/DiTo97/odysseus-escooter-dqn/blob/ad2305a6fd/esbdqn/train.py#L97-L121) |
| SmartFlow | SB3 DQN | MLP [128, 128] | 1e-4 | batch 32，buffer 50k | 0.9 | 1M | 論文說 3 個 | 一個代表日 | 論文未報告實驗基準 | [已查證] [train.py#L104-L113](https://github.com/AdityaSreevatsaK/SmartFlow/blob/d1289be544/src/library_based/train.py#L104-L113)、[constants.py#L16-L18](https://github.com/AdityaSreevatsaK/SmartFlow/blob/d1289be544/src/library_based/constants.py#L16-L18) |
| iREbikeLANCE | SB3 PPO | 預設 | 3e-4 | n_steps 2048，batch 64 | 0.99 | 介面設定 | 未找到 | 前端比較 | 「baseline model」 | [已查證] [training.py#L296-L306](https://github.com/betanddontcare/iREbikeLANCE/blob/6a2b72a788/backend/training.py#L296-L306) |
| FairMSS | 表格 Q-learning | 無 | 0.01 | 無 | 0.9 | 依設定 | 10 個 (100 到 109) | 帕雷托圖 | 不同 beta | [已查證] [training.sh](https://github.com/mcederle99/FairMSS/blob/f654df980b/training.sh)、[FRLMR agent.py](https://github.com/lorypota/FRLMR-public/blob/56190d32cb/common/agent.py) |
| Mobike | 自寫 DQN | 自寫 MLP | 1e-3 | batch 32，memory 2000 | 0.99 | 腳本內 | 未找到 | 腳本內 | DP 解 | [已查證] [final.py#L17-L22](https://github.com/lindsaymorgan/Mobike-Bike-Sharing-System-Dispatch-Optimization-Using-Reinforcement-Learning/blob/6c8a329fae/fake-very-small-test/pytorch_bike_dqn_test_multicar_new_reliab_final.py#L17-L22) |

論文有設定但沒公開程式碼的對照：Liang 等 DQN 用 3M steps、lr 2.5e-4、buffer 10,000、gamma 0.99、batch 256、MLP 1024 與 512，100 天訓練、50 天測試，種子數未報告。[已查證] [arXiv 2402.03589](https://arxiv.org/html/2402.03589v1)。arXiv 2105.13284 用 RLlib PPO，gamma 0.99、minibatch 128、36 個 actor、30 epochs，評估平均 10 個種子。[已查證] [arXiv 2105.13284](https://arxiv.org/pdf/2105.13284)

結果數字摘錄，都是作者自報：

- Toronto 3 種子平均，DQN 收益 $257,204，MaskablePPO $234,847 (p=0.42)，PPO $213,972 (p=0.28)，Rainbow 式 $122,870 (p=0.02)。協調式 2 車 DQN 只有 $72,040，比 1 車差。[已查證] [report.md#L445-L452](https://github.com/zhangchi9/toronto_bike_share_rl/blob/14887d77cd/docs/report.md#L445-L452)、[README.md](https://github.com/zhangchi9/toronto_bike_share_rl/blob/14887d77cd/README.md)
- rebike 保留日平均 return：不調度 -413.8、調參門檻 -304.0、PPO v4 -291.5、同設定去掉遮罩 -305.7。[已查證] [README.md](https://github.com/DeveloperAmrit/rebike/blob/4e38406f25/README.md)
- edos08 v2 基準：dockless 情境 DoNothing 服務率 78.1%，最佳啟發式 80.4%。一台車的改善空間只有約 2 個百分點。[已查證] [baselines.md](https://github.com/edos08/BSS-DynamicRebalancing-RL/blob/790a3e052c/docs/sim-v2/reports/baselines.md)

## E4 程式品質訊號

測試數是我在稀疏 checkout 裡數到的 `def test_` 個數，是下限。

| 儲存庫 | 星數 | 最後 commit | 測試與 CI | 可重現性 | 已知問題 | 標記 |
|---|---|---|---|---|---|---|
| edos08 | 2 | 2026-11-26 | 231 個測試，有 GitHub Actions CI | 中。資料自動下載，CLI 完整，但論文表格寫軟更新 τ=0.005，程式碼的 `soft_update` 參數沒被使用，實際是每 8 個時段硬複製。 | issue #164 (半馬可夫折扣錯位、截斷當終止)、#180 (GPU 續訓失敗)，共 31 個 open issue | [已查證] [train.py#L70](https://github.com/edos08/BSS-DynamicRebalancing-RL/blob/790a3e052c/src/bss_rebalancing/rl_training/src/rl_training/train.py#L70)、[dqn_agent.py#L185](https://github.com/edos08/BSS-DynamicRebalancing-RL/blob/790a3e052c/src/bss_rebalancing/rl_training/src/rl_training/agents/dqn_agent.py#L185)、[train.py#L536-L537](https://github.com/edos08/BSS-DynamicRebalancing-RL/blob/790a3e052c/src/bss_rebalancing/rl_training/src/rl_training/train.py#L536-L537)、[ci.yml](https://github.com/edos08/BSS-DynamicRebalancing-RL/blob/790a3e052c/.github/workflows/ci.yml) |
| Toronto | 0 | 2026-11-18 | 89 個測試，無 CI | 中高。有 3 種子、統計檢定、模型存檔。作者自己指出驗證分數和測試分數相關性只有 0.25。 | 無 issue | [已查證] [report.md#L475](https://github.com/zhangchi9/toronto_bike_share_rl/blob/14887d77cd/docs/report.md#L475) |
| rebike | 0 | 2026-10-26 | 10 個環境測試 (守恆、遮罩、影子獎勵、共用隨機數)，無 CI | 中。模型與結果 CSV 都進 git，但只有 1 個種子，README 待辦寫著 extra seeds。 | 無 issue | [已查證] [README.md#L180](https://github.com/DeveloperAmrit/rebike/blob/4e38406f25/README.md#L180) |
| CABRA | 3 | 2025-02-08 | 6 個測試，無 CI | 中低。10 個種子的設定檔都在，但需要 Redis、MongoDB 和另一個資料 repo。 | 0 個 open issue | [已查證] [README.md](https://github.com/AlessandroStaffolani/cabra-paper/blob/b2c1f85738/README.md) |
| MARO | 923 | 2023-10-30，2025 年封存 | 119 個測試，多個 CI workflow | 平台本身高，但 citi_bike 沒有 RL 範例可重現 | 已封存，不會再修 | [已查證] GitHub search API 回傳 `archived=true` |
| learning-to-rebalance | 0 | 2026-11-30 | 4 個測試 | 中。README 說 Q-learning 重跑數字相同，DQN 與 PPO 接近但不相同。 | 無 | [已查證] [README.md#L127](https://github.com/shamathmika/learning-to-rebalance/blob/4c72ec1952/README.md#L127) |
| gnn-rl-for-amod | 84 | 2021-04-28 | 無 | 低到中。需要 CPLEX 商用求解器。 | 0 issue；姊妹 repo 有資訊外洩質疑與 `dvr_env.py` 錯誤回報 | [已查證] |
| SmartFlow | 0 | 2026-11-18 | 6 個測試，有 CI | 中 | 無 | [已查證] |
| ESBDQN | 未找到 | 2022-06-02 | 無 | 低。資料放在 MEGA 連結，Austin 資料要申請。 | 未找到 | [已查證] README，星數 [未找到] |
| gym-BSS | 2 | 2018-05-15 | 只有 `test.py` | 低。沒有 README。 | 1 個 open issue | [已查證] |
| FairMSS、FRLMR | 1、0 | 2026-03、2026-07 | 無 | 中。訓練腳本列出全部種子與參數，Q 表可重算。 | 無 | [已查證] |
| iREbikeLANCE | 2 | 2026-10-25 | 15 個測試 | 低。README 宣稱基準成功率 5.56%，這個基準太弱，比較意義有限。 | 無 | [已查證] 數字，評價 [推論] |
| Mobike | 5 | 2021-05-23 | 無 | 低。同一實驗有多份複製腳本，沒有執行說明。 | 無 | [已查證] |

## E5 給團隊的實務教訓

### 值得照抄的做法

1. **模擬器不認識 RL，RL 是外掛客戶端。** edos08 v2 的第一條目標就是這個，控制器只透過 `submit`、`run(until=...)`、`observe`、`forecast` 互動。[已查證] [SPEC.md#L13-L25](https://github.com/edos08/BSS-DynamicRebalancing-RL/blob/790a3e052c/docs/sim-v2/SPEC.md#L13-L25)、[SPEC.md 5.5 節](https://github.com/edos08/BSS-DynamicRebalancing-RL/blob/790a3e052c/docs/sim-v2/SPEC.md#L173-L188)。Toronto 的 `RebalanceEnv` 和 MARO 的 `AbsEnvSampler` 也是同一種分層。[已查證] 你們目前的設計方向和這三家一致。

2. **adapter 的 `step` 一路模擬到下一台貨車閒置才回傳。** Toronto 的 `_advance` 是最短的參考實作，約 12 行。[已查證] [wrapper.py#L212-L224](https://github.com/zhangchi9/toronto_bike_share_rl/blob/14887d77cd/rl/wrapper.py#L212-L224)。edos08 的 `run_episode` 用通知型別決定何時交還控制，也能直接套到 RL。[已查證] [base.py#L47-L80](https://github.com/edos08/BSS-DynamicRebalancing-RL/blob/790a3e052c/src/bss_rebalancing/policies/src/bss_policies/base.py#L47-L74)

3. **`info` 帶上這一步經過的秒數與逐段獎勵。** edos08 規劃的 `info` 有 `steps`、`elapsed_s`、`step_rewards`，讓學習端自己算 `R = sum gamma^i r_i` 與 `gamma^tau`。[已查證] [issue #165](https://github.com/edos08/BSS-DynamicRebalancing-RL/issues/165)。dm_env 的 `TimeStep.discount` 也是逐步給折扣的現成介面。[已查證] [escooter_simulator.py#L95-L101](https://github.com/DiTo97/odysseus-escooter-dqn/blob/ad2305a6fd/esbdqn/escooter_simulator.py#L95-L101)

4. **用 `action_masks()` 加 MaskablePPO，而且要攤平成 `Discrete`。** sb3-contrib 透過 `env_method("action_masks")` 取遮罩。[已查證] [utils.py#L5-L17](https://github.com/Stable-Baselines-Team/stable-baselines3-contrib/blob/a8af636820/sb3_contrib/common/maskable/utils.py#L5-L17)。`MultiDiscrete` 的遮罩是每個維度各自一個分佈，無法表達「這一站不能搬這個量」這種聯合限制。[已查證] [distributions.py#L165-L215](https://github.com/Stable-Baselines-Team/stable-baselines3-contrib/blob/a8af636820/sb3_contrib/common/maskable/distributions.py#L165-L215)。rebike 因此用 `Discrete(N*K)`。[已查證]。3 站乘幾檔搬運量時，攤平後的動作數很小，直接可用。[推論]

5. **減去無貨車影子模擬的獎勵，加上共用隨機數。** rebike 在 reset 時先抽好整天的騎乘者，同一天跑兩次，一次有貨車一次沒有。驗證標準差從約 80 降到約 35，而且只有這個改動讓 PPO 超過門檻策略。[已查證] [README.md#L30](https://github.com/DeveloperAmrit/rebike/blob/4e38406f25/README.md#L30)、[README.md#L161](https://github.com/DeveloperAmrit/rebike/blob/4e38406f25/README.md#L161)。Toronto 也用相同做法。[已查證] 影子結果和策略無關，所以最優策略不變。[推論] 這要求影子模擬真的不受代理人影響，例如共用同一個隨機數流。

6. **多台車時，用一個共享 policy 依序問閒置車，後問的車看得到前面的決定。** Toronto 與 CABRA 都這樣做。[已查證]。edos08 的 GreedyDeficit 另外加「同一區不派兩台車」的佔用規則。[已查證] [SPEC.md#L649-L651](https://github.com/edos08/BSS-DynamicRebalancing-RL/blob/790a3e052c/docs/sim-v2/SPEC.md#L649-L651)。在你們的 adapter 裡，這可以寫成遮罩。[推論]

7. **先量改善空間，再訓練 RL。** rebike 一開始用 30 站，不調度就有 95% 到 97% 服務率，沒有東西可學，後來改成 60 站並調整初始狀態。[已查證] [README.md#L51](https://github.com/DeveloperAmrit/rebike/blob/4e38406f25/README.md#L51)。edos08 的一台車只把服務率從 78.1% 推到 80.4%。[已查證]。3 站小環境要先確認「不調度」和「簡單門檻」之間有明顯差距。[推論]

8. **評估：保留日、成對比較、至少 3 個種子。** learning-to-rebalance 的 README 直接寫結果隨種子變動很大，要比平均。[已查證] [README.md#L100](https://github.com/shamathmika/learning-to-rebalance/blob/4c72ec1952/README.md#L100)。Toronto 用 3 種子加 p 值。[已查證]

9. **`reset(seed)` 要是純函數，並寫測試。** edos08 規格要求先跑種子 A、再跑別的、再跑 A，比對事件日誌逐位元組相同。[已查證] [SPEC.md#L551-L557](https://github.com/edos08/BSS-DynamicRebalancing-RL/blob/790a3e052c/docs/sim-v2/SPEC.md#L551-L557)

10. **站數變多時，可考慮雙層：RL 給目標分佈，最佳化器排路線。** Gammelli 系列這樣處理大規模車隊。[已查證]。60 到 80 站多台車時，這是「直接選站」之外的備案。[推論]

### 陷阱

1. **半馬可夫折扣的時長錯位。** 存進 buffer 的時長必須是「這個動作」的時長，不是進入狀態的那個動作。edos08 就踩到。[已查證] [replay_buffer.py#L66](https://github.com/edos08/BSS-DynamicRebalancing-RL/blob/790a3e052c/src/bss_rebalancing/rl_training/src/rl_training/memory/replay_buffer.py#L66)、[issue #164](https://github.com/edos08/BSS-DynamicRebalancing-RL/issues/164)。寫一個單元測試：給定已知 τ 與獎勵序列，檢查目標值。[推論]

2. **時間截斷被當成終止。** 一天結束是時間限制，不是真的終止。SB3 會在 `info["TimeLimit.truncated"]` 為真時用 `terminal_observation` 補回 bootstrap 值。[已查證] [on_policy_algorithm.py#L239-L245](https://github.com/DLR-RM/stable-baselines3/blob/95a40163c7/stable_baselines3/common/on_policy_algorithm.py#L239-L245)。edos08 的 `step` 回傳順序不符合 Gymnasium，第四個值又是時段結束，直接丟給 SB3 會被誤讀。[已查證] 你們若把一天當成一集且一天後真的重置，`terminated=True` 是合理的。若想學跨日策略，應回 `truncated=True`。[推論]

3. **常數 `gamma` 遇上長短不一的決策間隔。** Toronto 與 rebike 都用每次決策固定折扣，任務越長，每分鐘的實際折扣越輕。[推論]。這會讓長任務在價值估計上被偏好。兩家都沒有對這點做消融。[未找到]

4. **觀測裡藏著未來資訊。** edos08 提供 `CRITIC_MODE="oracle"` 讀取模擬器未來事件，預設改為 `poisson` 抽樣預測。[已查證] [fully_dynamic_env.py#L108-L114](https://github.com/edos08/BSS-DynamicRebalancing-RL/blob/790a3e052c/src/bss_rebalancing/gymnasium_env/src/gymnasium_env/envs/fully_dynamic_env.py#L108-L114)。Gammelli 的姊妹 repo 被質疑狀態含未來需求。[已查證] issue #3、#4。你們的 adapter 只能讀模擬器公開的觀測，不要讀事件佇列。[推論]

5. **設定檔與程式碼不一致。** edos08 的 `soft_update=True` 和 `tau=0.005` 寫在設定裡，但更新那行被註解掉，實際是每 24 模擬小時硬複製。[已查證]。論文寫軟更新，重現時會對不上。[推論]

6. **用懲罰取代遮罩。** edos08 無效動作 -1、CABRA -100、SmartFlow -10。[已查證]。rebike 的消融顯示拿掉遮罩少 14 return。[已查證]，但這只有一個種子。Toronto 的遮罩沒讓 PPO 超過 DQN。[已查證]。遮罩是便宜的改善，不是保證勝出。[推論]

7. **把貨車當成瞬移，或把一步內的借還淨額相抵。** learning-to-rebalance 的貨車沒有行車時間，作者自己註明淨額相抵會低估流失。[已查證] [bike_rebalance_env.py#L103](https://github.com/shamathmika/learning-to-rebalance/blob/4c72ec1952/bike_rebalance_env.py#L103)。MARO citi_bike 也沒有貨車。[已查證]。你們的事件驅動模擬器本來就避開這點。

8. **驗證分數不可靠。** Toronto 18 次訓練的驗證與測試分數 Spearman 只有 0.25。[已查證]。選 checkpoint 時要用多個驗證日，並在報告裡分開驗證日與測試日。

9. **多車聯合策略比較難學。** Toronto 的協調式 2 車 DQN 比 1 車差很多，作者推測是同樣訓練預算下聯合問題更難，也缺少分車的功勞分配。[已查證] [README.md](https://github.com/zhangchi9/toronto_bike_share_rl/blob/14887d77cd/README.md)。從 1 車的權重開始訓練是他們列出的下一步。[已查證]

10. **MARO 不適合當你們的基礎。** 已封存，citi_bike 沒有貨車也沒有 RL 範例。[已查證]。它的 adapter 分層與延遲獎勵寫法可以參考。[推論]

### 建議的最小起步 [推論]

1. 寫 `TruckEnvAdapter(gymnasium.Env)`：`reset(seed)` 呼叫模擬器 reset，`step(a)` 送指令後跑到下一次 TruckIdle，回傳 `terminated`、`truncated`、`info={"elapsed_s", "step_rewards", "truck_id"}`，另加 `action_masks()`。參考 Toronto `wrapper.py` 的長度，應該在 150 行內。
2. 3 站 1 車：動作攤平成 `Discrete(3 * K)`，K 是搬運檔位加「不搬」。先跑 DoNothing 與門檻策略，確認改善空間。
3. 演算法：SB3 DQN 與 sb3-contrib MaskablePPO，各 3 個種子，`net_arch=[256, 256]`，PPO `lr=3e-4`、`n_steps=2048`、`batch=256`。這組數值在 Toronto、rebike、learning-to-rebalance 都出現。
4. 獎勵：先用「流失數差額相對影子模擬」，影子用同一個隨機種子。
5. 折扣：先用常數 `gamma`。另寫一個小型自訂 DQN 目標 `R + gamma**(elapsed_s/unit) * max Q(s')`，加上 edos08 #164 描述的單元測試，比較兩者。
6. 擴到 60 到 80 站多車時，用共享 policy 依序問閒置車，並在遮罩中排除已被其他車佔用的站。

## 儲存庫總表

| 名稱 | 連結 | 相關論文 | 框架 | 環境介面 | 狀態 | 動作 | 獎勵 | 決策時機 | 多代理 | 訓練設定 | 最後活動 | 可重現？ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| BSS-DynamicRebalancing-RL | [edos08](https://github.com/edos08/BSS-DynamicRebalancing-RL/blob/790a3e052c/README.md) | [arXiv 2605.14501](https://arxiv.org/abs/2605.14501) | 自寫 PyTorch 加 PyG | 自寫 Gymnasium，回傳順序非標準；v2 改成獨立模擬器加 adapter | 格子圖 (貨車、critic、eligibility、車數) 加貨車向量 | Discrete(8) 移動與搬運，無遮罩 | 手調塑形加結束時扣總失敗 | 每動作，30 秒 tick；v2 規劃每 TruckIdle | 單車；v2 支援多車 | Double DQN，lr 1e-4，batch 64，γ 0.95，140 集 | 2026-11-26 | 中，有 CI 與 231 測試，論文與程式碼有出入 |
| toronto_bike_share_rl | [zhangchi9](https://github.com/zhangchi9/toronto_bike_share_rl/blob/14887d77cd/README.md) | 無，附 report.md | SB3、sb3-contrib | Gymnasium wrapper 包底層模擬器 | 各區狀態、需求預測、時間、所有車 | Discrete 區到區任務，有遮罩 | 每分鐘金額減無車基準 | 有車閒置的那一分鐘 | 共享 policy 依序問 | 6 種演算法，1M 決策，γ 0.999，3 種子 | 2026-11-18 | 中高 |
| rebike | [DeveloperAmrit](https://github.com/DeveloperAmrit/rebike/blob/4e38406f25/README.md) | 無，附 2 頁報告 | sb3-contrib MaskablePPO | Gymnasium 加 `action_masks` | 6N+3 向量 | Discrete(N*K) 站乘目標填充率 | 相對影子日的流失、公里、滿樁差額 | 每動作，5 分鐘 tick | 單車 | 2M steps，8 env，n_steps 256，batch 512，γ 0.99 | 2026-10-26 | 中，1 種子 |
| cabra-paper | [AlessandroStaffolani](https://github.com/AlessandroStaffolani/cabra-paper/blob/b2c1f85738/README.md) | IEEE T-ITS 2025，DOI 10.1109/TITS.2025.3535915 | 自寫 PyTorch PPO | 自寫包裝器 | 區、節點、貨車特徵、時間 | 兩層：區，再選節點乘搬運量，有遮罩 | 負缺車加成本，無效 -100 | 固定 10 分鐘，只問閒置車 | 共享 policy 依序問，最多 40 車 | n_steps 2048，batch 128，γ 0.9，10 種子 | 2025-02-08 | 中低，需 Redis、MongoDB |
| maro | [microsoft](https://github.com/microsoft/maro/tree/34c2dc9cae/maro/simulator/scenarios/citi_bike) | MARO 文件 [citi_bike](https://maro.readthedocs.io/en/v0.1/scenarios/citi_bike.html) | 自帶 `maro.rl` | `env.step` 回傳 `(metrics, decision_event, is_done)` | snapshot 查詢 | `Action(from, to, number)` 加 action_scope | 情境不定義 | 固定 resolution，依水位觸發 | CIM 範例每港一 policy | citi_bike 無 RL 範例 | 2023-10-30，已封存 | 平台高，RL 範例不適用 |
| learning-to-rebalance | [shamathmika](https://github.com/shamathmika/learning-to-rebalance/blob/4c72ec1952/README.md) | 無 | SB3 | Gymnasium Dict 觀測 | 各站車數、貨車位置與載量、時間、平日旗標 | MultiDiscrete(站, 搬運量)，截斷不遮罩 | -lost - 0.1*km | 固定 30 分鐘，貨車瞬移 | 單車 | PPO 1M 到 3M，γ 0.99，3 到 5 種子 | 2026-11-30 | 中 |
| gnn-rl-for-amod | [DanieleGammelli](https://github.com/DanieleGammelli/gnn-rl-for-amod/blob/6e8ec2353b/README.md) | [arXiv 2104.11434](https://arxiv.org/abs/2104.11434) | 自寫 PyTorch 加 PyG 加 CPLEX | 自寫 | 區域圖：車數、預估可用、未來需求 | Dirichlet 期望分佈，LP 轉流量 | 收入減調度成本 | 固定步長 | 集中式 | A2C，Adam 1e-3，γ 0.97，16k 集 | 2021-04-28 | 低到中，需 CPLEX |
| graph-rl-for-network-optimization | [DanieleGammelli](https://github.com/DanieleGammelli/graph-rl-for-network-optimization/blob/1d8b94d86a/README.md) | [ICML 2023](https://proceedings.mlr.press/v202/gammelli23a.html) | 同上 | 自寫 | 同上 | 同上 | 同上 | 固定步長 | 集中式 | 30k 集，每集 20 步，γ 0.97 | 2023-01-26 | 低到中，有外洩質疑 |
| graph-rl-for-eamod | [StanfordASL](https://github.com/StanfordASL/graph-rl-for-eamod/blob/569df00edb/README.md) | [arXiv 2311.05780](https://arxiv.org/abs/2311.05780) | PyTorch SAC 加 Gurobi | 自寫 | 未讀 | 期望分佈 | 未讀 | 未讀 | 集中式 | 未讀 | 2024-06-22 | 未評估 |
| gym-BSS | [bhatiaabhinav](https://github.com/bhatiaabhinav/gym-BSS/blob/436890b8f4/gym_BSS/envs/supriyo_implementation/env.py) | 推測為作者的資源受限 DRL 論文 [推論] | 無 | 舊 Gym | 需求、配置、時間 | Box 各區目標配置 | -(取車流失 + 還車流失) | 固定 12 步 | 集中式 | 無 | 2018-05-15 | 低 |
| DDPG-With-EnvBSS | [upupsheep](https://github.com/upupsheep/DDPG-With-EnvBSS/blob/ccc0511e37/ddpg_func_optlayer.py) | 無 | PyTorch 加 cvxpy | gym-BSS | 同上 | 投影到可行集合 | 同上 | 同上 | 集中式 | 腳本內 | 2021-01-30 | 低 |
| FairMSS | [mcederle99](https://github.com/mcederle99/FairMSS/blob/f654df980b/README.md) | [arXiv 2403.15780](https://arxiv.org/pdf/2403.15780v2) | NumPy | 自寫 | 每站兩個整數 | 增減 5 台一檔，只列可行動作 | 失敗、成本、公平性加權 | 固定時段 | 每類站一張 Q 表 | Q-learning，lr 0.01，γ 0.9，10 種子 | 2026-03-23 | 中 |
| FRLMR-public | [lorypota](https://github.com/lorypota/FRLMR-public/blob/56190d32cb/README.md) | 延伸 FairMSS | NumPy | 自寫 | 同上 | 同上 | 加拉格朗日懲罰 | 早晚時段 | 同上 | 同上 | 2026-07-19 | 中 |
| odysseus-escooter-dqn | [DiTo97](https://github.com/DiTo97/odysseus-escooter-dqn/blob/ad2305a6fd/README.md) | [CEUR Vol-2963](https://ceur-ws.org/Vol-2963/paper16.pdf) | JAX、DQN Zoo | dm_env | 模擬器給 | 取車與放車兩組離散動作 | 兩組獎勵 | 模擬器每步 | 兩個代理人 | Rainbow，lr 6.25e-5，batch 32 | 2022-06-02 | 低 |
| ev-simulator | [manluow](https://github.com/manluow/ev-simulator/blob/e6eb3c41be/README.md) | [arXiv 2211.06136](https://ar5iv.labs.arxiv.org/html/2211.06136) | 無 RL 碼 | 自寫模擬器 | 無 | 無 | 無 | 離散時間 | 論文為多代理 | 未公開 | 2022-09-10 | RL 部分不可重現 |
| SmartFlow | [AdityaSreevatsaK](https://github.com/AdityaSreevatsaK/SmartFlow/blob/d1289be544/src/library_based/train.py) | [arXiv 2601.00868](https://arxiv.org/pdf/2601.00868) | SB3 | Gymnasium | 各站車數加小時 | Discrete (來源, 目的) 搬一台 | 塑形，不可行 -10 | 每動作一步 | 單代理 | DQN 1M，lr 1e-4，γ 0.9 | 2026-11-18 | 中 |
| iREbikeLANCE | [betanddontcare](https://github.com/betanddontcare/iREbikeLANCE/blob/6a2b72a788/README.md) | 無 | SB3 | Gym 相容 | 車數、容量、時間、天氣、預測 | MultiDiscrete(來源, 目的, 數量)，無遮罩 | 可自訂權重 | 每步 | 單代理 | PPO 預設參數 | 2026-10-25 | 低 |
| Mobike dispatch | [lindsaymorgan](https://github.com/lindsaymorgan/Mobike-Bike-Sharing-System-Dispatch-Optimization-Using-Reinforcement-Learning/blob/6c8a329fae/fake-very-small-test/pytorch_bike_dqn_test_multicar_new_reliab_final.py) | 無 | 自寫 PyTorch | 自寫 | 各區車數、車位置與載量 | 下一區乘搬運量 | 可靠度前後差 | 每時段每車一次 | 輪流 | DQN，lr 1e-3，γ 0.99 | 2021-05-23 | 低 |
| reinforcement_learning_project | [ianxxiao](https://github.com/ianxxiao/reinforcement_learning_project/blob/07847232ef/README.md) | [arXiv 1810.04058](https://arxiv.org/pdf/1810.04058) | 自寫 | 自寫 | 單站庫存 | 搬運量 | 庫存目標加搬運成本 | 每小時 | 單站 | README 未列 | 2019-07-08 | 低 |
| UserIncentivization | [MattScho](https://github.com/MattScho/ReinforcementLearning_UserIncentivizationForBikeshareRebalancing/blob/497ca1383b/Bikeshare-RL/experiments/global_model_environment_test_suite.py) | 碩士論文 | stable_baselines PPO2 | 舊 Gym | 系統矩陣 | 使用者誘因 | 未細讀 | 每步 | 單代理 | 預設參數 | 2021-05-15 | 低 |
| BRP-Reinforcement-Learning | [rqhu1995](https://github.com/rqhu1995/BRP-Reinforcement-Learning/blob/19a12b6ea4/README.md) | 改寫 VRP-RL | TensorFlow [推論] | 自寫 | 未細讀 | 路徑序列 | 未細讀 | 靜態 | 單車 | 未細讀 | 2024-10-29 | 低 |
| ECE1724 | [talvi1](https://github.com/talvi1/ECE1724/blob/df5756cd55/Project/bike_share_env.py) | 課程 | SB3 | 舊 Gym | Dict：需求、已滿足、供給、預算 | Box 各區增減 | 多滿足的需求 | 每步 | 集中式 | A2C lr 7e-4 | 2022-12-16 | 低 |

## 附錄：方法與限制

- 讀過的 commit：edos08 `790a3e052c`、Toronto `14887d77cd`、rebike `4e38406f25`、CABRA `b2c1f85738`、MARO `34c2dc9cae`、learning-to-rebalance `4c72ec1952`、gnn-rl-for-amod `6e8ec2353b`、SB3 `95a40163c7`、sb3-contrib `a8af636820`。其他 repo 的 SHA 都在連結裡。
- 我只 checkout 文字與程式碼檔，最多 800 個，所以測試數是下限。
- 論文細節來自 arXiv HTML 頁面。2406.00868 與 2402.03589v2 的頁面在附錄前被截斷，超參數可能在附錄裡。[未找到]
- 結果數字都是作者自報，我沒有重跑。
- ESBDQN 與 ev-simulator 的 GitHub 中繼資料查不到，可能改名或轉私有，但 clone 仍成功。[已查證] clone 成功，原因 [未找到]
