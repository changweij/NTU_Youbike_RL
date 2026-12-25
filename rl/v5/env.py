"""env.c 的 Python 介面。可以同時推進好幾個回合，讓網路整批算。

一個回合是連續好幾天、24 小時不中斷。時間到只是「切斷」，世界沒有結束，所以最後一步之後的價值要用 critic 接上。

一步 = 任何一台貨車閒下來時的一次決策。4 台車共用一條時間線，所以這是單一決策者的半馬可夫決策過程（SMDP）：
下一個狀態是「下一次有車要決策」的時刻，可能是另一台車。每段成本變化只屬於一步。

動作 379 個：63 站 × {裝 4、9、14 輛，卸 4、9、14 輛}，加上「等 60 秒」。做不到的動作會被遮掉。
reward = −(這段多花的學生秒數) / 1000，多花 = 實際成本 − 同一批人在每站永遠有車有位時的成本。
扣掉的那一項只跟學生名單有關，和貨車無關，所以不改變哪個策略最好，只減少雜訊。
"""
from __future__ import annotations

import ctypes as C
import os
import platform
import subprocess
from functools import lru_cache
from pathlib import Path

import numpy as np

from greedy_24h import fast as W

from . import demand as D

HERE = Path(__file__).resolve().parent
R_SCALE = 1e-3


@lru_cache(None)
def lib():
    so = HERE / f"libenv-{platform.system()}-{platform.machine()}.bin"
    src = [HERE / "env.c", W.HERE / "fast.c", W.HERE / "policy.h"]
    if not so.exists() or so.stat().st_mtime < max(p.stat().st_mtime for p in src):
        tmp = f"{so}.{os.getpid()}"
        subprocess.run(["cc", "-O3", "-march=native", "-ffp-contract=off", "-shared", "-fPIC", "-o", tmp, str(src[0]), "-lm"], check=True)
        os.replace(tmp, so)
    L = C.CDLL(str(so))
    L.env_size.restype = C.c_size_t
    L.env_time.restype = C.c_double
    assert L.sz(0) == C.sizeof(W.CWorld) and L.sz(1) == W.STU.itemsize
    return L


NF_ST, NF_RATE, NF_GL, NQ = (lib().env_dims(k) for k in range(4))
NSTOP = W.cworld().nstop
NA = NSTOP * NQ + 1


class CAux(C.Structure):
    _fields_ = [("near", C.c_double * W.NS * W.NS), ("rate", C.c_void_p)]


class VecEnv:
    """n 個回合同時跑。reset 給 demand.Episode 串列，step 給每個還沒結束的回合一個動作。"""

    def __init__(self, n, use_rates=True, trucks=4):
        self.trucks = trucks
        self.n, self.use_rates, self.L = n, use_rates, lib()
        self.F = NF_ST + (NF_RATE if use_rates else 0)
        self.size = self.L.env_size()
        self.mem = np.zeros(n * self.size + 64, np.uint8)
        self.ptr = [self.mem.ctypes.data + (-self.mem.ctypes.data) % 64 + i * self.size for i in range(n)]
        self.aux = CAux()
        dist = np.ctypeslib.as_array(W.cworld().D)[:79, :79]
        np.ctypeslib.as_array(self.aux.near)[:] = np.exp(-dist / 200.) * (1 - np.eye(79))
        self.aux.rate = D.rates().ctypes.data if use_rates else None

    def __del__(self):
        for p in getattr(self, "ptr", []):
            self.L.env_free(C.c_void_p(p))

    def reset(self, episodes):
        self.eps = episodes            # 保留參照，C 那邊直接讀這塊記憶體
        self.live = []
        for i, e in enumerate(episodes):
            if self.L.env_reset(C.c_void_p(self.ptr[i]), C.byref(W.cworld()), e.students.ctypes.data_as(C.c_void_p), len(e.students), W.ptr(e.bikes0, C.c_int),
                                C.c_double(e.t0), C.c_double(e.t1), e.wd0, self.trucks):
                self.live.append(i)
        return self.obs()

    def obs(self, ids=None):
        """ids 的觀測，預設是還沒到時間的回合。回合剛到時間時也可以要，拿來算最後的 V。"""
        ids = self.live if ids is None else ids
        k = len(ids)
        x, g = np.zeros((k, NSTOP, self.F), np.float32), np.zeros((k, NF_GL), np.float32)
        m = np.zeros((k, NA), np.uint8)
        for j, i in enumerate(ids):
            self.L.env_obs(C.c_void_p(self.ptr[i]), C.byref(self.aux), x[j].ctypes.data_as(C.c_void_p), g[j].ctypes.data_as(C.c_void_p), m[j].ctypes.data_as(C.c_void_p))
        return x, g, m.view(bool)

    def teach(self, policy, m):
        """每個還在跑的回合，greedy 會選的動作。"""
        return np.array([self.L.env_teacher(C.c_void_p(self.ptr[i]), C.byref(policy), m[j].ctypes.data_as(C.c_void_p)) for j, i in enumerate(self.live)])

    def hind(self, hl, ids=None):
        """critic 專用：照真正的未來、貨車不動，每站會有幾人借不到、還不了。actor 不會拿到。"""
        ids = self.live if ids is None else ids
        x, g = np.zeros((len(ids), NSTOP, 4), np.float32), np.zeros((len(ids), 6), np.float32)
        for j, i in enumerate(ids):
            self.L.env_future(C.c_void_p(self.ptr[i]))
            self.L.env_hind(C.c_void_p(self.ptr[i]), C.c_double(hl), x[j].ctypes.data_as(C.c_void_p), g[j].ctypes.data_as(C.c_void_p))
        return x, g

    def prior(self, policy, m, beta, bonus):
        out = np.zeros((len(self.live), NA), np.float32)
        for j, i in enumerate(self.live):
            self.L.env_prior(C.c_void_p(self.ptr[i]), C.byref(policy), m[j].ctypes.data_as(C.c_void_p), C.c_double(beta), C.c_double(bonus), out[j].ctypes.data_as(C.c_void_p))
        return out

    def times(self):
        return np.array([self.L.env_time(C.c_void_p(self.ptr[i])) for i in self.live])

    def step(self, actions):
        """回傳 (這一步的回合編號, reward, 經過秒數, 是否到時間)，並更新 live。"""
        ids, t0 = list(self.live), self.times()
        r, t, more = np.zeros(len(ids)), np.zeros(len(ids)), np.zeros(len(ids), bool)
        a, b = C.c_double(), C.c_double()
        for j, i in enumerate(ids):
            more[j] = self.L.env_step(C.c_void_p(self.ptr[i]), int(actions[j]), C.byref(a), C.byref(b))
            r[j], t[j] = a.value, b.value
        self.live = [i for i, m in zip(ids, more) if m]
        return np.array(ids), r * R_SCALE, t - t0, ~more

    def finish(self, i):
        """貨車停下，把路上的學生跑完。之後 info 才是完整成本。"""
        self.L.env_finish(C.c_void_p(self.ptr[i]))

    def info(self, i):
        o, b = np.zeros(6), np.zeros(79, np.int32)
        self.L.env_info(C.c_void_p(self.ptr[i]), W.ptr(o, C.c_double), W.ptr(b, C.c_int))
        if o[5]:
            raise RuntimeError("AllDocksFull")
        return dict(cost=o[0], ideal=o[1], moved=o[2], km=o[3] / 1000, decisions=int(o[4]), bikes=b)
