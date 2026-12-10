"""觀測層：用世界的事件紀錄，產生跟真實開放資料同格式的假資料。

- 快照：每 every_s 秒記一次每站柱上的車數與空位（真實存檔約每 10 分鐘一筆）。範圍外不在快照裡。
- 票證：每筆租借的借車整點、借車站名、還車整點、還車站名、騎乘秒數（真實資料時間只到整點）。
  範圍外那一端的站名是「範圍外」。
"""
from __future__ import annotations

from .world import OUTSIDE

OUTSIDE_NAME = "範圍外"


def snapshots(world, every_s=600):
    """回傳 [(時刻, 站名, 可借車數, 可還空位), ...]，時刻從 t0 起每 every_s 秒一筆，到最後一個事件為止。"""
    cfg = world.cfg
    bikes = list(cfg.bikes0)
    changes = [e for e in world.log if "bikes" in e]
    end = world.log[-1]["t"] if world.log else cfg.t0
    rows, k, t = [], 0, cfg.t0
    while t <= end:
        while k < len(changes) and changes[k]["t"] <= t:
            bikes[changes[k]["station"]] = changes[k]["bikes"]
            k += 1
        for s, st in enumerate(cfg.stations):
            rows.append((t, st.name, bikes[s], st.capacity - bikes[s]))
        t += every_s
    return rows


def tickets(world):
    """回傳 [(借車整點, 借車站名, 還車整點, 還車站名, 騎乘秒數), ...]，按借車時刻排序。"""
    names = [st.name for st in world.cfg.stations]

    def name(s):
        return OUTSIDE_NAME if s == OUTSIDE else names[s]
    rows = []
    for stu in sorted(world.students, key=lambda s: (s.borrow_t is None, s.borrow_t)):
        if stu.borrow_t is None or stu.return_t is None:
            continue
        rows.append((int(stu.borrow_t // 3600) * 3600, name(stu.borrow_station),
                     int(stu.return_t // 3600) * 3600, name(stu.return_station),
                     round(stu.return_t - stu.borrow_t)))
    return rows


def totals(world):
    """每位學生的事實加總。成本怎麼加權由外面決定。"""
    ss = world.students
    return {
        "students": len(ss),
        "done": sum(s.state == "done" for s in ss),
        "rode": sum(s.borrow_t is not None for s in ss),
        "walked_m": sum(s.walked_m for s in ss),
        "waited_s": sum(s.waited_s for s in ss),
        "ridden_m": sum(s.ridden_m for s in ss),
        "vehicle_m": sum(v.meters for v in world.vehicles),
        "bikes_moved": sum(v.moved for v in world.vehicles),
        "bikes_in": world.bikes_in,
        "bikes_out": world.bikes_out,
    }
