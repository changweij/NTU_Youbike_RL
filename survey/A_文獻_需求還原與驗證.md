# A 文獻調查：從觀測資料還原學生的真實借還需求，以及如何驗證

調查日期 2026-12-02。只用公開來源，沒有讀使用者電腦上的檔案或專案舊文件。

標記規則如下。
- 〔已查證〕我讀了該來源的方法段或驗證段，內容取自原文。
- 〔已查證・僅摘要〕只拿到摘要或書目頁，沒有讀全文。
- 〔推論〕我根據多篇來源推出的判斷，原文沒有直接這樣寫。
- 〔未找到〕我搜尋過但沒有找到支持的來源。

引文一律少於 15 個英文字，每個來源最多引一句，其餘都是轉述。

---

## 0. 摘要

1. 領域的基準做法把沒被記錄的借車當成設限資料，最常見的是 exposure-corrected Poisson，也就是借車數除以站點非空的分鐘數〔已查證｜[Jian 2016](https://www.informs-sim.org/wsc16papers/054.pdf)、[Freund 2022](https://arxiv.org/pdf/1611.09304)〕。
2. 其他做法有 censored GP 與 quantile NN、EM、反推 queueing 模型、從空站的借還脈衝估計、模擬加 bootstrap〔已查證｜見第 1 節〕。
3. 這些方法多半假設空站時使用者直接流失。在 NTU 這種站距很短的校園，鄰站已吸收的溢出需求會被重複計入〔推論〕。
4. 處理 spatial substitution 的論文較少，用的是 structural logit、EM 加距離門檻、鄰站超額需求的 LP、diffusion-aware GP〔已查證｜見第 2 節〕。
5. 估出的轉移比例差異很大，Paris 約 6%，DC 約 44%。也有論文明說只靠交易資料分不開轉移與流失，需要外部錨點或外生的斷貨變異〔已查證｜[Kabra 2020](https://www.ibisc.univ-evry.fr/~delosme/MASTERIALES/BIKE-SHARE%20SYSTEMS%20-%20ACCESSIBILITY%20AND%20AVAILABILITY%20version%20longue.pdf)、[Mellou & Jaillet](https://www.mit.edu/~jaillet/general/SSRN-id3336416.pdf)、[Wang et al.](https://nagoya.repo.nii.ac.jp/record/2009515/files/ManuscriptSubmission_final.pdf)〕。
6. 偵測貨車調度的方法主要有兩種。一是算「快照存量變化減去旅次推得的變化」的殘差，二是設門檻抓單一快照間隔內的大跳動。跨出研究區的旅次則沒有找到專門處理的論文〔已查證｜第 3 節〕〔未找到〕。
7. RL 調度論文的模擬器幾乎都把已服務的旅次當成 Poisson 需求，借不到車的人直接流失，而且幾乎沒有用真實資料驗證模擬器〔已查證｜第 4 節〕。
8. 驗證主要靠 synthetic ground truth 與對真實資料人為設限。用 held-out 天數比對存量軌跡或空站時長的論文很少〔已查證｜第 5 節〕。
9. 最適合我們資料的組合是三步〔推論〕。先用分鐘快照算 exposure 與調度殘差，再用鄰站斷貨事件識別轉移比例，最後驗證兩件事，一是在與我們同解析度（分鐘快照加整點時間票證）的合成資料上量還原誤差，二是用 held-out 週比對存量軌跡、空站分鐘數與每小時 OD。

---

## 1. A1 設限需求（censored demand）

### 1.1 Exposure-corrected Poisson rate

- 做法如下。每站每時段的借車率等於觀測借車數除以該時段站點非空的分鐘數，還車率則除以非滿的分鐘數〔已查證｜[Jian et al., WSC 2016](https://www.informs-sim.org/wsc16papers/054.pdf)〕〔已查證｜[Freund, Henderson, Shmoys, Operations Research 2022](https://par.nsf.gov/servlets/purl/10398982)〕。
- Jian et al. 用 30 分鐘時段，只修正空站造成的借車設限，滿站造成的還車設限沒有修正。他們再把觀測量乘 1.5，換算到非冬季月份〔已查證｜[Jian 2016](https://www.informs-sim.org/wsc16papers/054.pdf)〕。
- Freund et al. 也用非空、非滿分鐘數當 exposure，並另外以 O'Mahony et al. 和 Parikh & Ukkusuri 的方法補回空站與滿站期間的潛在需求〔已查證｜[Freund arXiv v3](https://arxiv.org/pdf/1611.09304)〕。他們承認 user dissatisfaction function 假設使用者不會看了 app 就避開某站〔已查證｜[Freund arXiv v3](https://arxiv.org/pdf/1611.09304)〕。OR 版寫道 "using only observed rentals and returns is insufficient"〔已查證｜[Freund OR 2022](https://par.nsf.gov/servlets/purl/10398982)〕。
- Datner 的碩士論文把 OD 層級的 30 分鐘需求率，依站點空或滿的時間比例往上調。論文也承認資料分不出「走去鄰站的人」與「本來就要在這站借的人」〔已查證｜[Datner 2016 thesis](https://www.talraviv.sites.tau.ac.il/_files/ugd/f40624_a04aa1131eb24b8fb49ca097f8cf894d.pdf)，期刊版為 [Transportation Science 2019](https://pubsonline.informs.org/stoken/default+domain/IAC-ONLMARK/full/10.1287/trsc.2017.0790)〕。
- Gibbons, Grant, Szechtman 用同一個 exposure 估計量配合 sample average approximation 選起始存量。他們在已知真實 rate 的合成資料上，證明每期 regret 以 O(t^-1/2) 收斂〔已查證｜[WSC 2023](https://www.informs-sim.org/wsc23papers/305.pdf)〕。
- 對我們的意義〔推論〕。分鐘快照可以直接算出每站每小時的非空分鐘數，整點 OD 可以直接算出每小時借車數，所以這個方法不必改造就能當基準。它隱含的假設是空站時需求照原 rate 發生並全部流失。在 NTU，鄰站 B 的觀測量已經含有 A 溢出的人。若 A 也做 exposure 修正，同一批人會被算兩次。Liu & Pelechrinis 也明寫空站需求可能溢到鄰站而造成 double counting〔已查證｜[Liu & Pelechrinis 2021](https://pmc.ncbi.nlm.nih.gov/articles/PMC8211247)〕。

### 1.2 斷貨區間內插（outage interpolation）

- Mellou & Jaillet 用 Capital Bikeshare 2017 年 5 月到 9 月的資料，含 485 站、30 分鐘時段。斷貨期間的流失需求是兩個估計的加權和，一個是該站同時段的平均行為，另一個是斷貨前後幾小時的當日趨勢。權重以 MSE 最小化求得，平均約 75.6%〔已查證｜[Mellou & Jaillet, SSRN WP](https://www.mit.edu/~jaillet/general/SSRN-id3336416.pdf)〕。
- 他們把相隔幾分鐘的斷貨區間合併，夜間低用量時段不估計。斷貨紀錄來自公開的 Capital Bikeshare Tracker〔已查證｜同上〕。
- 驗證方式是 100 次隨機 train/test 切分，比較 out-of-sample MSE。加權法在所有設定都勝過只用平均的方法〔已查證｜同上〕。
- 論文的關鍵句是 "we incorporate an extra dimension, the daily demand trends of each station"〔已查證｜同上〕。

### 1.3 Censored regression：Tobit 式 GP 與 quantile NN

- Gammelli et al. 把 GP 的觀測模型換成 Tobit 式 censored likelihood，用 Expectation Propagation 推論。資料是 Copenhagen 的 Donkey Republic，32 個 hub 合成 3 個 super-hub，以日為單位。只要當天任何時刻 super-hub 內沒有車，該日就標為 censored〔已查證｜[Gammelli et al., arXiv 2020](https://arxiv.org/pdf/2001.07402)〕。
- 他們的驗證設計是先把歷史資料當真實需求，再人為把被標記的日子壓低到原值的 (1−c)，c 從 0 到 1。原文寫 "we assume that the given historical data represents true demand"〔已查證｜同上〕。c = 1 時 censored GP 的 RMSE 為 9.28，不考慮設限的 GP 為 14.03〔已查證｜同上〕。
- Hüttel et al. 用 Multi-Output Censored Quantile Regression NN，同樣在 Donkey Republic 資料上人為設限，指標是 interval coverage percentage 與 mean interval length〔已查證｜[Hüttel et al., IEEE T-ITS 2022](https://arxiv.org/pdf/2104.01214)〕。
- Rodrigues 的 diffusion-aware censored GP 把未滿足需求 max(f−u, 0) 沿圖上的轉移矩陣擴散到相似的站，並加一個 sink 節點代表放棄的人。這是唯一把溢出明確放進 censored likelihood 的方法。它需要供給量 u，不能只靠 censor 標記〔已查證｜[Rodrigues, arXiv 2025](https://arxiv.org/pdf/2501.12354)〕。在 NYC 4 個 hub 的人為設限資料上，測試 RMSE 為 5.977，censored GP 為 6.436〔已查證｜同上〕。
- 對我們的意義〔推論〕。這類方法以「觀測單位」為單位標記設限，例如站-小時。我們的站點常在一小時內空掉一部分時間，若整小時標為 censored 會丟掉資訊。分鐘快照提供的 exposure 比二元標記多。

### 1.4 EM 與 choice-based likelihood

- Paul, Flynn, Overney 用 Providence 2019 年夏季約 10 萬筆 e-scooter 旅次，切成 400 m 格子與每小時時段。每個使用者從 half-normal 分布抽一個願意走的距離門檻，預設上限 1000 m，然後拿門檻內最近的車，沒有就離開〔已查證｜[Paul et al., arXiv 2023](https://arxiv.org/pdf/2303.09971)〕。
- 他們用 EM 估計每格每時段的到達率 μ(h,i)，以及「到達者在門檻內找得到車」的機率 α(h,i)。E-step 推每筆旅次真正來自哪一格，M-step 把加權後的計數除以 α̂〔已查證｜同上〕。原文寫 "Failing to consider censoring can also result in substantial overestimations of service levels"〔已查證｜同上〕。
- Xu, Yan, Goh, Jaillet 用 Seattle 某 dockless 業者 2019 年 7 月的資料，含 3,497 筆訂單、438 台車，只看晚上 5 到 7 點。騎乘者從未被觀測的位置以 Poisson 到達，依步行距離做 MNL 選車或離開，以 EM 估位置權重〔已查證｜[Xu et al., MSOM 2025 SSRN 版](https://www.mit.edu/~jaillet/general/SSRN-id3311371.pdf)〕。論文寫 "We establish conditions under which our estimators are identifiable and consistent"〔已查證｜同上〕。
- Conlon & Mortimer 研究的是零食販賣機，不是自行車。他們的資料結構和我們很像，每約四小時才回報一次存量與銷售，斷貨發生在區間中的哪個時刻不知道。他們用 EM 把斷貨前後的銷售量當成潛在變數，以 negative binomial 機率加權〔已查證｜[Conlon & Mortimer, NBER WP 14315](https://nber.org/system/files/working_papers/w14315/w14315.pdf)，期刊版為 [AEJ: Micro 2013](https://ideas.repec.org/a/aea/aejmic/v5y2013i4p1-30.html)〕。不修正時，nested logit 參數為 1.08，違反效用最大化的條件。修正後的斷貨利潤損失比未修正版高約 8 到 12%〔已查證｜同上〕。
- Vulcano, van Ryzin, Ratliff 的 EM 用銷售量加上每期是否有貨的二元指標，估計 primary demand〔已查證｜[Vulcano et al. WP](https://business.columbia.edu/sites/default/files-efs/imce-uploads/CPRM/2009-2-PrimaryDemandEM.pdf)，期刊版為 [Operations Research 2012](https://ideas.repec.org/a/inm/oropre/v60y2012i2p313-334.html)〕。他們證明到達率與「不購買」的偏好無法分開識別，必須外加 market share 限制。原文寫 "One can resolve this multiplicity of optimal solutions by imposing an additional constraint"〔已查證｜同上〕。第 2.2 節會用到這個結論。

### 1.5 反推 queueing 模型與脈衝估計

- Yang et al. 的 flipped queueing model 定義 Generalized Vehicle Survival Time，指一台車被還回後到下一次被借走的時間。他們用這個時間的分布反推真實借車率〔已查證｜[Yang et al., arXiv 2025](https://arxiv.org/pdf/2510.07194)〕。
- 這個方法需要車輛 ID 來配對還車與借車，並假設 Poisson 到達、借不到就立刻流失、沒有鄰站轉移、沒有調度〔已查證｜同上〕。原文寫 "the observed demand becomes a censored version of the real demand"〔已查證｜同上〕。
- 對我們的意義〔推論〕。題目描述的票證欄位沒有車輛 ID，所以這個方法目前用不上。
- Liu & Pelechrinis 從 10 分鐘快照找出 excess demand pulse，也就是車剛被還回就馬上被借走、站點又變空的情況。他們用脈衝長度與還車間隔估計超額需求率，公式是 max(1/τm − 1/τs, 0)，再用前六天同時段做 Bayesian 收縮〔已查證｜[Liu & Pelechrinis, PLOS ONE 2021](https://pmc.ncbi.nlm.nih.gov/articles/PMC8211247)〕。
- 他們在真實超額需求率為每小時 3 台的模擬中跑 400 次，平均估計為 3.014〔已查證｜同上〕。原文寫 "excess demand is not captured in the recorded consumption of a product"〔已查證｜同上〕。
- 對我們的意義〔推論〕。NTU 尖峰時，空站上的「還一台、馬上被借走」脈衝可能只有一兩分鐘。我們的分鐘級快照比該文的 10 分鐘更適合用這個估計量。

### 1.6 模擬式估計與其他

- Negahban 用模擬、bootstrap 與 subset selection 估計真實需求。他發現觀測到的事件間隔時間和真實到達間隔時間在高百分位有統計差異，heavy-tailed 時差異最大〔已查證・僅摘要｜[Negahban, EJOR 2019](https://econpapers.repec.org/RePEc:eee:ejores:v:277:y:2019:i:1:p:317-332)〕。
- Albiński, Fontaine, Minner 在混合式系統的服務水準分析中納入設限需求，結論是忽略設限會高估服務水準〔已查證・僅摘要｜[TR-E 2018](https://ideas.repec.org/a/eee/transe/v116y2018icp59-69.html)〕。
- Ghosh, Koh, Jaillet 用 1 分鐘步長的微觀模擬找出站點空掉的時刻，再依前一時步的需求補人工需求〔已查證｜[Ghosh, Koh, Jaillet](https://www.mit.edu/~jaillet/general/ijcai19.pdf)〕。

### 1.7 哪些方法能直接吃「每小時 OD + 分鐘快照」

| 方法 | 需要的輸入 | 我們的資料是否足夠 | 判斷 |
|---|---|---|---|
| Exposure-corrected Poisson | 每時段計數、每時段非空分鐘數 | 足夠 | 可直接當基準，但會在鄰站重複計數〔推論〕 |
| Outage interpolation（Mellou） | 斷貨區間、30 分鐘需求 | 斷貨區間足夠，需求只有小時級 | 可用，時段要改成 1 小時〔推論〕 |
| EM + 距離門檻（Paul） | 每時段計數、每時段各地點的 availability 比例 | 足夠，availability 可由分鐘快照算 | 最直接可用，而且內建轉移〔推論〕 |
| EM + MNL（Xu） | 連續時間的可用車分布、每筆訂單時刻 | 訂單時刻只有整點 | 需先用快照下降推回分鐘級借車時刻〔推論〕 |
| Censored GP / CQNN | 每個觀測的 censor 標記 | 足夠，但只用到二元資訊 | 可用，損失 exposure 資訊〔推論〕 |
| Diffusion-aware GP | 標記加上供給量 u | 足夠 | 可用，計算量較大〔推論〕 |
| Flipped queueing | 車輛 ID | 沒有車輛 ID | 不適用〔推論〕 |
| Pulse 估計（Liu） | 細時間解析度的存量序列 | 足夠，而且比原文細 | 可用，適合高轉手率的站〔推論〕 |
| EM 區間內插（Conlon） | 粗粒度銷售、存量快照 | 結構相同但方向相反 | 可借用來推整點內的借車時刻〔推論〕 |

方向相反的意思是這樣。Conlon & Mortimer 不知道斷貨時刻，但知道銷售量。我們從分鐘快照知道斷貨時刻，但票證時間只到整點，不知道一小時內的借車是在斷貨前還是斷貨後〔推論〕。票證有秒級的騎乘時間。借車與還車若落在不同整點，借車時刻的可能範圍會縮小，可以和起站的快照下降事件配對〔推論〕。

---

## 2. A2 空間替代與溢出（spatial substitution / spillover）

### 2.1 模型型態

- **Structural random-utility logit，假設使用者看得到即時車況。** Kabra, Belavina, Girotra 用 Vélib' Paris 約 946 站、每 2 分鐘的快照，2013 年 5 月起共四個月。使用者在有車的站與外部選項之間做 logit 選擇，步行距離的負效用是分段線性，300 m 處有折點〔已查證｜[Kabra et al., Management Science 2020](https://www.ibisc.univ-evry.fr/~delosme/MASTERIALES/BIKE-SHARE%20SYSTEMS%20-%20ACCESSIBILITY%20AND%20AVAILABILITY%20version%20longue.pdf)〕。空站直接從選擇集移除，每個使用者的選擇集是最近的四個站〔已查證｜同上〕。
- **OD 層級的 logit。** He, Zheng, Belavina, Girotra 用 London 2014 年約 900 萬筆旅次、724 站、5 分鐘快照，把選項定義為起訖區塊之間的路線。起點沒車或終點沒位的路線退出選擇集。可用率則以長期平均（至少 5 台車或 5 個空位的時間比例）表示〔已查證｜[He et al., Management Science 2021 預印本](https://spiral.imperial.ac.uk/bitstream/10044/1/110993/8/bike.pdf)〕。
- **最近可用加距離門檻。** Paul et al. 用 half-normal 門檻，Xu et al. 另外定義 consideration radius 內取最近車的 distance-ranking 版本〔已查證｜[Paul](https://arxiv.org/pdf/2303.09971)、[Xu](https://www.mit.edu/~jaillet/general/SSRN-id3311371.pdf)〕。
- **鄰站超額需求 LP。** Mellou & Jaillet 假設使用者最多走 500 m，只考慮最近可用站距離 1.5 倍以內的站，選站機率與距離成反比，以機率 p 走過去〔已查證｜[Mellou & Jaillet](https://www.mit.edu/~jaillet/general/SSRN-id3336416.pdf)〕。
- **網格 MAP 加 migration。** Wang, Miwa, Ma, Li, Morikawa 用上海黃浦區 Mobike 資料，100 m 網格，2020 年 9 月 2 日到 6 日晚上 6 到 7 點。沒車的使用者以機率 p 移到周圍 8 格之一，選格機率與該格「本格空時它有車的時間」成比例，以 simulated annealing 解 MAP〔已查證｜[Wang et al., 投稿 IEEE T-ITS 的稿件](https://nagoya.repo.nii.ac.jp/record/2009515/files/ManuscriptSubmission_final.pdf)〕。
- **Diffusion-aware GP。** 未滿足需求可以多步擴散，並設有 sink〔已查證｜[Rodrigues 2025](https://arxiv.org/pdf/2501.12354)〕。
- **模擬器裡的行為規則。**
  - Datner 讓借不到車的人在「走到最佳的鄰站再騎」與「直接走到目的地」之間取總時間短者。還車遇滿站則騎到最近有空位的站，再走回目的地〔已查證｜[Datner 2016](https://www.talraviv.sites.tau.ac.il/_files/ugd/f40624_a04aa1131eb24b8fb49ca097f8cf894d.pdf)〕。
  - Bike3S 提供三種使用者。uninformed 直接去最近的站碰運氣，informed 知道車況並挑最近有車的站，obedient 照推薦走。失敗超過設定次數或附近沒車就放棄，但手上有車的人不能放棄〔已查證｜[Fernández et al., Journal of Simulation 2020](https://arxiv.org/pdf/2402.16871)〕。
  - Fricker & Gast 的理論模型中，遇空站的人離開，遇滿站的人隨機換一站再試。「兩選一取較空者」的規則能讓問題站的比例呈指數下降〔已查證｜[Fricker & Gast, EURO J. Transp. Logist. 2016](https://arxiv.org/pdf/1201.1178)〕。
- **計數迴歸加鄰站狀態。** Rudloff & Lackner 用 Wien Citybike 資料，以 count model 分析鄰站滿或空對需求的影響〔已查證・僅摘要｜[TRR 2014](https://publications.ait.ac.at/en/publications/modeling-demand-for-bikesharing-systems-neighboring-stations-as-s/)〕。

### 2.2 如何從資料識別轉移比例

這是本調查最關鍵的一題。文獻的識別來源可以歸成兩類，第一類是外生的斷貨變異，第二類是外部錨點〔推論〕。

**用外生斷貨變異識別。**
- Kabra et al. 利用不同站、不同時間的「局部斷貨狀態」差異，加上 BLP 式工具變數，用兩步 GMM 加 MPEC 估計〔已查證｜[Kabra 2020](https://www.ibisc.univ-evry.fr/~delosme/MASTERIALES/BIKE-SHARE%20SYSTEMS%20-%20ACCESSIBILITY%20AND%20AVAILABILITY%20version%20longue.pdf)〕。估計結果顯示，原訂的站斷貨時只有 6.01%（±0.71%）的需求轉到鄰站〔已查證｜同上〕。300 m 內每多走 1 m，使用某站的機率降 0.252%。超過 300 m 後每公尺降 1.367%〔已查證｜同上〕。論文寫 "a 10% increase in bike-availability would increase ridership by 12.29%"〔已查證｜同上〕。
- Mellou & Jaillet 的 LP 把「非空站 i 的觀測借車數」拆成本站原有需求，加上 p 乘以鄰近空站流失需求中分給 i 的份額。目標是讓本站原有需求最接近它在非斷貨日的典型值，解出 p〔已查證｜[Mellou & Jaillet](https://www.mit.edu/~jaillet/general/SSRN-id3336416.pdf)〕。在 500 m 與 1.5 倍設定下 p 為 43.59%。把站隨機分兩半各估一次、重複 100 次，兩半的平均絕對差在 0.0165 到 0.0319 之間〔已查證｜同上〕。這只證明估計穩定，沒有證明它符合真實步行行為〔已查證｜同上〕。
- Conlon & Mortimer 把斷貨視為選擇集的外生變化。某商品斷貨時，與它在特性空間中相近的商品得到較多替代購買，這個差異就能識別替代型態〔已查證｜[Conlon & Mortimer](https://nber.org/system/files/working_papers/w14315/w14315.pdf)〕。原文摘要寫 "ignoring changes in availability may bias demand estimates"〔已查證｜同上〕。

**用外部錨點固定。**
- Vulcano et al. 證明在 MNL 下，到達率與外部選項偏好有一整條等概似的解，必須外給 market share〔已查證｜[Vulcano et al.](https://business.columbia.edu/sites/default/files-efs/imce-uploads/CPRM/2009-2-PrimaryDemandEM.pdf)〕。
- Wang et al. 引用 Vulcano et al. 的結論，指出只靠觀測資料無法同時估真實需求、未滿足需求與 migration 需求，所以把 migration 意願 p 固定成 0.2、0.5、0.8 三種情境〔已查證｜[Wang et al.](https://nagoya.repo.nii.ac.jp/record/2009515/files/ManuscriptSubmission_final.pdf)〕。案例中每小時未滿足需求依情境落在 90.5 到 171.0，差了將近一倍〔已查證｜同上〕。論文寫 "the distribution of observed demand is significantly different from that of real demand"〔已查證｜同上〕。
- Xu et al. 的 MNL 距離係數不是從 Seattle 資料估出，而是在 Kabra 的 Paris 參數附近以 BIC 搜尋決定〔已查證｜[Xu](https://www.mit.edu/~jaillet/general/SSRN-id3311371.pdf)〕。
- Paul et al. 的距離門檻分布使用預設參數，估計的是 rate 與 availability，不是門檻本身〔已查證｜[Paul](https://arxiv.org/pdf/2303.09971)〕。
- Kabra et al. 的潛在使用者總數取自外部估計，作者說結果對此不敏感〔已查證｜[Kabra 2020](https://www.ibisc.univ-evry.fr/~delosme/MASTERIALES/BIKE-SHARE%20SYSTEMS%20-%20ACCESSIBILITY%20AND%20AVAILABILITY%20version%20longue.pdf)〕。
- Rodrigues 的擴散長度與 sink 機率可固定，也可用 type-II ML 學。學 sink 機率是非凸問題，結果依賴初始值〔已查證｜[Rodrigues](https://arxiv.org/pdf/2501.12354)〕。

**對我們的意義。**
- Paris 的 6% 與 DC 的 44% 用的是不同模型、不同城市、不同站距，數字不能直接搬到 NTU〔推論〕。
- 我們有分鐘快照，可以抓到大量「A 剛變空」的時刻。在同一個星期幾、同一小時的條件下，比較 A 空與 A 不空時鄰站 B 的借車率差，就是 Mellou 式識別的事件研究版本〔推論〕。
- 這樣只能識別「轉到 B 的量」。放棄與等待的比例仍需要外部錨點，例如問卷或 app 記錄〔推論，依據 Vulcano 與 Wang 的非識別結論〕。

### 2.3 搜尋行為：用 app 挑站、逐站嘗試、等待、放棄

- 多數模型假設使用者知道即時車況，例如 Kabra、Mellou & Jaillet、Datner〔已查證｜各文〕。Kabra 明列「沒有建模搜尋行為」為限制〔已查證｜[Kabra](https://www.ibisc.univ-evry.fr/~delosme/MASTERIALES/BIKE-SHARE%20SYSTEMS%20-%20ACCESSIBILITY%20AND%20AVAILABILITY%20version%20longue.pdf)〕。
- 逐站嘗試只出現在模擬器規則裡，例如 Bike3S 的 uninformed 使用者〔已查證｜[Bike3S](https://arxiv.org/pdf/2402.16871)〕，以及 Jian et al. 讓滿站還車者最多試三次〔已查證｜[Jian](https://www.informs-sim.org/wsc16papers/054.pdf)〕。沒有論文從資料估計這兩種行為的比例〔未找到〕。
- 等待方面，flipped queueing 與 Fricker & Gast 都假設借不到車就立刻離開〔已查證｜[Yang](https://arxiv.org/pdf/2510.07194)、[Fricker & Gast](https://arxiv.org/pdf/1201.1178)〕。TransitScreen 分析 Capital Bikeshare 的高轉手率站點。以 Thomas Circle 一帶在週二下午 5 點為例，空站在 5 分鐘內出現一台車的機率約 50%。他們寫 "waiting it out is often the best bet for getting a bike most quickly"〔已查證｜[GGWash／TransitScreen 部落格，非學術](https://ggwash.org/view/38849/empty-bikeshare-stations-dont-always-mean-long-waits)〕。
- 問卷證據方面，Cui et al. 在南京做 dockless 的 stated preference 問卷，有效樣本 551 人。願意原地等 5 分鐘的比例隨旅次距離從 11% 升到 29%，願意多走 4 分鐘取車的比例從 15% 升到 35%〔已查證｜[Cui et al., arXiv 2025](https://arxiv.org/pdf/2503.14265)〕。原文寫 "users prefer to pick up bikes on the way rather than take detours"〔已查證｜同上〕。
- 對我們的意義〔推論〕。NTU 尖峰轉手快，等待可能是主要行為之一。若模擬器只有「轉站」與「流失」兩種結果，會把等待後成功的人誤記成轉站或流失。等待在資料中留下的痕跡是空站期間的「還一台、立刻被借」脈衝，可以用 1.5 節的脈衝估計量量化。

---

## 3. A3 調度痕跡與邊界流量

### 3.1 偵測貨車調度

- **殘差法。** Médard de Chardon & Caruso 把快照計算出的站點變化 x 減去 OD 旅次推得的變化 z，得到調度量 r = x − z。這只能在有旅次資料的 8 個案例城市做〔已查證｜[Médard de Chardon 博士論文第 3 章](https://orbilu.uni.lu/bitstream/10993/28622/1/cmdc_thesis_A4.pdf)，期刊版為 [TR-B 2015](https://orbilu.uni.lu/handle/10993/21134)〕。他們也提醒 "a change in value can also be due to technical issues"〔已查證｜同上〕。
- BRAVO 每分鐘抓 Capital Bikeshare 的站況，凡是對不上使用者借還紀錄的變化，都歸給營運方〔已查證｜[Wang et al., IMWUT 2018](https://people.cs.rutgers.edu/~dz220/paper/BravoIMP.pdf)〕。
- **門檻法。** Kabra et al. 把 2 分鐘內進出超過 4 台的時段視為調度並刪除，約占資料不到 5%〔已查證｜[Kabra](https://www.ibisc.univ-evry.fr/~delosme/MASTERIALES/BIKE-SHARE%20SYSTEMS%20-%20ACCESSIBILITY%20AND%20AVAILABILITY%20version%20longue.pdf)〕。Tedeschi 用 10 分鐘的狀態差扣掉進出旅次，超過正負 3 台就標為可能的夜間調度〔已查證｜[Tedeschi 2016 碩士論文](https://run.unl.pt/bitstream/10362/17842/1/TGEO0145.pdf)〕。
- **車輛 ID 串接。** 同一台車前一筆的終點和下一筆的起點不同，中間的空檔就是一次調度，時間取空檔中點〔已查證｜[Tedeschi 2016](https://run.unl.pt/bitstream/10362/17842/1/TGEO0145.pdf)〕。我們的票證沒有車輛 ID，這條路走不通〔推論〕。
- **時間型態。** Urli 從 Citi Bike 的 10 分鐘快照看到清晨約 4 點的人工調度型態，原文寫 "we have chosen midnight as the expected time for the start of the rebalancing"〔已查證｜[Urli, arXiv 1312.3971](https://arxiv.org/pdf/1312.3971)〕。Freund et al. 指出 NYC 超過 60% 的調度集中在 762 站中的 28 站〔已查證｜[Freund](https://arxiv.org/pdf/1611.09304)〕。
- **快照間隔的影響。** Médard de Chardon 把同一快照間隔內一借一還互相抵銷的情況稱為 interaction collision，並量化了 1 到 60 分鐘間隔下被漏掉的比例，間隔越長漏得越多〔已查證｜[Médard de Chardon 博士論文](https://orbilu.uni.lu/bitstream/10993/28622/1/cmdc_thesis_A4.pdf)〕。
- **有些研究刻意避開調度紀錄。** Liang, Jena, Lodi 寫 "existing data sets do not provide reliable data on the rebalancing carried out"，所以改用合成需求〔已查證｜[CIRRELT-2022-28](https://www.cirrelt.ca/documentstravail/cirrelt-2022-28.pdf)〕。
- **調度如何放回模型。** Freund et al. 在事後評估時把調度送來的車當成虛擬還車，或另一個較樂觀的版本，把它們與缺貨事件脫鉤〔已查證｜[Freund OR 2022](https://par.nsf.gov/servlets/purl/10398982)〕。
- 對我們的意義〔推論〕。
  - 票證時間只到整點，殘差法只能在站-小時層級做。單一小時內「貨車放 10 台、學生借走 10 台」會互相抵銷，殘差為零。
  - 分鐘快照能看到一兩分鐘內的大跳動。比較可靠的組合是先用快照的跳動大小與速度找候選事件，例如幾分鐘內淨增減超過 k 台，再用站-小時殘差確認。
  - 調度本身會回應斷貨，這會讓「調度後的借車量」混入被壓抑的需求。估需求時，調度前後的時段要分開看。

### 3.2 一端在研究區外的旅次

- 我沒有找到專門處理「部分路網模擬中跨界旅次」的自行車共享論文〔未找到〕。
- 我看到的研究多半把整個系統或一個完整服務區當研究範圍。Xu et al. 只取 Seattle 市中心服務區〔已查證｜[Xu](https://www.mit.edu/~jaillet/general/SSRN-id3311371.pdf)〕。Freund et al. 與 Jian et al. 用整個 Citi Bike 系統〔已查證｜各文〕。Wang et al. 承認案例只用一家業者的資料，而同城還有其他業者〔已查證｜[Wang et al.](https://nagoya.repo.nii.ac.jp/record/2009515/files/ManuscriptSubmission_final.pdf)〕。
- 可行做法〔推論〕。
  - 把校外站點依方向合成幾個外部節點，例如公館、科技大樓、118 巷一帶。
  - 「校外到校內」的旅次當作外部節點依時段的外生 Poisson 還車流入。它在校內終點仍會遇到滿站，所以仍受還車設限與轉站影響。
  - 「校內到校外」的旅次照常算在校內起站的借車需求，終點不必模擬存量。
  - 用 held-out 週每小時的跨界淨流量檢查外部節點的 rate。

---

## 4. A4 RL 與最佳化調度論文的模擬器

| 論文 | 模擬器與資料 | 需求怎麼產生 | 借不到或還不了的人 | 是否用真實資料驗證模擬器 |
|---|---|---|---|---|
| Pan et al., AAAI 2019〔已查證｜[arXiv](https://www.arxiv.org/pdf/1802.04592)〕 | 上海 Mobike 2016 年 8 月 102,361 筆，24 個一小時時段 | 回放歷史請求，用 O'Mahony & Shmoys 的一階近似補流失需求 | 給誘因請人走到相鄰區域，步行成本為 αx²，不接受就流失 | 沒有正式驗證，只模擬原系統當基準 |
| Ghosh et al., JAIR 2017〔已查證｜[PDF](https://www.mit.edu/~jaillet/general/gvaj-jair-17.pdf)〕 | Hubway 與 Capital Bikeshare | Poisson，平均值取已服務的需求 | 直接離開，作者寫 "We only know the satisfied demand from existing data sets" | 沒有，只在穩健性實驗中於空站加人工需求 |
| Ghosh, Koh, Jaillet〔已查證｜[PDF](https://www.mit.edu/~jaillet/general/ijcai19.pdf)〕 | Hubway 60 個平日情境 | 1 分鐘微觀模擬找空站時刻，補人工需求 | 借車者離開，還車者改還最近站 | 沒有 |
| Liang, Jena, Liu, Lodi, arXiv 2024〔已查證｜[arXiv](https://arxiv.org/pdf/2402.03589)〕 | 以 BIXI Montreal 為底的兩個 60 站網路，離散事件 | 合成需求產生器 | 借車流失，還車改還最近有位站並記為流失 | 沒有，理由是真實資料缺未觀測需求與調度紀錄 |
| Liang, Jena, Lodi, CIRRELT 2022〔已查證｜[PDF](https://www.cirrelt.ca/documentstravail/cirrelt-2022-28.pdf)〕 | 同上的產生器與模擬器 | 四類旅次，出發時刻用 Beta 分布 | 同上 | 只有平均需求曲線的目視比對 |
| Scarpel et al., arXiv〔已查證｜[arXiv](https://arxiv.org/pdf/2605.14501)〕 | Boston BlueBikes 2022，改成 dockless 網格 | Markov-modulated Poisson，沒有設限修正 | 改到步行範圍內最近有車的節點，沒有就算失敗 | 沒有 |
| Jian et al., WSC 2016〔已查證｜[PDF](https://www.informs-sim.org/wsc16papers/054.pdf)〕 | Citi Bike 2015 年 12 月 14 個平日 | OD Poisson，exposure 修正後乘 1.5 | 借車離開，還車改去最近站，最多三次 | 沒有，只有騎乘時間迴歸的 R²=0.806 |
| Datner, TS 2019〔已查證｜[thesis](https://www.talraviv.sites.tau.ac.il/_files/ugd/f40624_a04aa1131eb24b8fb49ca097f8cf894d.pdf)〕 | Hubway、Capital、Divvy，MATLAB 離散事件 | OD 層級 30 分鐘 rate，依空滿比例上調 | 確定性規則，走去鄰站或直接走路 | 沒有 |
| Angelelli et al., arXiv〔已查證｜[arXiv](https://arxiv.org/pdf/2106.10443)〕 | Brescia 系統 | 非齊次 Poisson，沒有設限修正 | 記為流失 | 只做與公司實務是否一致的質性檢查 |
| Bike3S, J. Simulation 2020〔已查證｜[arXiv](https://arxiv.org/pdf/2402.16871)〕 | Madrid、London 一日資料 | 時間在小時內均勻打散，位置在站點 200 m 內打散 | 依使用者類型轉站或放棄 | 沒有，作者寫 "the historic data used in the simulation only contain successful hires" |
| Mellou & Jaillet〔已查證｜[SSRN](https://www.mit.edu/~jaillet/general/SSRN-id3336416.pdf)〕 | Capital Bikeshare，LP 模擬使用者旅次 | 修正後的需求加上轉移 | 以 p 走去 500 m 內的站 | 只驗證需求估計的 out-of-sample MSE |
| BRAVO, IMWUT 2018〔已查證｜[PDF](https://people.cs.rutgers.edu/~dz220/paper/BravoIMP.pdf)〕 | Capital、杭州、NiceRide | 從紀錄算淨借還，trace replay | 沒有明確建模 | 沒有獨立的保真度驗證 |
| Li, Zheng, Yang, KDD 2018 | 沒取得全文 | 〔未找到〕 | 〔未找到〕 | 〔未找到〕 |

綜合判斷如下。
- 需求幾乎都來自已服務的旅次，修正方式最多是 exposure 或補人工需求〔已查證｜上表〕。
- 借不到車的人幾乎都設為直接流失，還不了車的人改還最近站〔已查證｜上表〕。
- 沒有一篇用 held-out 真實資料比對模擬出的存量軌跡或空站時長〔已查證｜上表〕。所以一個經過驗證的校園模擬器本身就是貢獻〔推論〕。
- Gammelli et al. 2022 用 Citi Bike 30 站證明預測指標較好的模型，不一定在 user dissatisfaction function 下做出較好的存量決策。他們提出累積淨需求誤差當作與決策一致的指標〔已查證｜[Gammelli et al., arXiv 2108.00858](https://arxiv.org/pdf/2108.00858)〕。原文寫 "forecasts and decision models should be carefully evaluated and harmonized"〔已查證｜同上〕。

---

## 5. A5 需求還原的驗證方法

### 5.1 Synthetic ground truth：模擬已知需求，產生觀測，還原後比較

| 論文 | 真實需求怎麼設 | 觀測怎麼產生 | 指標與結果 |
|---|---|---|---|
| Xu et al.〔已查證｜[SSRN](https://www.mit.edu/~jaillet/general/SSRN-id3311371.pdf)〕 | 已知位置權重與到達率 | 依 MNL 選車模型產生訂單 | 位置權重的 Wasserstein-2 距離、概似、BIC，跑 100 次 |
| Paul et al.〔已查證｜[arXiv](https://arxiv.org/pdf/2303.09971)〕 | 12×12 格，rate 依格型設為 10、5、2、0 | 非群聚格每天以機率 p 有車，p 從 0 到 1，每個 p 跑 10 組 30 天 | 各格型的中位與最大誤差，EM 在 p 為 0.1 到 0.5 時勝過 naive |
| Wang et al.〔已查證｜[稿件](https://nagoya.repo.nii.ac.jp/record/2009515/files/ManuscriptSubmission_final.pdf)〕 | gstat 空間模型產生 196 格需求 | 10% 到 90% 的格子起始只有 0 到 3 台，migration 機率設 0.2、0.5、0.8 | RMSE 0.79，直接用觀測借車量則為 4.02 |
| Liu & Pelechrinis〔已查證｜[PLOS ONE](https://pmc.ncbi.nlm.nih.gov/articles/PMC8211247)〕 | 超額需求率每小時 3 台 | 模擬站點存量 | 平均估計 3.014，95% CI 為 2.66 到 3.37，共 400 次 |
| Yang et al.〔已查證｜[arXiv](https://arxiv.org/pdf/2510.07194)〕 | μ 從每小時 105 到 200，λ=100，K=20 | 依 Negahban 式離散事件模擬，每次 5,000 筆，200 次重複 | RMSE、MAPE、MAE。500 筆時 MAPE 仍低於 4% |
| Vulcano et al.〔已查證｜[WP](https://business.columbia.edu/sites/default/files-efs/imce-uploads/CPRM/2009-2-PrimaryDemandEM.pdf)〕 | 已知 MNL 與 market share | 隨機缺貨，每項商品每期有 70% 機率有貨 | 偏誤、標準誤、χ²，並把 market share 錯設 ±10 到 20% 測敏感度 |
| Kabra et al.〔已查證｜[PDF](https://www.ibisc.univ-evry.fr/~delosme/MASTERIALES/BIKE-SHARE%20SYSTEMS%20-%20ACCESSIBILITY%20AND%20AVAILABILITY%20version%20longue.pdf)〕 | 小型模擬，30 站、50 個時段 | 依其 structural 模型產生 | 是否找回種子參數 |
| Gibbons et al.〔已查證｜[WSC 2023](https://www.informs-sim.org/wsc23papers/305.pdf)〕 | 已知的連續 rate 函數 | 100 格車架的設限計數 | 累積 regret，跑 20 次 |

這類測試有一個共同弱點〔推論〕。產生合成資料的模擬器和估計器用同一套行為假設，所以只證明估計器內部一致，沒有證明它在行為假設錯誤時仍可靠。Wang et al. 至少測了參數錯設 30% 時的劣化〔已查證｜[Wang](https://nagoya.repo.nii.ac.jp/record/2009515/files/ManuscriptSubmission_final.pdf)〕，Vulcano et al. 測了 market share 錯設〔已查證｜同上表〕。

### 5.2 對真實資料人為設限

- Gammelli et al.、Hüttel et al.、Rodrigues 都把觀測量當真值，再人為壓低或截斷，看模型能不能補回來〔已查證｜[Gammelli](https://arxiv.org/pdf/2001.07402)、[Hüttel](https://arxiv.org/pdf/2104.01214)、[Rodrigues](https://arxiv.org/pdf/2501.12354)〕。
- 這種「真值」本身就已經被設限。Gammelli 在 c=0 時不考慮設限的模型反而略好，作者歸因於歷史資料本來就有設限〔已查證｜[Gammelli](https://arxiv.org/pdf/2001.07402)〕。
- 這類實驗都沒有加入空間轉移，只有 Rodrigues 的模型端有〔已查證｜同上三文〕。
- 對我們的意義〔推論〕。可以挑「很少空站」的站-小時當真值，用快照模擬人為斷貨，同時把一部分被擋下的需求依距離規則移到鄰站。這樣做出的人為設限資料同時帶有設限與轉移。

### 5.3 Held-out 資料與指標

- Xu et al. 用 7 月 1 日到 21 日訓練、22 日到 31 日測試，比較訂單數的 MAPE、測試概似與 BIC。位置探索法的 MAPE 為 5.4%，全網格法為 12.9%〔已查證｜[Xu](https://www.mit.edu/~jaillet/general/SSRN-id3311371.pdf)〕。
- Mellou & Jaillet 用 100 次隨機 train/test 比較觀測需求的 MSE〔已查證｜[Mellou](https://www.mit.edu/~jaillet/general/SSRN-id3336416.pdf)〕。
- Médard de Chardon 用 70/30 切分與保留 10% 天數，再拿 Chicago 當獨立驗證城市，指標是以平均日旅次正規化的 RMSE〔已查證｜[博士論文](https://orbilu.uni.lu/bitstream/10993/28622/1/cmdc_thesis_A4.pdf)〕。
- Vallez et al. 檢查負二項模型的 95% 預測區間涵蓋了多少 2018 年的每小時旅次，結果為 94.86%。他們再用 2018 年的模型對照 2019 年資料，因此發現時間戳記被錯置，資料提供者事後確認〔已查證｜[Vallez et al., Scientific Reports 2026 in press](https://repositorio.comillas.edu/jspui/retrieve/878602/IIT-26-224R.pdf)〕。原文寫明模型 "characterizes realized demand patterns rather than unobserved suppressed demand"〔已查證｜同上〕。
- Freund et al. 用 2018 年 4 月 NYC 六站實際改動後的觀測到達，事後估計缺貨事件淨減約 800 到 1,100 次〔已查證｜[Freund OR 2022](https://par.nsf.gov/servlets/purl/10398982)〕。
- Yang et al. 的閉迴路預測用 trace-driven 模擬，以杭州 2,800 站資料報告借車與還車預測的第 85 百分位相對誤差，分別為 0.6 與 0.4〔已查證・僅摘要｜[Yang et al., IEEE T-ITS](https://www.microsoft.com/en-us/research/?p=551295)〕。
- 比對模擬存量軌跡與真實快照，或比對每站每小時空站分鐘數的需求還原論文，我沒有找到〔未找到〕。Angelelli et al. 把空站與滿站總時數當作最佳化目標，而不是驗證指標〔已查證｜[Angelelli](https://arxiv.org/pdf/2106.10443)〕。

### 5.4 沒有真值時的間接檢查

- Yang et al. 用 KS 適合度檢定、單邊與雙邊估計量是否一致，以及缺貨的空間分布是否符合土地使用〔已查證｜[Yang](https://arxiv.org/pdf/2510.07194)〕。
- Mellou & Jaillet 做 split-sample 穩定度檢查〔已查證｜[Mellou](https://www.mit.edu/~jaillet/general/SSRN-id3336416.pdf)〕。
- Conlon & Mortimer 檢查參數是否落在符合效用最大化的範圍〔已查證｜[Conlon & Mortimer](https://nber.org/system/files/working_papers/w14315/w14315.pdf)〕。
- Paul et al. 檢查結果對 EM 初始值的敏感度〔已查證｜[Paul](https://arxiv.org/pdf/2303.09971)〕。

### 5.5 給我們的驗證設計〔推論〕

以下全為推論，依據是 5.1 到 5.4 的做法以及它們的缺口。
1. **同解析度的合成測試。** 用模擬器產生已知的真實需求，含轉站、逐站嘗試、等待、放棄與貨車。再輸出和真實資料一樣格式的觀測，也就是每分鐘的站點車數，以及時間取到整點、騎乘時間到秒的票證。最後跑還原流程，比較每站每小時真實需求的 RMSE 與偏誤。
2. **行為錯設測試。** 讓產生資料的行為規則和估計器假設不同，例如資料用逐站嘗試、估計器假設看 app 挑站，量化還原誤差變大多少。這一步是 5.1 文獻普遍缺的。
3. **對真實資料人為設限。** 照 5.2 的改法，挑少空站的站-小時，加入人為斷貨與距離規則的轉站。
4. **Held-out 週。** 用還原後的需求驅動模擬器，起始存量取當天真實快照，並重播真實貨車事件。比對三項指標，分別是每站存量軌跡的 MAE、每站每小時空站分鐘數、每小時 OD 計數。
5. **參數穩定度。** 照 Mellou 的做法，把站點或週次隨機分半，各估一次轉移比例，看差多少。

---

## 6. 論文總表

偏誤欄的編號對應題目的三個偏誤。① 觀測站不等於真實需求位置，也就是轉站。② 貨車調度混在快照中。③ 跨出研究區的流量。C 代表處理一般的設限需求。

| # | 引用 | 連結 | 資料 | 方法 | 驗證 | 偏誤 | 限制 | 查證 |
|---|---|---|---|---|---|---|---|---|
| 1 | Kabra, Belavina, Girotra. Bike-Share Systems: Accessibility and Availability. Management Science 66(9), 2020 | [PDF](https://www.ibisc.univ-evry.fr/~delosme/MASTERIALES/BIKE-SHARE%20SYSTEMS%20-%20ACCESSIBILITY%20AND%20AVAILABILITY%20version%20longue.pdf)、[RePEc](https://econpapers.repec.org/RePEc:inm:ormnsc:v:66:y:2020:i:9:p:3803-3824) | Vélib' 約 946 站，2 分鐘快照，四個月 | 快照下降推借車；structural logit 加 GMM/MPEC 與 BLP 工具變數 | 小型模擬找回參數；多項穩健性檢查 | C ① ② | 假設看得到即時車況、無搜尋；轉移比例 6% 是 Paris 的值 | 已查證，讀到 6.2 節 |
| 2 | He, Zheng, Belavina, Girotra. Customer Preference and Station Network in the London Bike-Share System. Management Science, 2021 | [預印本](https://spiral.imperial.ac.uk/bitstream/10044/1/110993/8/bike.pdf) | London 2014，約 900 萬筆 OD，5 分鐘快照 | OD 路線 logit 加密度函數；可用率當內生變數，用工具變數 | 無 held-out；附錄模擬檢查長期平均近似 | C ① | 可用率取長期平均，忽略日內變化；1000 m 區塊 | 已查證 |
| 3 | Mellou, Jaillet. Dynamic Resource Redistribution and Demand Estimation: An Application to Bike Sharing Systems. SSRN WP | [PDF](https://www.mit.edu/~jaillet/general/SSRN-id3336416.pdf) | Capital Bikeshare 2017，485 站，斷貨紀錄，30 分鐘 | 斷貨區間加權內插；LP 估步行機率 p=43.6% | 100 次 train/test 的 MSE；split-sample 穩定度 | C ① | 半徑與倍數靠判斷；沒有對真實步行行為驗證 | 已查證 |
| 4 | Xu, Yan, Goh, Jaillet. A Locational Demand Model for Bike-Sharing. MSOM 27(3), 2025 | [SSRN PDF](https://www.mit.edu/~jaillet/general/SSRN-id3311371.pdf)、[RePEc](https://ideas.repec.org/a/inm/ormsom/v27y2025i3p897-916.html) | Seattle dockless 2019 年 7 月，3,497 筆 | 潛在位置 Poisson，MNL 選車，EM 加位置探索 | 合成資料 100 次；時間 holdout 的 MAPE 5.4% | C ① | 距離係數是調出來的；一個月、一個時段 | 已查證 |
| 5 | Paul, Flynn, Overney. Estimating Censored Spatial-Temporal Demand with Applications to Shared Micromobility. arXiv 2023 | [arXiv](https://arxiv.org/pdf/2303.09971) | Providence e-scooter，約 10 萬筆，400 m、每小時 | 距離門檻選車，EM 估 rate 與 availability | 合成資料掃 availability p；真實資料只做敏感度 | C ① | 無真實真值；availability 極低時不穩 | 已查證 |
| 6 | Wang, Miwa, Ma, Li, Morikawa. Recovering Real Demand for Free-Floating Bike-Sharing System Considering Demand Truncation, Migration, and Spatial Correlation. 投稿 IEEE T-ITS | [稿件](https://nagoya.repo.nii.ac.jp/record/2009515/files/ManuscriptSubmission_final.pdf) | 上海 Mobike，100 m 網格，晚上 6 到 7 點 | MAP 加 simulated annealing；migration 到 8 鄰格 | 合成資料 RMSE 0.79，觀測值為 4.02 | C ① | migration 意願無法識別，只能外給 | 已查證 |
| 7 | Gammelli et al. Estimating Latent Demand of Shared Mobility through Censored Gaussian Processes. arXiv 2020 | [arXiv](https://arxiv.org/pdf/2001.07402) | Donkey Republic，3 個 super-hub，日資料 | Tobit 式 censored GP 加 EP | 人為設限強度 c；RMSE 與 R² | C | censor 標記假設已知；真值本身已被設限 | 已查證 |
| 8 | Hüttel, Peled, Rodrigues, Pereira. Modeling Censored Mobility Demand through Censored Quantile Regression Neural Networks. IEEE T-ITS 2022 | [arXiv](https://arxiv.org/pdf/2104.01214) | Donkey Republic；Share Now | Multi-output censored quantile NN | 人為設限；ICP 與 MIL | C | 日資料；沒有空間結構 | 已查證 |
| 9 | Rodrigues. Diffusion-aware Censored Gaussian Processes for Demand Modelling. arXiv 2025 | [arXiv](https://arxiv.org/pdf/2501.12354) | NYC 4 個 hub，每小時；EV 合成資料 | 未滿足需求沿圖擴散，加 sink | 合成資料；人為設限；RMSE 與 NLPD | C ① | 需要供給量；sink 參數非凸 | 已查證 |
| 10 | Yang, Du, He, An, Ma. Estimating Real Demand Using a Flipped Queueing Model. arXiv 2025 | [arXiv](https://arxiv.org/pdf/2510.07194) | Citi Bike 2019 尖峰；Berlin Voi | GVST 分布反推 queueing | 合成資料 MAPE 低於 4%；真實資料用 KS 與一致性 | C | 需要車輛 ID；無轉移、無調度 | 已查證 |
| 11 | Liu, Pelechrinis. Excess demand prediction for bike sharing systems. PLOS ONE 2021 | [PMC](https://pmc.ncbi.nlm.nih.gov/articles/PMC8211247) | Divvy 約 300 站，10 分鐘快照 | 空站脈衝估計超額需求，Skellam 迴歸 | 模擬已知 rate（3 對 3.014）；MSE | C | 未建模溢出，可能重複計數 | 已查證 |
| 12 | Jian, Freund, Wiberg, Henderson. Simulation optimization for a large-scale bike-sharing system. WSC 2016 | [PDF](https://www.informs-sim.org/wsc16papers/054.pdf) | Citi Bike 2015 年 12 月 | OD Poisson 加 exposure 修正；模擬最佳化 | 沒有模擬器驗證 | C | 還車設限沒修正；乘 1.5 是校準 | 已查證 |
| 13 | Freund, Henderson, Shmoys. Minimizing Multimodular Functions and Allocating Capacity in Bike-Sharing Systems. Operations Research 70(5), 2022 | [arXiv](https://arxiv.org/pdf/1611.09304)、[OR 版](https://par.nsf.gov/servlets/purl/10398982) | Citi Bike 2016 年 6 月平日 | exposure 修正 rate 加 UDF | 2018 年試辦站點的事後評估 | C ② | 假設不看 app 避站；無日間調度 | 已查證 |
| 14 | Datner, Raviv, Tzur, Chemla. Setting Inventory Levels in a Bike Sharing Network. Transportation Science 2019 | [碩士論文版](https://www.talraviv.sites.tau.ac.il/_files/ugd/f40624_a04aa1131eb24b8fb49ca097f8cf894d.pdf)、[期刊](https://pubsonline.informs.org/stoken/default+domain/IAC-ONLMARK/full/10.1287/trsc.2017.0790) | Hubway、Capital、Divvy | OD rate 依空滿比例上調；模擬中有確定性轉站 | 只在模擬內比較 | C ① | 行為規則未從資料估計 | 已查證，讀的是 2016 論文版 |
| 15 | Conlon, Mortimer. Demand Estimation under Incomplete Product Availability. AEJ: Micro 5(4), 2013 | [NBER WP](https://nber.org/system/files/working_papers/w14315/w14315.pdf) | 54 台販賣機，約 4 小時回報一次 | EM 推區間內的斷貨時刻與選擇集 | 似然與參數合理性；日資料重估 | C ①，類比 | 非自行車；沒有 Monte Carlo 回復測試 | 已查證，讀的是 WP |
| 16 | Vulcano, van Ryzin, Ratliff. Estimating Primary Demand for Substitutable Products from Sales Transaction Data. Operations Research 60(2), 2012 | [WP](https://business.columbia.edu/sites/default/files-efs/imce-uploads/CPRM/2009-2-PrimaryDemandEM.pdf) | 合成資料；航空；零售 | MNL 加 EM，以 market share 固定尺度 | 合成資料偏誤與 χ²；真實資料只有樣本內 | C ①，類比 | 非識別問題需外部 market share | 已查證，讀的是 WP |
| 17 | Médard de Chardon, Caruso. Estimating bike-share trips using station level data. TR-B 78, 2015 | [論文頁](https://orbilu.uni.lu/handle/10993/21134)、[博士論文](https://orbilu.uni.lu/bitstream/10993/28622/1/cmdc_thesis_A4.pdf) | 多城市快照，8 城有旅次資料 | 快照推旅次；r = x − z 分離調度 | 70/30、保留天數、Chicago 外部驗證 | ② | collision 未直接修正；只有有旅次資料的城市能分離調度 | 已查證，讀的是博士論文章節 |
| 18 | Wang et al. BRAVO: Improving the Rebalancing Operation in Bike Sharing with Rebalancing Range Prediction. IMWUT 2(1), 2018 | [PDF](https://people.cs.rutgers.edu/~dz220/paper/BravoIMP.pdf) | Capital 每分鐘站況；杭州、NiceRide 調度紀錄 | 站況變化對不上旅次就歸給營運方 | trace replay，沒有保真度驗證 | ② | 未處理未滿足需求 | 已查證 |
| 19 | Ghosh, Varakantham, Adulyasak, Jaillet. Dynamic Repositioning to Reduce Lost Demand in Bike Sharing Systems. JAIR 2017 | [PDF](https://www.mit.edu/~jaillet/general/gvaj-jair-17.pdf) | Hubway；Capital | 用已服務需求的 Poisson；最佳化調度 | 沒有模擬器驗證 | C，只在穩健性實驗處理 | 需求低估 | 已查證 |
| 20 | Pan et al. A Deep Reinforcement Learning Framework for Rebalancing Dockless Bike Sharing Systems. AAAI 2019 | [arXiv](https://www.arxiv.org/pdf/1802.04592) | 上海 Mobike 2016 年 8 月 | 誘因讓使用者走到鄰區，DRL | 沒有正式驗證 | C ① | 步行成本參數是假設的 | 已查證 |
| 21 | Liang, Jena, Liu, Lodi. A Reinforcement Learning Approach for Dynamic Rebalancing in Bike-Sharing Systems. arXiv 2024 | [arXiv](https://arxiv.org/pdf/2402.03589) | 以 BIXI 為底的合成網路 | 離散事件模擬加 RL | 沒有，明說缺未觀測需求與調度紀錄 | 無 | 合成需求 | 已查證 |
| 22 | Fernández, Billhardt, Ossowski, Sánchez. Bike3S: A tool for bike sharing systems simulation. Journal of Simulation 14(4), 2020 | [arXiv](https://arxiv.org/pdf/2402.16871)、[RePEc](https://econpapers.repec.org/RePEc:taf:tjsmxx:v:14:y:2020:i:4:p:278-294) | Madrid、London 一日 | uninformed、informed、obedient 三種使用者 | 沒有 | ① | 只有成功的租借，行為參數未估計 | 已查證 |
| 23 | Gammelli et al. Predictive and Prescriptive Performance of Bike-Sharing Demand Forecasts for Inventory Management. arXiv 2021，投稿 TR-C | [arXiv](https://arxiv.org/pdf/2108.00858) | Citi Bike 前 30 站 | 預測加 UDF 存量決策 | 隔日真實事件上的決策成本；CE 指標 | C，只在評估端 | 本身不建模設限 | 已查證 |
| 24 | Gibbons, Grant, Szechtman. Sequential Simulation Optimization with Censoring: An Application to Bike Sharing Systems. WSC 2023 | [PDF](https://www.informs-sim.org/wsc23papers/305.pdf) | 合成單站 | exposure 估計加 SAA | 已知真值下的 regret | C | 單站、合成 | 已查證 |
| 25 | Negahban. Simulation-based estimation of the real demand in bike-sharing systems in the presence of censoring. EJOR 277(1), 2019 | [RePEc](https://econpapers.repec.org/RePEc:eee:ejores:v:277:y:2019:i:1:p:317-332) | 摘要未述 | 模擬、bootstrap、subset selection | 模擬加一個真實應用 | C | 沒讀到全文 | 僅摘要 |
| 26 | Rudloff, Lackner. Modeling Demand for Bikesharing Systems: Neighboring Stations as Source for Demand and Reason for Structural Breaks. TRR 2430, 2014 | [AIT](https://publications.ait.ac.at/en/publications/modeling-demand-for-bikesharing-systems-neighboring-stations-as-s/) | Wien Citybike | count model 加鄰站滿空變數 | 預測勝過純歷史基準 | ① | 沒讀到全文 | 僅摘要 |
| 27 | Cui, Ren, Ma, Zhu. How does Bike Absence Influence Mode Shifts Among Dockless Bike-Sharing Users? arXiv 2025 | [arXiv](https://arxiv.org/pdf/2503.14265) | 南京 SP 問卷 551 人 | ICLV-MNL | 模型配適 | ①，行為錨點 | 假設情境；樣本偏高學歷；沒有「放棄」選項 | 已查證 |
| 28 | Fricker, Gast. Incentives and redistribution in homogeneous bike-sharing systems with stations of finite capacity. EURO J. Transp. Logist. 2016 | [arXiv](https://arxiv.org/pdf/1201.1178) | 純理論 | mean-field；兩選一 | 模擬驗證近似 | ①，理論 | 原文寫 "This model, however, does not incorporate any geographical information" | 已查證 |

其他只作背景的來源有幾類。Tedeschi 2016 與 Urli 的調度推斷見第 3 節，Vallez et al. 2026 的區間涵蓋驗證見 5.3 節，Angelelli et al. 與 Scarpel et al. 的模擬器見第 4 節。台大工業工程所的 YouBike 碩士論文有兩篇。詹詠迪 2025 從站點車數估計使用者流量，並以 queueing 理論設計派車〔已查證・僅摘要｜[NTU TDR](https://tdr.lib.ntu.edu.tw/handle/123456789/99973?mode=full)〕。陳潤民 2025 提出 Marked Compound Gamma-Thinned Process，以 TDX 資料驗證兩個站〔已查證・僅摘要｜[NTU TDR](https://tdr.lib.ntu.edu.tw/handle/123456789/99464?mode=full)〕。兩篇的全文都只限校內存取。

---

## 7. 文獻沒有回答、而我們必須自己解決的問題

1. **NTU 密度下的轉移、等待、放棄比例。** Paris 6% 與 DC 44% 不能搬用〔推論〕。Vulcano 與 Wang 都指出只靠交易資料無法同時識別流失與轉移〔已查證｜[Vulcano](https://business.columbia.edu/sites/default/files-efs/imce-uploads/CPRM/2009-2-PrimaryDemandEM.pdf)、[Wang](https://nagoya.repo.nii.ac.jp/record/2009515/files/ManuscriptSubmission_final.pdf)〕。我們需要一個外部錨點，例如校內小規模問卷，或向營運方要 app 查詢紀錄〔推論〕。
2. **用 app 挑站與逐站嘗試的混合比例。** 沒有論文從資料估計這個比例〔未找到〕。兩種行為在資料上的差別是逐站嘗試會讓「最近的鄰站」吸收不成比例的溢出，用 app 挑站則會讓溢出流向「最近且有車」的站。分鐘快照或許能區分這兩者〔推論〕。
3. **連鎖斷貨。** Mellou、Paul、Wang 都只做一步轉移，Rodrigues 的多步擴散沒有在自行車真實資料上驗證連鎖現象〔已查證｜各文〕。NTU 的「A 空、B 接著空、C 再空」需要多步模型，也需要專門的驗證〔推論〕。
4. **整點時間戳記加秒級騎乘時間。** 沒有論文使用這種資料形狀〔未找到〕。最接近的是 Conlon & Mortimer 的區間 EM，方向和我們相反〔推論〕。
5. **還車端的設限與轉移。** Jian et al. 沒修正還車設限〔已查證｜[Jian](https://www.informs-sim.org/wsc16papers/054.pdf)〕。多數模擬器用「改還最近站」的簡單規則〔已查證｜第 4 節〕。上課前湧入校內的還車潮可能讓目的地附近的站連鎖變滿，文獻對此幾乎沒有估計方法〔推論〕。
6. **整點旅次下的調度分離。** 殘差法在站-小時層級會被同一小時內的借還抵銷〔推論〕。文獻用的門檻值，例如 2 分鐘 4 台或 10 分鐘 3 台，是在別的系統定的〔已查證｜[Kabra](https://www.ibisc.univ-evry.fr/~delosme/MASTERIALES/BIKE-SHARE%20SYSTEMS%20-%20ACCESSIBILITY%20AND%20AVAILABILITY%20version%20longue.pdf)、[Tedeschi](https://run.unl.pt/bitstream/10362/17842/1/TGEO0145.pdf)〕。NTU 尖峰時學生自己也可能在 2 分鐘內借走 4 台，門檻需要重新校準〔推論〕。
7. **跨界流量。** 沒有找到方法論〔未找到〕。
8. **以存量軌跡與空站時長驗證模擬器。** 需求還原文獻幾乎都只比旅次數，沒有找到比對存量軌跡的研究〔未找到〕。
9. **小時內的需求型態。** 文獻普遍假設每 30 或 60 分鐘內 rate 不變〔已查證｜[Jian](https://www.informs-sim.org/wsc16papers/054.pdf)、[Freund](https://arxiv.org/pdf/1611.09304)〕。Negahban 指出觀測間隔與真實間隔的差異在 heavy-tailed 時最大〔已查證・僅摘要｜[Negahban](https://econpapers.repec.org/RePEc:eee:ejores:v:277:y:2019:i:1:p:317-332)〕。校園下課前後 10 分鐘的脈衝需求可能讓小時內固定 rate 的假設失效，這要用分鐘快照另外檢查〔推論〕。
10. **調度的內生性。** 營運方在站點變空或變滿後才派車〔已查證・僅摘要｜[詹詠迪 2025](https://tdr.lib.ntu.edu.tw/handle/123456789/99973?mode=full)〕。所以調度後的借車量混有先前被壓抑的需求，估需求時要把調度前後分開處理，文獻沒有處理這點〔推論〕。

---

## 8. 讀取狀態與缺口

- Li, Zheng, Yang, Dynamic Bike Reposition: A Spatio-Temporal Reinforcement Learning Approach, KDD 2018。這篇被廣泛引用，但我沒有取得全文，所以它的模擬器細節列為未找到。
- Negahban EJOR 2019、Albiński et al. TR-E 2018、Rudloff & Lackner TRR 2014、Yang et al. 閉迴路預測 T-ITS 都只讀到摘要。Negahban 是設限需求最直接的模擬式方法，值得透過學校取得全文。
- Datner TS 2019 讀的是 2016 年碩士論文版。Conlon & Mortimer 與 Vulcano et al. 讀的是工作論文版。期刊版的細節可能不同。
- Gammelli et al. 2020 的正式期刊出處我沒有查證，表中以 arXiv 為準。Wang et al. 只確認是投稿 IEEE T-ITS 的稿件，沒有確認刊出卷期。
- Ghosh, Koh, Jaillet 的會議出處是我依檔名 ijcai19 推測的〔推論〕。
