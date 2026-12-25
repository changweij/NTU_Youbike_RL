"""讓 actor 先模仿 greedy。python3 -m rl.v5.imitate <greedy.npz> <輸出.npz> [--fixed]

第 1 輪由 greedy 開車。之後每輪由學生自己開車，greedy 在旁邊標答案（DAgger），這樣學生走到 greedy 沒走過的狀態時也知道該怎麼做。
只用訓練週。--fixed：用固定名單，不重抽。
"""
import sys
import tempfile

from greedy_24h import train as T

from .ppo import *


def drive(eps, teacher, actor):
    """actor=None 時老師開車。回傳每一步的觀測、遮罩和老師的答案。"""
    env, out = VecEnv(len(eps)), []
    x, g, m = env.reset(eps)
    while env.live:
        t = env.teach(teacher, m)
        out.append((x, g, m, t))
        env.step(t if actor is None else policy(actor, x, g, m)[0])
        x, g, m = env.obs()
    return [np.concatenate(q) for q in zip(*out)]


def main(greedy, out, fixed=False, rounds=5, weeks=4, epochs=(6, 3, 3, 3, 4), lr=2e-3):
    teacher, rng = T.make(*T.load(greedy)), np.random.default_rng(5)
    F = VecEnv(1).F
    p = N.init(F, NF_GL, NSTOP, Config.hidden, NQ, 1, .01)
    opt, n, parts = N.Adam(p), 0, []
    tmp = tempfile.TemporaryDirectory(dir=Path(out).parent)     # 觀測放硬碟，記憶體才夠
    ve = val_episodes()
    v0 = base_costs(ve)
    for r in range(rounds):
        ws = rng.permutation(len(D.TRAIN))[:weeks]
        new = drive([D.episode(D.TRAIN[i], None if fixed else int(rng.integers(2 ** 40)) + 2 ** 20) for i in ws], teacher, p if r else None)
        for k, q in enumerate(new):
            np.save(f"{tmp.name}/{r}_{k}.npy", q)
        same = 0 if r == 0 else (policy(p, *new[:3])[0] == new[3]).mean()
        size = [len(np.load(f"{tmp.name}/{i}_3.npy")) for i in range(r + 1)]
        parts, n = [[np.load(f"{tmp.name}/{i}_{k}.npy", mmap_mode="r") for k in range(4)] for i in range(r + 1)], sum(size)
        del new
        off = np.cumsum([0] + size)
        for e in range(epochs[r]):
            f = lr * (1 - .9 * (sum(epochs[:r]) + e) / sum(epochs))
            for b in np.array_split(rng.permutation(n), n // 1024):
                b = np.sort(b)
                x, g, m, t = (np.concatenate([parts[i][k][b[(b >= off[i]) & (b < off[i + 1])] - off[i]] for i in range(r + 1)]) for k in range(4))
                q, d = Q.actor_grads(p, x, g, m, t, np.zeros(len(b)), np.zeros(len(b)), -1., 0.)
                opt.step(p, d, f, 1.)
        print(f"第 {r + 1} 輪 {n:,} 步  學這輪之前和 greedy 選同一動作 {same:.1%}  交叉熵 {q['loss']:.3f}  VAL {saving(rollout(VecEnv(len(ve)), ve, p)[2], v0):.2f}", flush=True)
        np.savez(out, **p)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], "--fixed" in sys.argv)
