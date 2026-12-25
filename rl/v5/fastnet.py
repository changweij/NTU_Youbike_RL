"""net.c 的 Python 介面。和 net.py 算同樣的東西，只是快。"""
from __future__ import annotations

import ctypes as C
import os
import platform
import subprocess
from functools import lru_cache
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
KEYS = ("Wx", "Es", "Wg", "b1", "W2", "Wc", "b2", "W3", "b3", "w4", "w5", "b4")


class CNet(C.Structure):
    _fields_ = [(k, C.c_long) for k in "FGSHO"] + [(k, C.c_void_p) for k in KEYS]


@lru_cache(None)
def lib():
    so, src = HERE / f"libnet-{platform.system()}-{platform.machine()}.bin", HERE / "net.c"
    if not so.exists() or so.stat().st_mtime < src.stat().st_mtime:
        tmp = f"{so}.{os.getpid()}"
        subprocess.run(["cc", "-O3", "-march=native", "-ffast-math", "-shared", "-fPIC", "-o", tmp, str(src), "-lm"], check=True)
        os.replace(tmp, so)
    return C.CDLL(str(so))


def cnet(p):
    assert all(p[k].dtype == np.float32 and p[k].flags.c_contiguous for k in KEYS)
    return CNet(p["Wx"].shape[0], p["Wg"].shape[0], p["Es"].shape[0], p["Wx"].shape[1], p["W3"].shape[1], *[p[k].ctypes.data for k in KEYS])


def arr(x, t):
    x = np.ascontiguousarray(x, t)
    return x, x.ctypes.data_as(C.c_void_p)


def forward(p, x, g):
    n = len(x)
    (x, X), (g, G) = arr(x, np.float32), arr(g, np.float32)
    st, gl = np.zeros((n, p["Es"].shape[0], p["W3"].shape[1]), np.float32), np.zeros(n, np.float32)
    lib().net_forward(C.byref(cnet(p)), C.c_long(n), X, G, st.ctypes.data_as(C.c_void_p), gl.ctypes.data_as(C.c_void_p))
    return st, gl


def log_probs(p, x, g, mask, prior=None):
    st, gl = forward(p, x, g)
    z = np.where(mask, np.concatenate([st.reshape(len(x), -1), gl[:, None]], 1) + (0 if prior is None else prior), np.float32(-1e9))
    z -= z.max(1, keepdims=True)
    return z - np.log(np.exp(z).sum(1, keepdims=True))


def value(p, x, g):
    st, gl = forward(p, x, g)
    return st[:, :, 0].mean(1) + gl


def actor_grads(p, x, g, mask, a, old, adv, clip, ent, prior=None):
    q, out = {k: np.zeros_like(p[k]) for k in KEYS}, np.zeros(4)
    (x, X), (g, G), (m, M), (a, A), (old, O), (adv, V) = arr(x, np.float32), arr(g, np.float32), arr(mask, np.uint8), arr(a, np.int64), arr(old, np.float64), arr(adv, np.float64)
    pr = None if prior is None else np.ascontiguousarray(prior, np.float32)
    lib().net_actor(C.byref(cnet(p)), C.byref(cnet(q)), C.c_long(len(a)), X, G, M, None if pr is None else pr.ctypes.data_as(C.c_void_p), A, O, V, C.c_double(clip), C.c_double(ent), out.ctypes.data_as(C.c_void_p))
    return dict(loss=out[0] - ent * out[1], pg_loss=out[0], entropy=out[1], kl=out[2], clipfrac=out[3]), q


def critic_grads(p, x, g, target):
    q, loss = {k: np.zeros_like(p[k]) for k in KEYS}, C.c_double()
    (x, X), (g, G), (t, T) = arr(x, np.float32), arr(g, np.float32), arr(target, np.float64)
    lib().net_critic(C.byref(cnet(p)), C.byref(cnet(q)), C.c_long(len(x)), X, G, T, C.byref(loss))
    return dict(loss=loss.value), q
