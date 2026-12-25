# 台大 YouBike 調度

台大校園 79 個 YouBike 站，用 4 台貨車搬車，目標是讓所有學生的總通勤時間最短。這個 repo 有模擬環境、需求模型和四種調度策略。

## 找東西

| 我想找 | 資料夾 | 測試週省下的通勤時間 |
|---|---|---|
| 模擬環境 | [`sim/`](sim/) | |
| 最新需求模型 | [`demand_24h/`](demand_24h/) | |
| Naive greedy | [`greedy_naive/`](greedy_naive/) | 6.2% |
| Greedy | [`greedy_24h/`](greedy_24h/) | 15.2% |
| PPO（從零開始） | [`rl/v5/`](rl/v5/)，權重 `runs/2026-12-23/S.npz` | 13.6% |
| Greedy + PPO（先模仿 greedy） | [`rl/v5/`](rl/v5/)，權重 `runs/2026-12-23/M2.npz` | 15.2% |
| 四種策略的做法、公式、完整成績 | [`results/`](results/) | |

省下的時間是和「貨車完全不動」比較。測試週是 2025 年 5/12 和 5/19 起的兩個上班週，共 388,509 人。

其他資料夾：[`docs/`](docs/) 是環境的設計規格，`examples/` 是一天的範例需求，`raw/` 和 `tools/` 用來重建路網資料。

## 安裝

需要 Python 3.10 以上、numpy，以及 C 編譯器（指令 `cc`）。策略的模擬器是 C 程式，第一次執行時會自動編譯。

```bash
git clone https://github.com/changweij/NTU_Youbike_RL.git
cd NTU_Youbike_RL
pip install numpy
```

macOS 用 `xcode-select --install` 安裝編譯器。Windows 請用 WSL。目前只在 Linux 上從乾淨的 clone 測過。

## 執行

都在 repo 根目錄執行。以下用驗證週（4/28 和 5/5 起的兩週）。

```bash
# naive greedy
python3 -m greedy_naive.evaluate val

# greedy、PPO（S）、greedy + PPO（M2）一起比
python3 -m rl.v5.final_test val out.json \
  greedy=greedy_24h/policy_final.npz \
  S=rl/v5/runs/2026-12-23/S.npz \
  M2=rl/v5/runs/2026-12-23/M2.npz
```

每行的三個數字依序是「每站永遠有車有位／這個策略／不調度」的總通勤小時。

測試週只在策略定案後使用。調整或挑選版本時請用 `val`，不要用 `test`。

## 檢查

```bash
python3 -m sim.tests.test_world
python3 -m sim.tests.test_ntu
python3 -m rl.v5.tests.test_v5
```

## 不在 repo 裡的檔案

- YouBike 原始票證和快照。
- 需求模型的來源 `YouBike_24h/`（454 MB）。`demand_24h/trips.npz` 是整理好的結果，跑策略只需要它。
- 每位學生的借還紀錄（4 個檔，每個約 94 MB）和調度紀錄。

## 資料授權

路網資料 © OpenStreetMap contributors，採 ODbL 授權。
