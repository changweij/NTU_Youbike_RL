# 台大 79 站：調度車站間車程與距離矩陣

這份資料是站對站的調度車車程，以及騎乘、步行距離。RL 的動作層、觀測、基準策略可以直接查表，不必自己算路徑。資料由 OpenStreetMap 路網算出，產生程式之後會一起放上來。

## 檔案

```
ntu_distances/
  network/                          全部 79 站
    station_distances.npz           所有矩陣（程式請讀這個）
    stations_snap.csv               站點清單：sno、站名、scope、經緯度、調度車停靠節點與距離
    van_time_min_service.csv        速限時間（分鐘，含站名，方便看）
    van_time_min_service_1000.csv   校正後時間，平日 10:00（分鐘）
    van_time_min_service_1730.csv   校正後時間，平日 17:30（分鐘）
    report.json                     參數與統計
  network_main_campus/              主校區內部實驗，52 站（見最後一節）
```

## 站點順序

列＝出發站，欄＝抵達站。調度車的矩陣**不對稱**，因為有單行道。

站點順序和 `sim/data/ntu_network.json` 的 `stations` 完全相同，也就是 `stations.csv` 的順序。npz 裡的 `sno` 可以拿來核對。

## `network/station_distances.npz`

| 鍵 | 單位 | 內容 |
|---|---|---|
| `van_time_s_service` | 秒 | 調度車路線的速限時間（沒有紅綠燈、塞車） |
| `van_time_s_service_campus`、`van_time_s_service_offcampus` | 秒 | 同一條路線拆成校內、校外兩段，兩段相加等於上一列 |
| `van_dist_m_service` | m | 路線長度 |
| `bike_dist_m` | m | 騎乘最短距離 |
| `walk_dist_m` | m | 步行最短距離 |
| `straight_m` | m | 直線距離 |
| `sno` | 字串 | 站點編號，形狀 [79] |
| `van_*_drive*` | | 對照組：只走公共汽車道路、不進校園。一般用不到 |

矩陣形狀都是 [79, 79]，對角線是 0。

## 用校正後時間當實際車程

速限時間會低估實際車程，所以要乘上倍率：

**校正後時間 ＝ 校內段 × 1.5 ＋ 校外段 × 2.79（平日 10:00）或 × 3.44（平日 17:30）**

```python
import numpy as np

z = np.load("ntu_distances/network/station_distances.npz")
campus = z["van_time_s_service_campus"]       # 秒，[79, 79]
outside = z["van_time_s_service_offcampus"]
t_1000 = 1.5 * campus + 2.79 * outside        # 平日 10:00 的車程（秒）
t_1730 = 1.5 * campus + 3.44 * outside        # 平日 17:30 的車程（秒）
sno = z["sno"]                                # 和 sim/data/ntu_network.json 的 stations 同順序
```

- **2.79、3.44 的來源：** 用 7 組站對的 Google Maps 平日「通常需要 X–Y 分鐘」擬合（取上下限的幾何平均）。換算成平均車速，10:00 約 17 km/h，17:30 約 14 km/h。
- **其他時段：** 沒有資料，可以先用 2.79 代表離峰、3.44 代表尖峰。
- **校內 ×1.5：** 暫定值，換算約 13 km/h，沒有實測。
- **需要隨機車程時：** 可以把校正後時間乘上平均 1 的對數常態雜訊，σ≈0.35。這個值是從 Google 區間的寬度估的。
- **不在矩陣裡：** 裝卸時間，以及從停靠點走到站點的時間。

## 路網假設

- **路網：** 汽車道路、服務道路、校園道路，假設調度車有入校許可。排除公車專用道和禁止汽車通行的路。
- **校門：** 主校區（基隆路以西）只能從 4 個校門進出：辛亥路二段／復興南路口、基隆路三段／長興街口、欒樹道（基隆路四段 144 巷）、新生南路三段正門。其他穿過校區邊界的車道一律不能走。基隆路以東（長興宿舍區、癌醫一帶）和水源校區不限制。
- **選路：** 用 10:00 的校正後時間選最快路線，17:30 也走同一條。
- **速度：** 用 OSM 的速限，沒有標的依道路等級：primary／secondary 50、tertiary 40、residential 30、service 20 km/h；校內道路最多 20 km/h（台大校內速限）。
- **停靠：** 調度車停在離站點最近的路網節點，再走過去。主校區內的站一律停在校內最近的節點，不停在圍牆外。距離在 `stations_snap.csv` 的 `service_snap_m`，中位數 22 m、最遠 90 m。
- **資料：** OpenStreetMap（Geofabrik 2026-12-09 台灣快照）、OSMnx 2.1.2。

## 主校區內部實驗（`network_main_campus/`）

這是「調度車只在主校區裡活動、不開上校外道路」的實驗資料。

- **站點：52 站**，就是位置在主校區範圍內的所有站，scope 都是 `gongguan_campus`（這類共 53 站，只少了基隆路以東的男八舍東側）。捷運站、校外周邊站、水源校區不包含。
- **鍵名：** 和上面相同，只有 `_service`。另外多一個 `station_index`，表示這一站是 79 站裡的第幾列（從 0 起算）。
- **車程：** 全部走校內道路，所以**校正後時間 ＝ `van_time_s_service` × 1.5，任何時段都一樣**。`van_time_min_service_calibrated.csv` 就是這個值，中位數 3.4 分鐘，最長 7.3 分鐘。
- **其他距離：** `bike_dist_m`、`walk_dist_m`、`straight_m` 是從 79 站的矩陣取出這 52 站。

```python
m = np.load("ntu_distances/network_main_campus/station_distances.npz")
idx = m["station_index"]               # 對應 79 站的列號
t = 1.5 * m["van_time_s_service"]      # 秒，[52, 52]
```

## 已知限制（未確認）

- 校內 ×1.5 沒有實測。
- 校門和校內道路是依 OSM 標記判斷的，沒有實地確認 3.5 噸貨車能不能開。
- 車庫位置未定，所以沒有車庫到各站的時間。
- 和 `sim/` 的路網不同：`sim/` 用 2026-11-23 的 Overpass 資料和自己的規則；這份資料加了校門限制和校正倍率。兩者的車程不會完全一樣。

## 授權

路網資料 © OpenStreetMap contributors，採 ODbL 1.0 授權（https://www.openstreetmap.org/copyright）。
