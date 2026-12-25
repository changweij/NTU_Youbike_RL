# greedy_24h：連續五天、24 小時的 greedy（2026-12-23）

需求只用 `demand_24h/`。測試週（5/12、5/19，原名單）省 **15.2%** 通勤時間，每人 5.72 分降到 4.85 分。成績表見 [`../results/`](../results/)。

| 步驟 | 驗證週 |
|---|---|
| 第一版公式 | 8.1% |
| 調公式參數 | 9.8% |
| 各站 × 4 時段 | 13.1% |
| 各站 × 24 小時、再調參數 | 13.88% |
| 第二輪精練，加入夜間長期價值 | 14.17% |
| 第三輪精練 | 14.12% |

第二、三輪在另外 40 回合上是 13.74%、13.78%，沒有實質差別，所以定案是兩者平均。這代表這套方法練不動了，不代表沒有更好的 greedy。

- 價值表以 24 小時循環，午夜接到隔天。夜間 22 點到 6 點混入 25% 半衰期約 2 小時的長期價值。
- 官方 `sim/world.py` 重播兩個整週，成本、搬車數、公里、最後車數一致。
- 策略知道各站各時段的平均借還率，看不到當天的學生。

    python3 -m greedy_24h.evaluate val   greedy_24h/policy_final.npz
    python3 -m greedy_24h.evaluate check greedy_24h/policy_final.npz
    python3 -m greedy_24h.pipeline run 1 <資料夾>
    python3 -m greedy_24h.refine <起點.npz> 2 <資料夾>
