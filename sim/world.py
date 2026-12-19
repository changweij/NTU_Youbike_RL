"""事件驅動的 YouBike 世界模擬器。

只模擬世界怎麼演化：學生怎麼借還車、調度車怎麼在路網上移動與裝卸。
不定義觀測、動作空間或 reward。規格見 docs/小環境規格.md。
時間單位是秒，從第 0 天午夜起連續累計（第 1 天 08:00 是 86400 + 28800），不會在 86400 歸零。
距離單位是公尺。

需求是站到站：學生的起點、終點都是站的編號（或 OUTSIDE），位置就是那一站的座標。
範圍外是一個虛擬的站 OUTSIDE，不在 cfg.stations 裡，車和空位都無限。
OUTSIDE 的位置由另一端的站決定，是那一站的 exit_xy（學生騎車進出範圍的位置）。
從範圍外騎進來的學生在 OUTSIDE 借車；騎出範圍的學生在 OUTSIDE 還車。
車數守恆：total_bikes() == 初始站上車數 + 初始貨車載量 + bikes_in - bikes_out。
"""
from __future__ import annotations

import heapq
import math
from dataclasses import dataclass, field

import numpy as np

# 學生怎麼選站（Config.riders）
FASTEST = "fastest"   # 選預估總通勤時間最短的方案（使用者 2026-12-19 決定，預設）
ON_WAY = "on_way"     # 2026-12-19 以前的順路規則，只用來重現舊結果
# 學生的應對類型，只有 ON_WAY 用得到
SEQUENTIAL, WAIT, APP = "sequential", "wait", "app"
# 學生的狀態
WAITING, WALKING, RIDING, DONE = "waiting", "walking", "riding", "done"
# 範圍外的虛擬站，可以出現在學生的借車站、還車站
OUTSIDE = -1

# 同一時刻多件事時的處理順序：先處理還車和貨車完工（車和空位先到位），再處理借車
# （使用者 2026-12-03 決定）
_ORDER = {"arrive_return": 0, "veh_done": 1, "veh_arrive": 2, "appear": 3,
          "arrive_station": 4, "wait_end": 5, "arrive_dest": 6}


class AllDocksFull(RuntimeError):
    """手上有車的學生看 app，範圍內每一站都滿。使用者 2026-12-11 判斷現實中幾乎不會發生，所以直接報錯。"""


@dataclass(frozen=True)
class Edge:
    u: int
    v: int
    length_m: float
    tags: frozenset = frozenset({"road"})
    oneway: bool = False   # True：貨車只能 u→v


@dataclass(frozen=True)
class Station:
    name: str
    xy: tuple
    node: int | None   # 調度車停靠的路網節點；None 是不介入調度站點，貨車不能在這裡裝卸
    capacity: int
    exit_xy: tuple | None = None   # 往來這一站的學生從哪裡進出範圍；None：這一站沒有範圍外進出


@dataclass(frozen=True)
class VehicleType:
    name: str
    capacity: int
    speed_mps: float
    load_fixed_s: float
    load_per_bike_s: float
    tags: frozenset = frozenset({"road"})   # 能走哪些路段


@dataclass(frozen=True)
class VehicleStart:
    vtype: str
    node: int
    load: int = 0


@dataclass(frozen=True)
class StudentSpec:
    t: float
    origin: int    # 站的編號；OUTSIDE：騎車從範圍外進來，出現時已經在騎車
    dest: int      # 站的編號；OUTSIDE：騎出範圍，借到車就騎到離開範圍的位置
    kind: str
    patience_s: float = 0.0


@dataclass(frozen=True)
class Config:
    nodes: tuple            # 節點座標，索引就是節點編號
    edges: tuple            # Edge
    stations: tuple         # Station
    bikes0: tuple           # 每站初始車數
    vehicle_types: tuple    # VehicleType
    vehicles: tuple         # VehicleStart
    t0: float               # 秒，從第 0 天午夜連續累計；多天的模擬 t1 可以超過 86400
    t1: float               # 調度結束；之後只把還在路上的學生處理完
    walk_mps: float = 1.2
    ride_mps: float = 4.0
    detour_factor: float = 1.3     # 直線距離乘這個係數當作實際距離
    detour_limit_m: float = 150.0  # 「順路」最多可以多繞幾公尺，只有 ON_WAY 用得到
    riders: str = FASTEST


@dataclass
class Student:
    spec: StudentSpec
    origin_xy: tuple = None
    dest_xy: tuple = None
    state: str = WALKING
    pos: tuple = None
    behavior: str = None
    tried: set = field(default_factory=set)
    waited_once: bool = False
    wait_since: float = None
    wait_station: int = None
    token: int = 0                 # 讓過期的「等待結束」事件失效
    walked_m: float = 0.0
    waited_s: float = 0.0
    ridden_m: float = 0.0
    borrow_station: int = None     # 站的編號，或 OUTSIDE
    return_station: int = None     # 站的編號，或 OUTSIDE
    borrow_t: float = None
    return_t: float = None
    done_t: float = None


@dataclass
class Vehicle:
    vtype: VehicleType
    node: int
    load: int
    edge: int = None               # 正在走的路段
    job: tuple = None
    busy_until: float = None
    meters: float = 0.0
    moved: int = 0


class _Geo:
    """各站之間的騎車秒數，以及任一點到各站的公尺數。只跟設定有關，複製世界時共用同一份。"""

    def __init__(self, cfg: Config):
        self.k = cfg.detour_factor
        self.x, self.y = np.array([st.xy for st in cfg.stations], dtype=float).reshape(-1, 2).T
        self.capacity = np.array([st.capacity for st in cfg.stations])
        self.ride_s = np.array([self.meters(st.xy) for st in cfg.stations]) / cfg.ride_mps

    def meters(self, p):
        return self.k * np.hypot(self.x - p[0], self.y - p[1])

    def __deepcopy__(self, memo):
        return self


class World:
    def __init__(self, cfg: Config, demand):
        self.cfg = cfg
        self.t = cfg.t0
        self.bikes = list(cfg.bikes0)
        self.waiting = [[] for _ in cfg.stations]
        self.inbound = [0] * len(cfg.stations)   # 正騎去各站還車的人數
        self._geo = _Geo(cfg)
        vtypes = {vt.name: vt for vt in cfg.vehicle_types}
        if any(v.vtype not in vtypes for v in cfg.vehicles):
            raise ValueError("unknown vehicle type")
        self.vehicles = [Vehicle(vtypes[v.vtype], v.node, v.load) for v in cfg.vehicles]
        self.students = [Student(s) for s in sorted(demand, key=lambda s: s.t)]
        self.bikes_in = 0     # 從範圍外騎進來的車
        self.bikes_out = 0    # 騎出範圍的車
        self.adj = [[] for _ in cfg.nodes]     # 從每個節點可以開出去的路段（單行道只在 u）
        for e, ed in enumerate(cfg.edges):
            self.adj[ed.u].append(e)
            if not ed.oneway:
                self.adj[ed.v].append(e)
        self.log = []
        self.pending = set(range(len(self.vehicles)))
        self._q = []
        self._seq = 0
        self._check_config()
        for i, s in enumerate(self.students):
            s.origin_xy = self._place(s.spec.origin, s.spec.dest)
            s.dest_xy = self._place(s.spec.dest, s.spec.origin)
            self._push(s.spec.t, "appear", i)

    # ---------- 外部介面 ----------

    def advance(self):
        """處理事件，直到有調度車需要指令（回傳車的編號），或全部結束（回傳空串列）。"""
        while True:
            ready = self.ready()
            if ready:
                return ready
            if not self._q:
                return []
            self._step()

    def run_until(self, t):
        """前進到時刻 t。需要指令的車留在原地。"""
        while self._q and self._q[0][0] <= t:
            self._step()
        self.t = max(self.t, t)

    def ready(self):
        return sorted(self.pending) if self.t < self.cfg.t1 else []

    @property
    def done(self):
        return not self._q and not self.ready()

    def command(self, i, cmd):
        """cmd 是 ("EDGE", 路段) 、("LOAD", 站, k)、("UNLOAD", 站, k) 或 ("WAIT", 秒數)。"""
        if i not in self.pending:
            raise ValueError(f"vehicle {i} is not waiting for a command")
        if self.t >= self.cfg.t1:
            raise ValueError("dispatch time is over (t >= t1)")
        veh = self.vehicles[i]
        kind = cmd[0]
        if kind == "EDGE":
            e = cmd[1]
            if e not in self.adj[veh.node]:
                raise ValueError(f"edge {e} cannot be taken from node {veh.node} (not touching it, or one-way)")
            ed = self.cfg.edges[e]
            if not (veh.vtype.tags & ed.tags):
                raise ValueError(f"vehicle type {veh.vtype.name} cannot use edge {e}")
            other = ed.v if veh.node == ed.u else ed.u
            dur = ed.length_m / veh.vtype.speed_mps
            veh.edge = e
            veh.meters += ed.length_m
            self._start(i, cmd, dur, "veh_arrive", other)
        elif kind in ("LOAD", "UNLOAD"):
            s, k = cmd[1], cmd[2]
            if not 0 <= s < len(self.cfg.stations):
                raise ValueError(f"station {s} does not exist")
            if self.cfg.stations[s].node is None:
                raise ValueError(f"station {s} has no truck stop")
            if self.cfg.stations[s].node != veh.node:
                raise ValueError(f"vehicle {i} is not at station {s}")
            if not (isinstance(k, int) and k >= 1):
                raise ValueError("k must be a positive integer")
            dur = veh.vtype.load_fixed_s + veh.vtype.load_per_bike_s * k
            self._start(i, cmd, dur, "veh_done", None)
        elif kind == "WAIT":
            if not cmd[1] > 0:
                raise ValueError("wait must be positive")
            self._start(i, cmd, cmd[1], "veh_done", None)
        else:
            raise ValueError(f"unknown command {cmd!r}")

    def stations_at(self, node):
        return [s for s, st in enumerate(self.cfg.stations) if st.node == node]

    def total_bikes(self):
        riding = sum(1 for s in self.students if s.state == RIDING)
        return sum(self.bikes) + riding + sum(v.load for v in self.vehicles)

    def dist(self, a, b):
        return self.cfg.detour_factor * math.hypot(a[0] - b[0], a[1] - b[1])

    def _place(self, s, other):
        """站 s 的座標；s 是 OUTSIDE 時，是另一端 other 的 exit_xy。"""
        return self.cfg.stations[other].exit_xy if s == OUTSIDE else self.cfg.stations[s].xy

    # ---------- 事件迴圈 ----------

    def _push(self, t, kind, a, b=None):
        self._seq += 1
        heapq.heappush(self._q, (t, _ORDER[kind], a, self._seq, kind, b))

    def _step(self):
        t, _, a, _, kind, b = heapq.heappop(self._q)
        self.t = t
        getattr(self, "_on_" + kind)(a, b)

    def _log(self, kind, **kw):
        self.log.append({"t": self.t, "kind": kind, **kw})

    # ---------- 學生 ----------

    def _on_appear(self, i, _):
        stu = self.students[i]
        stu.pos = stu.origin_xy
        stu.behavior = stu.spec.kind
        self._log("appear", student=i)
        if stu.spec.origin != OUTSIDE:
            self._go_next(i)
            return
        stu.state = RIDING
        stu.borrow_station, stu.borrow_t = OUTSIDE, self.t
        self.bikes_in += 1
        self._log("enter", student=i)
        self._ride(i, self._return_or_raise(i))

    def _on_way(self, p, d, s):
        xy = self.cfg.stations[s].xy
        return self.dist(p, xy) + self.dist(xy, d) <= self.dist(p, d) + self.cfg.detour_limit_m

    def _next_station(self, stu, need_bike):
        best = None
        for s, st in enumerate(self.cfg.stations):
            if s in stu.tried or not self._on_way(stu.pos, stu.dest_xy, s):
                continue
            if need_bike and self.bikes[s] == 0:
                continue
            key = (self.dist(stu.pos, st.xy), s)
            if best is None or key < best[0]:
                best = (key, s)
        return None if best is None else best[1]

    def _open_docks(self):
        """可以選來還車的站：空位扣掉正騎去那裡的人還有剩。每一站都不剩時，只看當下的空位。"""
        free = self._geo.capacity - self.bikes
        unclaimed = free > self.inbound
        return unclaimed if unclaimed.any() else free > 0

    def _fastest(self, stu):
        """預估總通勤時間最短的借車站；直接走到終點最快時回傳 None。一樣快時走路優先，再來是編號小的站。

        撲空後重新選時，如果已經花掉的時間加上新方案，不比一開始就直接走快，也回傳 None。
        """
        c, g = self.cfg, self._geo
        to_dest = g.meters(stu.dest_xy)
        if stu.spec.dest == OUTSIDE:
            after = to_dest / c.ride_mps
        else:
            after = np.where(self._open_docks(), g.ride_s + to_dest / c.walk_mps, np.inf).min(axis=1)
        total = np.where(np.array(self.bikes) > 0, g.meters(stu.pos) / c.walk_mps + after, np.inf)
        s = int(total.argmin())
        if total[s] >= self.dist(stu.pos, stu.dest_xy) / c.walk_mps - 1e-9:
            return None
        spent = self.t - stu.spec.t
        if spent > 0 and spent + total[s] >= self.dist(stu.origin_xy, stu.dest_xy) / c.walk_mps:
            return None
        return s

    def _go_next(self, i):
        stu = self.students[i]
        if self.cfg.riders == FASTEST:
            s = self._fastest(stu)
            if s is None:
                self._walk(i, stu.dest_xy, "arrive_dest", None)
            else:
                self._walk(i, self.cfg.stations[s].xy, "arrive_station", s)
            return
        s = None
        if stu.behavior == APP:
            s = self._next_station(stu, need_bike=True)
            if s is None:
                stu.behavior = SEQUENTIAL
        if s is None:
            s = self._next_station(stu, need_bike=False)
        if s is None:
            self._walk(i, stu.dest_xy, "arrive_dest", None)
        else:
            self._walk(i, self.cfg.stations[s].xy, "arrive_station", s)

    def _walk(self, i, target, kind, b):
        stu = self.students[i]
        d = self.dist(stu.pos, target)
        stu.state = WALKING
        stu.walked_m += d
        self._push(self.t + d / self.cfg.walk_mps, kind, i, b)

    def _on_arrive_station(self, i, s):
        stu = self.students[i]
        stu.pos = self.cfg.stations[s].xy
        stu.tried.add(s)
        if self.bikes[s] > 0 and self._borrow(i, s):
            return
        if self.cfg.riders == FASTEST:
            self._log("no_bike", student=i, station=s)
            self._go_next(i)
            return
        if self._choose_return(stu) == s:
            # 就算這站有車，最近的可還站也是這站本身，騎車沒有意義：不等、不再找站，直接走到終點
            #（使用者 2026-12-03 決定）
            self._log("skip_ride", student=i, station=s)
            self._walk(i, stu.dest_xy, "arrive_dest", None)
            return
        if stu.behavior == WAIT and not stu.waited_once:
            stu.waited_once = True
            stu.state = WAITING
            stu.wait_since = self.t
            stu.wait_station = s
            stu.token += 1
            self.waiting[s].append(i)
            self._log("wait", student=i, station=s)
            self._push(self.t + stu.spec.patience_s, "wait_end", i, stu.token)
            return
        if stu.behavior == APP:
            stu.behavior = SEQUENTIAL
        self._log("no_bike", student=i, station=s)
        self._go_next(i)

    def _on_wait_end(self, i, token):
        stu = self.students[i]
        if stu.token != token or stu.state != WAITING:
            return
        s = stu.wait_station
        self.waiting[s].remove(i)
        stu.waited_s += self.t - stu.wait_since
        stu.behavior = SEQUENTIAL
        self._log("give_up_wait", student=i, station=s)
        self._go_next(i)

    def _return_or_raise(self, i):
        r = self._choose_return(self.students[i])
        if r is None:
            raise AllDocksFull(f"t={self.t}: student {i} has a bike but every station is full")
        return r

    def _choose_return(self, stu):
        if stu.spec.dest == OUTSIDE:
            return OUTSIDE
        if self.cfg.riders == FASTEST:
            g = self._geo
            total = np.where(self._open_docks(), g.meters(stu.pos) / self.cfg.ride_mps
                             + g.meters(stu.dest_xy) / self.cfg.walk_mps, np.inf)
            s = int(total.argmin())
            return None if total[s] == np.inf else s
        best = None
        for s, st in enumerate(self.cfg.stations):
            if self.bikes[s] >= st.capacity:
                continue
            key = (self.dist(st.xy, stu.dest_xy), s)
            if best is None or key < best[0]:
                best = (key, s)
        return None if best is None else best[1]

    def _borrow(self, i, s):
        """站 s 有車時借車。選到的還車站就是 s 本身時，騎車沒有意義，不借，直接走到終點。"""
        stu = self.students[i]
        self.bikes[s] -= 1
        r = self._choose_return(stu)
        if r == s:
            self.bikes[s] += 1
            stu.state = WALKING
            self._log("skip_ride", student=i, station=s)
            self._walk(i, stu.dest_xy, "arrive_dest", None)
            return True
        stu.state = RIDING
        stu.borrow_station, stu.borrow_t = s, self.t
        self._log("borrow", student=i, station=s, bikes=self.bikes[s])
        self._ride(i, r)
        return True

    def _ride(self, i, r):
        """從目前位置騎到還車站 r；r 是 OUTSIDE 時騎到終點，離開範圍。"""
        stu = self.students[i]
        target = stu.dest_xy if r == OUTSIDE else self.cfg.stations[r].xy
        d = self.dist(stu.pos, target)
        stu.ridden_m += d
        if r != OUTSIDE:
            self.inbound[r] += 1
        self._push(self.t + d / self.cfg.ride_mps, "arrive_return", i, r)

    def _on_arrive_return(self, i, r):
        stu = self.students[i]
        if r == OUTSIDE:
            self.bikes_out += 1
            stu.return_station, stu.return_t = OUTSIDE, self.t
            self._log("exit", student=i)
            self._on_arrive_dest(i, None)
            return
        self.inbound[r] -= 1
        stu.pos = self.cfg.stations[r].xy
        if self.bikes[r] < self.cfg.stations[r].capacity:
            self.bikes[r] += 1
            stu.return_station, stu.return_t = r, self.t
            self._log("return", student=i, station=r, bikes=self.bikes[r])
            stu.state = WALKING
            self._serve_waiting(r)
            self._walk(i, stu.dest_xy, "arrive_dest", None)
            return
        self._log("full", student=i, station=r)
        self._ride(i, self._return_or_raise(i))   # app 是即時的：當下有空位的站都看得到

    def _serve_waiting(self, s):
        while self.bikes[s] > 0 and self.waiting[s]:
            j = self.waiting[s].pop(0)
            stu = self.students[j]
            stu.waited_s += self.t - stu.wait_since
            stu.token += 1
            self._borrow(j, s)

    def _on_arrive_dest(self, i, _):
        stu = self.students[i]
        stu.pos = stu.dest_xy
        stu.state = DONE
        stu.done_t = self.t
        self._log("done", student=i)

    # ---------- 調度車 ----------

    def _start(self, i, cmd, dur, kind, b):
        veh = self.vehicles[i]
        veh.job = cmd
        veh.busy_until = self.t + dur
        self.pending.discard(i)
        self._log("command", vehicle=i, cmd=cmd)
        self._push(self.t + dur, kind, i, b)

    def _on_veh_arrive(self, i, node):
        veh = self.vehicles[i]
        veh.node, veh.edge, veh.job, veh.busy_until = node, None, None, None
        self._log("veh_arrive", vehicle=i, node=node)
        self.pending.add(i)

    def _on_veh_done(self, i, _):
        veh = self.vehicles[i]
        kind = veh.job[0]
        if kind in ("LOAD", "UNLOAD"):
            s, k = veh.job[1], veh.job[2]
            if kind == "LOAD":
                n = min(k, self.bikes[s], veh.vtype.capacity - veh.load)
                self.bikes[s] -= n
                veh.load += n
            else:
                n = min(k, veh.load, self.cfg.stations[s].capacity - self.bikes[s])
                self.bikes[s] += n
                veh.load -= n
            veh.moved += n
            self._log(kind.lower(), vehicle=i, station=s, n=n, bikes=self.bikes[s])
            if kind == "UNLOAD":
                self._serve_waiting(s)
        veh.job, veh.busy_until = None, None
        self.pending.add(i)

    # ---------- 設定檢查 ----------

    def _check_config(self):
        c = self.cfg
        if not c.t0 <= c.t1:
            raise ValueError("t0 must be <= t1")
        if not (c.walk_mps > 0 and c.ride_mps > 0 and c.detour_factor > 0):
            raise ValueError("speeds and detour_factor must be positive")
        if c.riders not in (FASTEST, ON_WAY):
            raise ValueError(f"unknown riders rule {c.riders!r}")
        names = [vt.name for vt in c.vehicle_types]
        for v in c.vehicles:
            if v.vtype not in names:
                raise ValueError(f"unknown vehicle type {v.vtype}")
            if not 0 <= v.node < len(c.nodes):
                raise ValueError("vehicle start node does not exist")
        for vt in c.vehicle_types:
            if not (vt.speed_mps > 0 and vt.load_fixed_s >= 0 and vt.load_per_bike_s >= 0):
                raise ValueError(f"vehicle type {vt.name} has invalid speed or load time")
        if sum(c.bikes0) + sum(v.load for v in c.vehicles) > sum(st.capacity for st in c.stations):
            raise ValueError("more bikes than docks: some rider could never return")
        if len(c.bikes0) != len(c.stations):
            raise ValueError("bikes0 length must match stations")
        for s, st in enumerate(c.stations):
            if not 0 <= c.bikes0[s] <= st.capacity:
                raise ValueError(f"station {s} initial bikes out of range")
            if st.node is not None and not 0 <= st.node < len(c.nodes):
                raise ValueError(f"station {s} node does not exist")
        for e, ed in enumerate(c.edges):
            if not (0 <= ed.u < len(c.nodes) and 0 <= ed.v < len(c.nodes)):
                raise ValueError(f"edge {e} endpoint does not exist")
            if ed.length_m < 0:
                raise ValueError(f"edge {e} has negative length")
        for v in self.vehicles:
            if not 0 <= v.load <= v.vtype.capacity:
                raise ValueError("vehicle initial load out of range")
        for s in self.students:
            if s.spec.kind not in (SEQUENTIAL, WAIT, APP):
                raise ValueError(f"unknown student kind {s.spec.kind}")
            if not c.t0 <= s.spec.t <= c.t1:
                raise ValueError("student appears outside [t0, t1]")
            if s.spec.patience_s < 0:
                raise ValueError("patience must be >= 0")
            ends = (s.spec.origin, s.spec.dest)
            if not all(isinstance(e, int) and (e == OUTSIDE or 0 <= e < len(c.stations)) for e in ends):
                raise ValueError(f"student origin and dest must be station indices or OUTSIDE, got {ends}")
            if ends == (OUTSIDE, OUTSIDE):
                raise ValueError("a student cannot both come from and go to outside")
            if OUTSIDE in ends and c.stations[max(ends)].exit_xy is None:
                raise ValueError(f"station {max(ends)} has no exit_xy, so nobody can enter or leave through it")
