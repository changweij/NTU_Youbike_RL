"""fast.c 的 Python 介面。從 greedy_v4 改成連續五天、24 小時。需求只來自 demand_24h。"""
from __future__ import annotations

import ctypes as C
import heapq
import os
import platform
import subprocess
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from pathlib import Path

import numpy as np

from demand_24h import generate as G
from sim import ntu
from sim.world import World

HERE = Path(__file__).resolve().parent
NS, NP, NBIN, NGRID, CAPMAX = 79, 158, 96, 289, 101
STU = np.dtype([("t", "f8"), ("o", "i2"), ("d", "i2")], align=True)
MAXLOG = 200_000
THREADS = os.cpu_count() or 2


class CWorld(C.Structure):
    _fields_ = [("D", C.c_double * NP * NP), ("G", C.c_double * NS * NP), ("drive", C.c_double * NS * NS), ("cap", C.c_int * NS),
                ("stop", C.c_int * NS), ("nstop", C.c_int), ("stops", C.c_int * NS), ("start", C.c_int), ("truck_cap", C.c_int),
                ("speed", C.c_double), ("fix", C.c_double), ("per", C.c_double), ("ret", C.c_short * NS * NS * NP),
                ("ord", C.c_short * NS * NP * NS), ("lb", C.c_double * NS * NP * NS)]


STATS = ("nb", "fb", "cb", "nr", "fr", "cr")


class CStats(C.Structure):
    _fields_ = [(k, C.c_double * NBIN * NS) for k in STATS] + [("ok", C.c_double * NBIN), ("days", C.c_double)]


THETA = ("hl", "kE", "kF", "a0", "a1", "a2", "b", "mid", "tau0", "d2", "t2", "resv", "thr", "wait", "stick", "m2", "fe", "fs", "m3", "pn")
FL = (.8, 1., 1.25)


class CTheta(C.Structure):
    _fields_ = [(k, C.c_double) for k in THETA]


class CVal(C.Structure):
    _fields_ = [("E", C.c_float * CAPMAX * NGRID * NS), ("F", C.c_float * CAPMAX * NGRID * NS)]


class CPolicy(C.Structure):
    _fields_ = [("th", CTheta), ("val", C.POINTER(CVal) * 3), ("up", C.c_double * NBIN * NS), ("dn", C.c_double * NBIN * NS),
                ("cum", C.c_double * (NBIN + 1)), ("aj", C.c_double * NBIN * 2)]


@lru_cache(None)
def lib():
    so = HERE / f"libfast-{platform.system()}-{platform.machine()}.bin"
    src = [HERE / "fast.c", HERE / "policy.h"]
    if not so.exists() or so.stat().st_mtime < max(p.stat().st_mtime for p in src):
        tmp = f"{so}.{os.getpid()}"
        subprocess.run(["cc", "-O3", "-march=native", "-ffp-contract=off", "-shared", "-fPIC", "-o", tmp, str(src[0]), "-lm"], check=True)
        os.replace(tmp, so)
    L = C.CDLL(str(so))
    L.build_val.argtypes = [C.c_void_p] * 5 + [C.c_double, C.c_double, C.c_void_p]
    L.ideal.restype = C.c_double
    for k, n in enumerate((C.sizeof(CWorld), STU.itemsize, C.sizeof(CStats), C.sizeof(CTheta), C.sizeof(CVal), C.sizeof(CPolicy))):
        assert L.sz(k) == n, (k, L.sz(k), n)
    return L


def drive_to(cfg, node):
    """每個節點沿單行道開到 node 的最短公尺數。"""
    into = [[] for _ in cfg.nodes]
    for e in cfg.edges:
        if "road" in e.tags:
            into[e.v].append((e.u, e.length_m))
            if not e.oneway:
                into[e.u].append((e.v, e.length_m))
    best, q = [1e18] * len(into), [(0.0, node)]
    best[node] = 0.0
    while q:
        d, n = heapq.heappop(q)
        if d > best[n]:
            continue
        for m, x in into[n]:
            if d + x < best[m]:
                best[m] = d + x
                heapq.heappush(q, (d + x, m))
    return best


@lru_cache(None)
def cworld():
    cfg = ntu.config()
    w, st, c = World(cfg, []), cfg.stations, CWorld()
    pts = [s.xy for s in st] + [s.exit_xy for s in st]
    np.ctypeslib.as_array(c.D)[:] = [[w.dist(p, q) for q in pts] for p in pts]
    np.ctypeslib.as_array(c.G)[:] = [w._geo.meters(p) for p in pts]
    stops = [s for s in range(NS) if st[s].node is not None]
    dr = np.ctypeslib.as_array(c.drive)
    dr[:] = 1e18
    for b in stops:
        d = drive_to(cfg, st[b].node)
        for a in stops:
            dr[a, b] = d[st[a].node]
    for s in range(NS):
        c.cap[s], c.stop[s] = st[s].capacity, s in stops
    c.nstop = len(stops)
    c.stops[:len(stops)] = stops
    c.start = next(s for s in stops if st[s].node == cfg.vehicles[0].node)
    v = cfg.vehicle_types[0]
    c.truck_cap, c.speed, c.fix, c.per = v.capacity, v.speed_mps, v.load_fixed_s, v.load_per_bike_s
    lib().prep(C.byref(c))
    return c


def encode(monday, seed):
    t, o, d, b0 = G.week(monday, seed)
    a = np.zeros(len(t), STU)
    a["t"], a["o"], a["d"] = t, np.where(o == NS, NS + d, o), np.where(d == NS, NS + o, d)
    return a, b0


def ptr(a, t):
    return a.ctypes.data_as(C.POINTER(t))


def episode(e, policy=None, stats=None, log=False, nv=4, world=None):
    stu, b0 = e
    out, bend, nl = np.zeros(6), np.zeros(NS, np.int32), C.c_int()
    lg = np.zeros((MAXLOG, 5)) if log else None
    lib().episode(C.byref(world or cworld()), stu.ctypes.data_as(C.c_void_p), len(stu), ptr(b0, C.c_int), nv, C.byref(policy) if policy is not None else None,
                  C.byref(stats) if stats is not None else None, ptr(out, C.c_double), ptr(bend, C.c_int), ptr(lg, C.c_double) if log else None, MAXLOG, C.byref(nl))
    if out[4]:
        raise RuntimeError("AllDocksFull")
    r = dict(cost=out[0], moved=out[1], km=out[2] / 1000, decisions=out[3], misses=out[5], students=len(stu), bikes=bend)
    if log:
        r["log"] = lg[:nl.value]
    return r


def ideal(e):
    return lib().ideal(C.byref(cworld()), e[0].ctypes.data_as(C.c_void_p), len(e[0]))


def pmap(f, xs):
    cworld()
    with ThreadPoolExecutor(THREADS) as ex:
        return list(ex.map(f, xs))

