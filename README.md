# NTU YouBike 模擬環境

台大 YouBike 調度的模擬環境，事件驅動、連續時間。它只模擬世界怎麼演化：學生怎麼借還車、貨車怎麼在路網上移動與裝卸。觀測、動作空間和 reward 都不在這裡定義。

## 檔案

| 路徑 | 內容 |
|---|---|
| `sim/world.py` | 世界模擬器 |
| `sim/ntu.py` | 大環境設定：79 站、OSM 路網、4 台貨車、24 小時 |
| `sim/small.py` | 小環境設定：3 站、1 台貨車、固定需求 |
| `sim/demand.py` | 需求 CSV 的格式說明與讀寫 |
| `sim/observe.py` | 觀測層：產生和開放資料同格式的快照與票證 |
| `sim/control.py` | 控制者範例：不調度、簡單規則 |
| `sim/geo.py` | 經緯度和公尺座標互換 |
| `sim/data/` | 大環境的路網、站點與初始車數 |
| `tools/build_ntu.py` | 重建 `sim/data/`，需要 numpy 和 YouBike 原始資料（不在 repo 裡） |
| `raw/` | OSM 原始檔、不介入調度站點名單 |
| `docs/` | 大環境規格、小環境規格 |

## 使用

在 repo 根目錄執行。模擬器只用 Python 標準函式庫。

```python
from sim import control, observe, small
from sim.world import World

w = World(small.config(), small.demand())
control.run(w, control.simple_rule)
print(observe.totals(w))
```

大環境預設沒有需求，要自己提供 CSV，格式見 `sim/demand.py` 開頭：

```python
from sim import control, demand, ntu
from sim.world import World

w = World(ntu.config(), demand.load_csv("你的需求.csv"))
control.run(w, control.simple_rule)
```

## 檢查

```bash
python3 -m sim.tests.test_world
python3 -m sim.tests.test_ntu
```

## 資料授權

路網資料 © OpenStreetMap contributors，採 ODbL 授權。
