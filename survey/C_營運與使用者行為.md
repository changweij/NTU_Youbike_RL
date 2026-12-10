# C 營運與使用者行為：YouBike 2.0 在臺大的真實運作

撰寫日期 2026-12-02。只用公開來源，未讀任何專案文件。

標籤說明：
- [已查證] 我讀到原文，數字或敘述出自該來源。
- [推論] 由已查證事實推出，來源沒有直接寫。
- [未找到] 找過但沒有公開來源。
- 「新聞」表示只有新聞報導，屬備援來源。
- 引文都少於 15 字，每個來源最多一句。

## 1. 十行摘要

1. 調度由營運商微笑單車執行，臺北市交通局委託與監督；臺大提供校地、提出要求並補貼學生，未見臺大自行調度。〔已查證，臺大自行調度為推論，見 2.1〕
2. 臺北市 2023/7 至 2024/12 每日平均約 40.6 輛調度貨車、281.6 名調度人力；桃園職缺顯示貨車是 3.5 噸，班別含 22:00–08:00 夜班。〔已查證，見 2.2、2.3〕
3. 臺大 2025 年 8 月全國首先引進電輔微型調度三輪車，年度內 6 輛，每輛載 7 輛、極速 20 km/h，與校內速限相同。〔已查證，見 2.2〕
4. 2023 年 3 月每輛 YouBike 調度貨車每日入校 10 次以上、每次約 30 分鐘，貨車往返校內外站點。〔已查證，見 2.4〕
5. 站旁集中停放在業內叫「壓縮／解壓縮」或「綁車／解綁」「投車」，目的是騰出柱位給人還車；推論這些車不在柱內時不可借，也不計入開放資料。〔名稱已查證，不可借為推論，見 3〕
6. 臺大無車化定稿版建議人行區站點改為「不介入調度站點」，長期取消核心站、在外圍設 20 柱以上的站以求「自然調度」。〔已查證，見 2.5〕
7. 新北問卷：可忍受等候借車 5.65 到 9 分鐘、還車 5 到 7 分鐘；巴黎研究：約 8 成使用來自 300 m 內，缺車時只有約 6% 需求轉到鄰站。〔已查證，見 4.1、4.3、4.4〕
8. 臺灣找不到「先查 App 的比例」；華府 2011 年 72% 會員用過即時 App。官方 App 有即時站況與「無位可還」申請，緩衝 15 或 30 分鐘說法衝突，未見預約功能。〔已查證，臺灣比例與預約未找到，見 4.2、4.5〕
9. 本日 11:52 開放資料快照：名稱含臺大且編號 500119 的站共 65 站、2,496 柱，宿舍站空、教學區站滿，另有 7.5% 柱位既不可借也不可還。〔已查證，單一快照，見 5.1、5.2〕
10. 最大缺口是貨車載量、每輛裝卸時間、綁車是否可借、App 使用比例與放棄比例，需向微笑單車、總務處與許聿廷教授取得。〔未找到，見 6、7〕

## 2. C1 調度營運

### 2.1 誰在調度

- 臺大與臺北市交通局、微笑單車公司合作「公共自行車 YouBike2.0 升級計畫」。[已查證] [臺大永續網頁](https://sustainable.ntu.edu.tw/environment/transportation)
- 2020 年 5 月臺大校園交通管理委員會同意校內設置 YouBike2.0。與交通局的土地租約先到 2022/12/31，再依使用情形續約三年。[已查證] [第 19 屆第 1 次會議紀錄](https://ga.ntu.edu.tw/upload/cont_att/ac253e0c-0bb8-44a2-99d7-09fc33d433f4.pdf)
- 臺大文件中臺大的角色是協調與要求。2022 年委員會決議指出「自行車調度仍有待改善」，請交通局要求 App 蒐集使用意見以督促微笑單車。[已查證] [第 21 屆第 1 次會議紀錄](https://sustainable.ntu.edu.tw/uploads/files/shares/Rankings/11.4.1%E6%A0%A1%E5%9C%92%E4%BA%A4%E9%80%9A%E7%AE%A1%E7%90%86%E5%A7%94%E5%93%A1%E6%9C%83%E7%AC%AC21%E5%B1%86%E7%AC%AC1%E6%AC%A1%E6%9C%83%E8%AD%B0%E7%B4%80%E9%8C%84.pdf)
- 沒有任何文件提到臺大員工或外包商自行搬車。調度人員都是微笑單車的人。[推論] 依據同上各份臺大文件與下列職缺。
- 2023 年交通局與微笑單車招募「里民小幫手」做在地調度與場站清潔，時薪 180 到 185 元，目的是減少路況對貨車調度的拖延。[已查證，新聞] [中央社 2023/7/21](https://www.cna.com.tw/news/aloc/202307210151.aspx)

### 2.2 車種、數量與容量

- 臺北市每日調度車輛數平均 40.6 輛，範圍 36 到 46；調度人力平均 281.6 人，範圍 232 到 321。期間 2023/7/1 至 2024/12/31，資料來自微笑單車與交通局。[已查證] [常華珍 2025 臺大經濟碩論，表 1](https://tdr.lib.ntu.edu.tw/retrieve/a24fb379-557e-41a8-a7b0-4b340ac3ee12/ntu-113-2.pdf)
- 同一論文把調度車輛定義為以貨車載運自行車在站間調度的車輛。[已查證] 同上。
- 桃園「維調專員」職缺寫明「需開 3.5 噸貨車」，同時負責保養、調度與換電池。[已查證] [微笑單車桃園職缺](https://careercenter.ncu.edu.tw/storage/files/2024-12-18T10:14:54+08:00/YouBike%E5%BE%AE%E7%AC%91%E5%96%AE%E8%BB%8A_%E6%A1%83%E5%9C%92%E5%9C%B0%E5%8D%80%E6%8B%9B%E5%8B%9F_%E5%85%A8%E8%81%B7.pdf)
- 臺北市的貨車噸級。[未找到] 推測與桃園同為 3.5 噸級。[推論]
- 一輛 3.5 噸貨車可載幾輛 YouBike 2.0。[未找到]
- YouBike 2.0 單車重 21.3 公斤。[已查證，新聞] [報導者 2024/4/6](https://www.twreporter.org/a/photo-taipei-youbike-dispatcher-and-service-staff)
- 臺大引進全國首創的電輔微型調度三輪車，「每輛車可載運7輛Youbike」，最高時速 20 公里，符合校內速限；年度內可投入 6 輛。[已查證] [臺大永續網頁](https://sustainable.ntu.edu.tw/environment/transportation)
- 英文版寫明 2025 年 8 月引進、2025 年部署 6 輛。[已查證] [NTU Sustainability, Transportation](https://sustainable.ntu.edu.tw/en/environment/transportation)
- 高雄大學是全台第 2 所導入同類車的校園。2 輛電輔車續航 36 公里，交通局稱「每日可增加約140輛次調度量」。換算每輛每日約 70 輛次，約 10 趟滿載。[已查證，新聞；換算為推論] [聯合報 2025/12/31](https://udn.com/news/story/7327/9235733)
- 國外對照：波特蘭 Biketown 電輔三輪最多拖 6 輛，廂型車約 15 到 20 輛。[已查證] [BikePortland 2016](https://bikeportland.org/2016/09/07/portland-now-using-pedal-powered-trikes-to-help-rebalance-bike-share-stations-191007)
- 國外對照：Raviv 等人以巴黎 Vélib' 輕型貨車容量 20 輛建模。[已查證] [Raviv, Tzur, Forma 2013](https://www.eng.tau.ac.il/~tzur/Bike%20Sharing%202013.pdf)

### 2.3 班別與時程

- 桃園全職維調專員輪 06:30–16:30 與 12:00–22:00，夜班固定 22:00–08:00。[已查證] [微笑單車桃園職缺](https://careercenter.ncu.edu.tw/storage/files/2024-12-18T10:14:54+08:00/YouBike%E5%BE%AE%E7%AC%91%E5%96%AE%E8%BB%8A_%E6%A1%83%E5%9C%92%E5%9C%B0%E5%8D%80%E6%8B%9B%E5%8B%9F_%E5%85%A8%E8%81%B7.pdf)
- 桃園計時人員彈性排班於 06:00–24:00；駕車班有 06:30–10:30、12:00–16:00、21:30–06:30 等時段，工作含「協助調度、解綁車輛」。[已查證] [微笑單車職缺，健行科大轉載](https://otc.uch.edu.tw/uploads/asset/data/69d88e1f8861627b7e001ee4/21.%E5%BE%AE%E7%AC%91%E5%96%AE%E8%BB%8A%E8%82%A1%E4%BB%BD%E6%9C%89%E9%99%90%E5%85%AC%E5%8F%B8.pdf)
- 臺北的「調度及維護專員」採輪班，含夜班與大夜班，另有時薪 200 到 245 元的計時人員。[已查證，新聞] [聯合報 2026/8/2](https://udn.com/news/story/7269/9665611)
- 調度員會在深夜把週末堆在淡水的車搬回市區，單日可累積上千輛。[已查證，新聞] [報導者 2024/4/6](https://www.twreporter.org/a/photo-taipei-youbike-dispatcher-and-service-staff)
- 交通局 2022 年表示，用大數據找出常態缺車時段，例如晚間 6 時常缺車就優先調度。[已查證] [中央社 2022/11/29](https://www.cna.com.tw/news/aloc/202211290321.aspx)
- 交通局把全市 1,300 多站分成約 400 個子群組做調度。一個 11 站的測試區，調度貨車一天跑 50 餘趟，試驗後少跑 4 趟且見車率不變。[已查證，新聞] [報導者數據 2024/4/1](https://www.twreporter.org/a/data-reporter-taipei-youbike-free-ride-for-the-first-30-minutes)
- 交通局用內部儀表板監控，短暫無車不算嚴重，「若有站點長達30分鐘無車」才需注意。[已查證，新聞] 同上。
- 一份雲科大學生專題稱業者在車柱比低於 0.2 時派調度員。可信度低，非官方。[推論] [雲科大專題](https://www.iem.yuntech.edu.tw/old/project_file/113-U015.pdf)
- 臺北市正式的調度觸發門檻與契約 KPI。[未找到]

### 2.4 臺大校內調度車是否也服務校外站

- 臺大無車化定稿版指出，調度卡車來回行駛於校內外站點間，入校頻率已成問題。[已查證] [臺大校總區無車化執行方案定稿版 2025/8](https://cpo.ntu.edu.tw/001/Upload/1513/relfile/101453/257131/d076f162-82e6-403e-91aa-a424cd5f368e.pdf)
- 2023 年 3 月全月 YouBike 調度車入校 1,303 次，佔全部入校車次 1.46%。[已查證] 同上，表 5-3。
- 2023/3/13 至 3/19 一週的車牌分群中，第 7 群 3 輛全是 YouBike 調度車。每輛平日入校 4.7 天、共 57 次、平均每次 33 分鐘；假日 2.0 天、共 26 次、每次 26 分鐘。[已查證] 同上，表 5-4。
- 由此換算，每輛貨車平日約入校 12 次，在校內約 6.6 小時，接近一整班。[推論]
- 常華珍論文描述臺大校內的調度模式是「將自行車運至校外的捷運站」，校內車多為學生從校外騎進來。作者未說明此描述的資料來源。[已查證，依據不明] [常華珍 2025](https://tdr.lib.ntu.edu.tw/retrieve/a24fb379-557e-41a8-a7b0-4b340ac3ee12/ntu-113-2.pdf)
- 臺大官方描述三輪車的用途是加強校內的即時調度。[已查證] [臺大永續網頁](https://sustainable.ntu.edu.tw/environment/transportation)
- 三輪車是否也跑公館、科技大樓等校外站。[未找到]

### 2.5 總務處文件與無車化對貨車的影響

- 校總區全區速限 20 km/h。問卷中超過 8 成駕駛自稱守速限。校內道路不適用道路交通管理處罰條例，駐警隊沒有實際執法權。[已查證] [無車化定稿版](https://cpo.ntu.edu.tw/001/Upload/1513/relfile/101453/257131/d076f162-82e6-403e-91aa-a424cd5f368e.pdf)
- 定稿版規劃送貨等服務性車輛依規劃路線入校，其他車停外圍。長期把道路分五層，限服務性車輛的路段建議設升降式車阻，校園分 4 個服務區。服務性車輛開放時段留待後續規劃。[已查證] 同上。
- 定稿版的 YouBike 建議分兩期。短期把人群聚集、限行人與自行車區域的站點列為「不介入調度站點」，「僅進行現場綁車與投車」，不派調度車。[已查證] 同上。
- 短期也建議取消小小福、共同南側兩站並在周邊增柱，微調凝態館、二號館、三號館、鹿鳴堂站位讓調度車好接近。[已查證] 同上。
- 長期建議取消核心區站點，在服務性車輛可行駛的路上設站，每站 20 柱以上，引導使用者到外圍借還以達成自然調度。[已查證] 同上。
- 本日快照中「臺大小小福西南側」與「臺大共同教室東南側」兩站仍在營運，短期建議尚未全部執行。[已查證快照；是否執行為推論] [臺北市 YouBike2.0 即時資料](https://tcgbusfs.blob.core.windows.net/dotapp/youbike/v2/youbike_immediate.json)
- 2026 年 5 月第 25 屆交通管理委員會通過「校總區無車化校園試辦計畫」期初報告，內容含試辦區域、時段與配套。報告本文未公開。[已查證；細節未找到] [第 25 屆第 1 次會議紀錄](https://ga.ntu.edu.tw/upload/cont_att/1188e77d-1eeb-4035-ac65-3669846aae68.pdf)
- 試辦期間 YouBike 貨車與三輪車可走哪些路、哪些時段。[未找到]
- 2020 年版交通管理要點規定校內合約廠商送貨車 30 分鐘內出場免費。YouBike 調度車是否適用。[已查證；適用性未找到] [第 19 屆第 1 次會議紀錄](https://ga.ntu.edu.tw/upload/cont_att/ac253e0c-0bb8-44a2-99d7-09fc33d433f4.pdf)

## 3. C2 站旁集中停放：名稱、目的、是否可借

### 3.1 名稱

- 「壓縮」與「解壓縮」。調度領班描述車太多時把車「拉出來集中「壓縮」在租借站旁」，缺車時再把集中的車推回車柱。[已查證，新聞] [報導者 2024/4/6](https://www.twreporter.org/a/photo-taipei-youbike-dispatcher-and-service-staff)
- 「綁車」與「投車」。出現在臺大無車化定稿版對不介入調度站點的建議。[已查證] [無車化定稿版](https://cpo.ntu.edu.tw/001/Upload/1513/relfile/101453/257131/d076f162-82e6-403e-91aa-a424cd5f368e.pdf)
- 「解綁車」。出現在微笑單車計時人員的工作內容。[已查證] [健行科大轉載職缺](https://otc.uch.edu.tw/uploads/asset/data/69d88e1f8861627b7e001ee4/21.%E5%BE%AE%E7%AC%91%E5%96%AE%E8%BB%8A%E8%82%A1%E4%BB%BD%E6%9C%89%E9%99%90%E5%85%AC%E5%8F%B8.pdf)
- 「調度區」。交通局 2022 年說 1.0 退場後騰出的空間會「優先增設2.0調度區」。[已查證] [中央社 2022/11/29](https://www.cna.com.tw/news/aloc/202211290321.aspx)
- 「調度用備用車區」。台南新營火車站旁的備用車區被區公所禁用後，尖峰調度停擺。[已查證，新聞] [聯合報 2026/6/11](https://udn.com/news/story/7326/9560486)
- 「臨時停放區」。新北交通局把「增站、增柱及劃設臨時停放區」列為現行對策。[已查證] [新北市 110 年自行研究報告](https://www.rde.ntpc.gov.tw/userfiles/1160700/files/35-%E6%96%B0%E5%8C%97%E5%B8%82%E5%85%AC%E5%85%B1%E8%87%AA%E8%A1%8C%E8%BB%8A(YouBike)%E7%A7%9F%E8%B3%83%E7%B3%BB%E7%B5%B1%E7%99%BC%E5%B1%95%E7%8F%BE%E6%B3%81%E8%88%87%E6%9C%AA%E4%BE%86%E7%99%BC%E5%B1%95.pdf)
- 「預備車」「集中停放」作為正式用語。[未找到]

### 3.2 目的

- 騰出柱位讓人還車。報導者原文寫壓縮是為了確保民眾有柱位可以還車。[已查證，新聞] [報導者 2024/4/6](https://www.twreporter.org/a/photo-taipei-youbike-dispatcher-and-service-staff)
- 預先囤車應付尖峰。同一篇提到迪化街永樂市場外早已排滿 YouBike。[已查證，新聞] 同上。
- 在貨車不能進的站點代替貨車。臺大定稿版讓人行區站點只做現場綁車與投車，不派調度車。[已查證] [無車化定稿版](https://cpo.ntu.edu.tw/001/Upload/1513/relfile/101453/257131/d076f162-82e6-403e-91aa-a424cd5f368e.pdf)
- 讓貨車裝車更快。沒有來源直接這樣寫。[未找到] 綁好的車集中在一處，貨車停靠時不必逐柱解鎖，應能縮短停靠時間。[推論]
- 國外對照：紐約 Citi Bike 的 valet 在站滿時收車、需求高時從附近存車放車，最忙的站容量可增為 2 到 3 倍。[已查證] [Lyft 官方部落格](https://www.lyft.com/blog/posts/the-math-that-ensures-you-always-get-a-citi-bike-when-you-want-it)

### 3.3 是否可借、是否計入站點數量

- 解壓縮是把集中的車推進租借樁，讓民眾借得到車。所以被壓縮在站旁的車，在推回柱內前一般人不能借。[已查證敘述；不可借為推論] [報導者 2024/4/6](https://www.twreporter.org/a/photo-taipei-youbike-dispatcher-and-service-staff)
- YouBike 2.0 還車是把車推入車位即自動完成。[已查證，新聞] [鏡週刊 2026/3/29](https://www.mirrormedia.mg/story/20260329edi018)
- 臺北市即時資料每筆只有 Quantity、available_rent_bikes、available_return_bikes 三個容量欄位，沒有柱外車輛欄位。[已查證] [開放資料欄位](https://tcgbusfs.blob.core.windows.net/dotapp/youbike/v2/youbike_immediate.json)
- 因此柱外的壓縮車不會出現在可借數，也不佔可還數。[推論]
- 本日快照中 65 個校內站共 2,496 柱，可借 1,091、可還 1,218，有 187 柱兩者都不是，佔 7.5%。例如臺大圖資系館北側 51 柱只有 25 可借、2 可還。這些柱位代表故障車、停用柱或其他狀態。[數字已查證；原因未找到] 同上。
- 臺大現場是否由人員直接把柱外車交給使用者。[未找到]

### 3.4 對模擬器的意義

- 每站可加一個「柱外緩衝」狀態。它對使用者不可見、不可借，只有調度人員能把車移進柱內或移上車。[推論]
- 觀測值若取自開放資料，只會看到柱內可借與可還。柱外緩衝要當隱藏狀態，或向微笑單車取得。[推論]
- 要決定是否保留「Quantity − 可借 − 可還」這段不可用柱位。快照中它不小。[推論]

## 4. C3 使用者行為、App 與滿站規則

### 4.1 步行距離容忍度

- 臺北 2.0 站距從 350 到 450 公尺縮短為 150 到 200 公尺。[已查證] [中央社 2022/11/29](https://www.cna.com.tw/news/aloc/202211290321.aspx)
- 新北設站原則要求新站與既有站步行距離大於 150 公尺，高需求站可豁免。[已查證] [新北市公共自行車租賃站設置及營運原則](https://www.traffic.ntpc.gov.tw/userfiles/1130901/files/%E6%96%B0%E5%8C%97%E5%B8%82%E5%85%AC%E5%85%B1%E8%87%AA%E8%A1%8C%E8%BB%8A%E7%A7%9F%E8%B3%83%E7%AB%99%E8%A8%AD%E7%BD%AE%E5%8F%8A%E7%87%9F%E9%81%8B%E5%8E%9F%E5%89%87.pdf)
- 巴黎 Vélib' 結構模型：每多走 1 公尺，使用該站的機率降 0.194%，300 m 以外降得更快；近 80% 使用來自站點 300 m 內。[已查證] [Kabra, Belavina, Girotra 2020, Management Science](https://pubsonline.informs.org/doi/fpi/10.1287/mnsc.2019.3407)
- 同研究工作論文版：中位使用者步行 186 m，只有 11.01% 使用來自 300 m 外。[已查證] [Kabra 等工作論文長版](https://www.ibisc.univ-evry.fr/~delosme/MASTERIALES/BIKE-SHARE%20SYSTEMS%20-%20ACCESSIBILITY%20AND%20AVAILABILITY%20version%20longue.pdf)
- 南京無樁共享單車情境問卷：可接受為取車步行約 4 分鐘，約 320 m。[已查證] [Nanjing 2025, arXiv:2503.14265](https://arxiv.org/pdf/2503.14265)
- 臺灣實測的 YouBike 步行容忍距離。[未找到]

### 4.2 先查 App 的比例與官方 App 功能

- 官方 App 功能列有「即時場站動態查詢」，3.1.1 版新增場站狀態圖示。App Store 評分 2.0，4,634 則評分。[已查證] [App Store 官方版](https://apps.apple.com/tw/app/youbike%E5%BE%AE%E7%AC%91%E5%96%AE%E8%BB%8A-2-0/id1483423095)
- App 地圖以紅色表示滿站、橘色表示空站。[已查證，新聞] [數位時代 友愛接力說明](https://www.bnext.com.tw/article/91914/youbike-friendship-relay-voucher)
- 預約借車功能。官方 App 功能列與官網 FAQ 標題都沒有。[未找到] [官網 FAQ](https://www.youbike.com.tw/region/taipei/faq/)
- 2019 年 Google Maps 只顯示新北與高雄的 YouBike 即時車數，不含臺北市。此資訊可能已過時。[已查證，新聞] [數位時代 2019/7/17](https://www.bnext.com.tw/article/54035/google-maps-youbike)
- 臺灣使用者騎乘前先查 App 的比例。[未找到]
- 國外對照：華府 Capital Bikeshare 2011 會員調查，72% 用過可查車輛有無的 SpotCycle App，76% 過去一個月用過線上地圖找站。[已查證] [2011 Capital Bikeshare Member Survey](https://libraryarchives.metro.net:443/DPGTL/harvested/2011-Capital-bikeshare-member-survey.pdf)

### 4.3 等候耐心

- 新北 104 年問卷：可忍受借車等候 9 分鐘，實際平均 3.9 分鐘；可忍受還車等候 7 分鐘，實際 2.2 分鐘。[已查證] [新北市 104 年自行研究報告](https://www.rde.ntpc.gov.tw/userfiles/ntpc/files/%E5%85%AC%E5%85%B1%E8%87%AA%E8%A1%8C%E8%BB%8AYouBike%E7%87%9F%E9%81%8B%E8%B3%87%E6%96%99%E5%88%86%E6%9E%90%E5%8F%8A%E7%B2%BE%E9%80%B2%E4%BD%9C%E7%82%BA(%E5%90%AB%E5%95%8F%E5%8D%B7).pdf)
- 新北 110 年報告：可忍受借車 5.65 分鐘，實際 2.05 分鐘；可忍受還車 5 分鐘，實際 0.91 分鐘。報告內調查期間前後不一致。[已查證] [新北市 110 年自行研究報告](https://www.rde.ntpc.gov.tw/userfiles/1160700/files/35-%E6%96%B0%E5%8C%97%E5%B8%82%E5%85%AC%E5%85%B1%E8%87%AA%E8%A1%8C%E8%BB%8A(YouBike)%E7%A7%9F%E8%B3%83%E7%B3%BB%E7%B5%B1%E7%99%BC%E5%B1%95%E7%8F%BE%E6%B3%81%E8%88%87%E6%9C%AA%E4%BE%86%E7%99%BC%E5%B1%95.pdf)
- 新北 111 年報告：實際平均借車等候 2.72 分鐘，可忍受 6.61 分鐘。[已查證] [新北市 111 年自行研究報告](https://www.rde.ntpc.gov.tw/userfiles/1160700/files/29_%E6%96%B0%E5%8C%97%E5%B8%82%E5%85%AC%E5%85%B1%E8%87%AA%E8%A1%8C%E8%BB%8A%EF%BC%88YouBike%EF%BC%891_0%E5%8F%8A2_0%E9%9B%99%E6%A0%B8%E5%BF%83%E6%9C%8D%E5%8B%99.pdf)
- 許聿廷、Kang、Wu 2016 用臺北 YouBike 的顯示與敘述偏好問卷，建模「是否現場等候」與「等多久」。摘要沒有數字，全文在付費牆後。[已查證存在；數值未找到] [TRR 2587 論文頁](https://scholars.lib.ntu.edu.tw/handle/123456789/438451)
- 南京情境問卷：願意原地等 5 分鐘的比例隨行程距離由 11% 升到 29%。[已查證] [arXiv:2503.14265](https://arxiv.org/pdf/2503.14265)

### 4.4 逐站嘗試、放棄與改搭

- 巴黎：缺車時「only 6.01% (±0.71%) of the demand substitutes to nearby stations」。見車率提高的效果約四分之三來自少掉的放棄。[已查證] [Kabra 等工作論文長版](https://www.ibisc.univ-evry.fr/~delosme/MASTERIALES/BIKE-SHARE%20SYSTEMS%20-%20ACCESSIBILITY%20AND%20AVAILABILITY%20version%20longue.pdf)
- 同研究的見車率定義是站內超過 5 輛車才算有車，每 2 分鐘取樣。[已查證] 同上。
- 紐約 Citi Bike 模擬的常用假設：遇空站即離開，記為失敗出發；遇滿站騎往最近的站，「Customers make at most 3 attempts」，失敗結束少於 1%。[已查證] [Jian 等 2016 WSC](https://www.informs-sim.org/wsc16papers/054.pdf)
- 台中高中生在放學借不到車時，有人放棄改走路回家。屬軼事。[已查證，新聞] [聯合報 2025/10/29](https://udn.com/news/story/7325/9102918)
- 桃園「借不到」每月次數由前年 11、12 月平均 15,484 次降到 1、2 月 11,450 次，「還不了」由 690 次降到 454 次。如何計數未說明。[已查證，新聞] [聯合報 2026](https://udn.com/news/story/7266/9585050)
- 臺灣實測的放棄比例、改搭比例、逐站嘗試次數。[未找到]

### 4.5 滿站與費率規則

- App「會員管理」中有「無位可還」，可選鄰近站還車或原站等空位，申請成功可「增加15分鐘的免費緩衝時間」。這是風傳媒 2024 年轉述官網。[已查證，新聞轉述官方] [風傳媒 2024/8/13](https://www.storm.mg/lifestyle/5221546)
- 交通局 2022 年說 1.0 的「滿站增時」免費 30 分鐘，2.0 自 2022/12/5 加回此功能。目前是 15 還是 30 分鐘有衝突。[已查證；現值未找到] [中央社 2022/11/29](https://www.cna.com.tw/news/aloc/202211290321.aspx)
- 官網 FAQ 有「如果YouBike 2.0站點無位可還，怎麼辦？」一題，但答案由網頁程式載入，讀不到。[已查證標題；內容未找到] [官網 FAQ](https://www.youbike.com.tw/region/taipei/faq/)
- 臺北市自 2024/2/28 起每次前半小時補貼 10 元，也就是前 30 分鐘免費。同站借還未超過 5 分鐘不補貼，同站還車後 10 分鐘內續借不補貼。[已查證] [臺北市公共自行車租用補貼原則](https://laws.gov.taipei/law/LawSearch/LawExport/FL088207?type=0)
- 超過 30 分鐘後，4 小時內每 30 分鐘 10 元，4 到 8 小時每 30 分鐘 20 元，8 小時以上每 30 分鐘 40 元。[已查證，新聞] [中央社 2024/2/27](https://www.cna.com.tw/news/aloc/202402270092.aspx)
- 「友愛接力」：在無位可還的站借車，或在無車可借的站還車，各得 5 元騎乘券。北北桃 2026/1/1 起試辦。[已查證，新聞] [中央社 2025/12/11](https://www.cna.com.tw/news/ahel/202512110100.aspx)
- 友愛接力限 06:00–24:00，同帳號 10 分鐘內最多 2 次，借還須不同站，2.0E 只適用借車，2026/7/1 起全台適用。[已查證，新聞] [數位時代](https://www.bnext.com.tw/article/91914/youbike-friendship-relay-voucher)
- 北北桃試辦至 2026 年 5 月底發出逾 406 萬張騎乘券，44.5 萬人參與。[已查證，新聞] [聯合報 2026](https://udn.com/news/story/7266/9585050)

### 4.6 臺北見車率

- 交通局的見車率是每站在 06:00–24:00 共 1,080 分鐘中有車的分鐘比例。全市 2023 年 5 月約 80%，2023 年 12 月起約 90%。交通局認為低於 90% 民眾會覺得難借。[已查證，新聞] [報導者數據 2024/4/1](https://www.twreporter.org/a/data-reporter-taipei-youbike-free-ride-for-the-first-30-minutes)
- 2023/7 至 2024/12 臺北每日見車率平均 90.6%，見位率平均 97.4%。[已查證] [常華珍 2025，表 1](https://tdr.lib.ntu.edu.tw/retrieve/a24fb379-557e-41a8-a7b0-4b340ac3ee12/ntu-113-2.pdf)

## 5. C4 臺大特有事實

### 5.1 站數、柱數與車數的演變

| 時間 | 範圍 | 站 | 柱 | 車 | 標籤與來源 |
|---|---|---|---|---|---|
| 2019/11 規劃 | 校內 | 54 | 986 | | [已查證] [第 18 屆臨時會](https://ga.ntu.edu.tw/upload/cont_att/fe65e58e-26dd-4924-a3b5-7a0fe8a5774e.pdf) |
| 2020/1/15 試辦 | 公館周邊含臺大 | 102 | 約 1,800 | 500 | [已查證，新聞] [數位時代 2020/4/15](https://www.bnext.com.tw/article/56270/youbike2.0) |
| 2020 年報 | 生活圈，括號內為校內 | 103（56） | 1,818（1,054） | 600 | [已查證] [總務處 2020 年報](https://ga.ntu.edu.tw/main_ch/fileRename/fileRename/2508/6857/2/0/N1-traffic.pdf) |
| 2022/8 | 校總區與水源校區 | 55 | 1,478 | 約 1,200 | [已查證] [第 21 屆第 1 次](https://sustainable.ntu.edu.tw/uploads/files/shares/Rankings/11.4.1%E6%A0%A1%E5%9C%92%E4%BA%A4%E9%80%9A%E7%AE%A1%E7%90%86%E5%A7%94%E5%93%A1%E6%9C%83%E7%AC%AC21%E5%B1%86%E7%AC%AC1%E6%AC%A1%E6%9C%83%E8%AD%B0%E7%B4%80%E9%8C%84.pdf) |
| 年份不明的年報 | 生活圈 | 115 | 2,325 | 1,200 | [已查證] [總務處年報](https://ga.ntu.edu.tw/main_ch/fileRename/fileRename/2527/7102/2/0/N1-traffic.pdf) |
| 2024/10 | 無車化計畫範圍 | 62 | 2,051 | | [已查證] [無車化定稿版](https://cpo.ntu.edu.tw/001/Upload/1513/relfile/101453/257131/d076f162-82e6-403e-91aa-a424cd5f368e.pdf) |
| 2025 論文 | 公館校區校園內 | 59 | | | [已查證] [常華珍 2025](https://tdr.lib.ntu.edu.tw/retrieve/a24fb379-557e-41a8-a7b0-4b340ac3ee12/ntu-113-2.pdf) |
| 2026 網頁 | 公館與科技大樓生活圈 | 136 | 約 4,233 | 約 2,500 | [已查證] [臺大永續網頁](https://sustainable.ntu.edu.tw/environment/transportation) |
| 2026/12/2 11:52 快照 | 編號 500119 且名稱含臺大 | 65 | 2,496 | 可借 1,091 | [已查證] [即時資料](https://tcgbusfs.blob.core.windows.net/dotapp/youbike/v2/youbike_immediate.json) |

- 快照的 65 站中，水源舍區 A、B、C 棟、卓越研究大樓、水源修齊會館、檔案展示館 6 站在水源校區，其餘 59 站在校總區，與 2025 論文的 59 站一致。[站名已查證；校區歸屬為推論]
- 另有 14 站名稱含臺大但編號為 500101，位於長興街宿舍、癌醫中心等校區周邊，共 454 柱。[已查證] 同上。
- 各來源的範圍定義不同，站數不能直接相比。[推論]

### 5.2 尖峰型態

- 臺大節次：0 節 7:10 起，1 節 8:10–9:00，之後每節 50 分鐘、下課 10 分鐘；2、3 節之間與 7、8 節之間休息 20 分鐘；10 節 17:30–18:20，夜間 A 到 D 節至 22:00。[已查證，第三方轉載] [臺藝大轉載之臺大節次說明](https://gec.ntua.edu.tw/upfiles/SBF1/%E5%8F%B0%E5%A4%A7%E4%B8%8A%E8%AA%B2%E7%AF%80%E6%AC%A1%E4%BB%A3%E8%99%9F%E5%8F%8A%E9%80%9A%E8%AD%98%E6%A0%A1%E9%9A%9B%E9%81%B8%E8%AA%B2%E8%AA%AA%E6%98%8E.pdf)
- 公開資料中針對臺大 YouBike 每節下課尖峰的分析。[未找到]
- 本日週三 11:52 是第 4 節上課中。水源舍區 A、B、C 棟、大一女舍北側、卓越研究大樓、水源修齊會館 0 車；總圖書館西南側、思亮館東南側、工綜館南側、社科院西側、第一活動中心西南側、博理館西側與東側 0 空位。[已查證快照] [即時資料](https://tcgbusfs.blob.core.windows.net/dotapp/youbike/v2/youbike_immediate.json)
- 這符合早上宿舍往教學區的單向流動。單一快照不代表常態。[推論]
- 報導者依大數據分析指出，臺大周邊是臺北市租借量最大的區域。2024 年 2 到 3 月，臺大校內及周邊見車率波動最大。[已查證，新聞] [報導者 2024/4/6](https://www.twreporter.org/a/photo-taipei-youbike-dispatcher-and-service-staff)、[報導者數據 2024/4/1](https://www.twreporter.org/a/data-reporter-taipei-youbike-free-ride-for-the-first-30-minutes)
- 無車化定稿版的校內汽車尖峰是進場 8–9 時、出場 17–18 時，在校車數尖峰 13–14 時。這是汽車，不是 YouBike。[已查證] [無車化定稿版](https://cpo.ntu.edu.tw/001/Upload/1513/relfile/101453/257131/d076f162-82e6-403e-91aa-a424cd5f368e.pdf)
- 公聽會口頭報告：校內自行車尖峰行駛量約 6,000 輛，校內自行車總數約 29,000 輛。非報告正文。[已查證，口頭數據] 同上。

### 5.3 缺車的官方與新聞紀錄

- 無車化定稿版寫明校內站點經常無車可借或無位可還，長久以來是調度瓶頸。[已查證] [無車化定稿版](https://cpo.ntu.edu.tw/001/Upload/1513/relfile/101453/257131/d076f162-82e6-403e-91aa-a424cd5f368e.pdf)
- 2022 年委員會決議請總務處評估委託學者調查周邊站點尖峰柱位使用與無車可借問題。[已查證] [第 21 屆第 1 次](https://sustainable.ntu.edu.tw/uploads/files/shares/Rankings/11.4.1%E6%A0%A1%E5%9C%92%E4%BA%A4%E9%80%9A%E7%AE%A1%E7%90%86%E5%A7%94%E5%93%A1%E6%9C%83%E7%AC%AC21%E5%B1%86%E7%AC%AC1%E6%AC%A1%E6%9C%83%E8%AD%B0%E7%B4%80%E9%8C%84.pdf)
- 2023 年 5 月委員會聽取「臺大生活圈 Youbike2.0 站點現況調查與改善建議報告」，含站點設置、車輛調度、使用率與滿意度。紀錄只寫請事務組提供資料，報告未公開。[已查證存在；內容未找到] [第 22 屆第 1 次](https://ga.ntu.edu.tw/upload/cont_att/7bf6d9e6-42e2-4144-8dc5-dc0fb25f91de.pdf)
- 常華珍論文發現前 30 分鐘免費對臺大站的效果 0.019 不顯著，其他大學周邊為 0.104，並歸因於校內調度。[已查證] [常華珍 2025](https://tdr.lib.ntu.edu.tw/retrieve/a24fb379-557e-41a8-a7b0-4b340ac3ee12/ntu-113-2.pdf)

### 5.4 調查、論文與補貼

- 2020 年第三方調查整體滿意度 82.47%，83.62% 認為對校園交通有正面影響。[已查證] [總務處 2020 年報](https://ga.ntu.edu.tw/main_ch/fileRename/fileRename/2508/6857/2/0/N1-traffic.pdf)
- 2022 年調查校內設置 YouBike2.0 滿意度 68%、接受度 88%。[已查證] [第 21 屆第 1 次](https://sustainable.ntu.edu.tw/uploads/files/shares/Rankings/11.4.1%E6%A0%A1%E5%9C%92%E4%BA%A4%E9%80%9A%E7%AE%A1%E7%90%86%E5%A7%94%E5%93%A1%E6%9C%83%E7%AC%AC21%E5%B1%86%E7%AC%AC1%E6%AC%A1%E6%9C%83%E8%AD%B0%E7%B4%80%E9%8C%84.pdf)
- 無車化問卷：校內移動以私有自行車最多，其次是步行與公共自行車。[已查證] [無車化定稿版](https://cpo.ntu.edu.tw/001/Upload/1513/relfile/101453/257131/d076f162-82e6-403e-91aa-a424cd5f368e.pdf)
- 110 學年新生自行車辦證率下降，大學部由 81.9% 降到 68.24%。[已查證] [總務處年報](https://ga.ntu.edu.tw/main_ch/fileRename/fileRename/2527/7102/2/0/N1-traffic.pdf)
- 簡捷 2023 臺大土木碩論用流量反推校園單車起訖矩陣，含共享單車替代率，全文未授權公開。[已查證存在；結果未找到] [臺大學術典藏](https://tdr.lib.ntu.edu.tw/handle/123456789/89926)
- 陳靖昇 2016 臺大土木碩論做考量站上需求的動態調度，案例為中正、大安區，全文未授權公開。[已查證存在；參數未找到] [臺大學術典藏](https://tdr.lib.ntu.edu.tw/handle/123456789/49434)
- 臺大學生半年騎乘消費滿 500 元，學校儲值 100 元；單次超過 55 元或超過 4 小時不計，只計臺北市站點。[已查證] [補貼方案 Q&A](https://ga.ntu.edu.tw/main_ch/fileRename/fileRename/2490/7124/2/0/Youbike2.0%E9%A8%8E%E4%B9%98%E8%A3%9C%E8%B2%BC%E6%96%B9%E6%A1%88Q&A1120901.pdf)

## 6. 模擬器行為參數

| 參數 | 目前最佳數值 | 來源與標籤 | 對臺大的可移植性 |
|---|---|---|---|
| 步行容忍距離 | 站距設計 150–200 m；需求在 300 m 內，每公尺降 0.194%，中位步行 186 m；換站可接受約 4 分鐘、320 m | [中央社 2022](https://www.cna.com.tw/news/aloc/202211290321.aspx) [已查證]；[Kabra 2020](https://pubsonline.informs.org/doi/fpi/10.1287/mnsc.2019.3407) [已查證]；[南京](https://arxiv.org/pdf/2503.14265) [已查證] | 中。臺大站更密，校內站距常不到 150 m，遞減形狀可沿用，絕對值需校內調查 [推論] |
| 先查 App 比例 | 臺灣無資料；華府 2011 年 72% 用過 App、76% 一個月內用過地圖 | [CaBi 2011](https://libraryarchives.metro.net:443/DPGTL/harvested/2011-Capital-bikeshare-member-survey.pdf) [已查證]；臺灣 [未找到] | 低。年代與城市不同；臺大學生多用手機，比例可能更高，建議當可調參數 0.5–0.9 [推論] |
| 等候耐心 | 可忍受借車 5.65–9 分鐘、還車 5–7 分鐘；實際平均 2–4 分鐘 | [新北 104](https://www.rde.ntpc.gov.tw/userfiles/ntpc/files/%E5%85%AC%E5%85%B1%E8%87%AA%E8%A1%8C%E8%BB%8AYouBike%E7%87%9F%E9%81%8B%E8%B3%87%E6%96%99%E5%88%86%E6%9E%90%E5%8F%8A%E7%B2%BE%E9%80%B2%E4%BD%9C%E7%82%BA(%E5%90%AB%E5%95%8F%E5%8D%B7).pdf)、[新北 110](https://www.rde.ntpc.gov.tw/userfiles/1160700/files/35-%E6%96%B0%E5%8C%97%E5%B8%82%E5%85%AC%E5%85%B1%E8%87%AA%E8%A1%8C%E8%BB%8A(YouBike)%E7%A7%9F%E8%B3%83%E7%B3%BB%E7%B5%B1%E7%99%BC%E5%B1%95%E7%8F%BE%E6%B3%81%E8%88%87%E6%9C%AA%E4%BE%86%E7%99%BC%E5%B1%95.pdf)、[新北 111](https://www.rde.ntpc.gov.tw/userfiles/1160700/files/29_%E6%96%B0%E5%8C%97%E5%B8%82%E5%85%AC%E5%85%B1%E8%87%AA%E8%A1%8C%E8%BB%8A%EF%BC%88YouBike%EF%BC%891_0%E5%8F%8A2_0%E9%9B%99%E6%A0%B8%E5%BF%83%E6%9C%8D%E5%8B%99.pdf) [已查證] | 中。同為 YouBike 但屬一般市民的敘述偏好；下課只有 10 分鐘，學生耐心可能更短 [推論] |
| 放棄比例 | 缺車需求只有約 6% 轉到鄰站，其餘多為流失；模擬慣例為空站即離開、滿站最多試 3 站 | [Kabra 工作論文](https://www.ibisc.univ-evry.fr/~delosme/MASTERIALES/BIKE-SHARE%20SYSTEMS%20-%20ACCESSIBILITY%20AND%20AVAILABILITY%20version%20longue.pdf) [已查證]；[Jian 2016](https://www.informs-sim.org/wsc16papers/054.pdf) [已查證] | 低到中。巴黎站距約 300 m；臺大站距短，換站比例應較高 [推論] |
| 調度車載量 | 電輔三輪 7 輛；貨車為 3.5 噸，載量未知，國外輕型貨車 20 輛、廂型車 15–20 輛 | [臺大永續](https://sustainable.ntu.edu.tw/environment/transportation) [已查證]；[桃園職缺](https://careercenter.ncu.edu.tw/storage/files/2024-12-18T10:14:54+08:00/YouBike%E5%BE%AE%E7%AC%91%E5%96%AE%E8%BB%8A_%E6%A1%83%E5%9C%92%E5%9C%B0%E5%8D%80%E6%8B%9B%E5%8B%9F_%E5%85%A8%E8%81%B7.pdf) [已查證]；[Raviv 2013](https://www.eng.tau.ac.il/~tzur/Bike%20Sharing%202013.pdf) [已查證]；YouBike 貨車載量 [未找到] | 三輪高，直接是臺大的車；貨車載量低，需問微笑單車 |
| 每輛裝卸時間 | 建模常用 1 分鐘／輛；臺大貨車每次入校平均停留 26–33 分鐘 | Raviv 原文寫「loading and unloading times were set to be 1 min/bicycle」，屬假設 [已查證]；[無車化定稿版](https://cpo.ntu.edu.tw/001/Upload/1513/relfile/101453/257131/d076f162-82e6-403e-91aa-a424cd5f368e.pdf) [已查證]；YouBike 實測 [未找到] | 中。停留時間含多站與移動，不能直接除以車數 [推論] |
| 校內車速 | 速限 20 km/h；三輪極速 20 km/h | [無車化定稿版](https://cpo.ntu.edu.tw/001/Upload/1513/relfile/101453/257131/d076f162-82e6-403e-91aa-a424cd5f368e.pdf)、[臺大永續](https://sustainable.ntu.edu.tw/environment/transportation) [已查證]；實際平均車速 [未找到] | 高為上限。下課人潮時平均速度應遠低於 20 km/h，建議 8–15 km/h 做敏感度分析 [推論] |
| 調度車隊規模 | 臺北市每日約 40.6 輛貨車、281.6 人；臺大 2023 年觀測 3 輛貨車常駐，2025 年加 6 輛三輪 | [常華珍 2025](https://tdr.lib.ntu.edu.tw/retrieve/a24fb379-557e-41a8-a7b0-4b340ac3ee12/ntu-113-2.pdf)、[無車化定稿版](https://cpo.ntu.edu.tw/001/Upload/1513/relfile/101453/257131/d076f162-82e6-403e-91aa-a424cd5f368e.pdf)、[臺大永續](https://sustainable.ntu.edu.tw/en/environment/transportation) [已查證] | 中。3 輛是一週車牌分群結果，不是全部服務臺大的車 [推論] |
| 調度觸發 | 交通局視 30 分鐘無車為需注意；見車率目標約 90% | [報導者數據](https://www.twreporter.org/a/data-reporter-taipei-youbike-free-ride-for-the-first-30-minutes) [已查證，新聞] | 中。可當獎勵函數或基準策略的門檻 [推論] |
| 不可用柱位比例 | 快照中 7.5% 柱位既不可借也不可還 | [即時資料](https://tcgbusfs.blob.core.windows.net/dotapp/youbike/v2/youbike_immediate.json) [已查證，單一快照] | 高。直接來自臺大站，但需多時點確認 [推論] |

## 7. 只有人能回答的問題

1. 問微笑單車：服務臺大的貨車與三輪車各幾輛、班別、是否也跑公館與科技大樓站？這決定模擬器的車隊大小與動作範圍。
2. 問微笑單車：3.5 噸貨車實際載幾輛 YouBike 2.0？每輛上下車、解鎖與綁車各要幾秒？這決定轉移時間與每步能移動的車數。
3. 問微笑單車：壓縮或綁在站旁的車是否計入 available_rent_bikes？使用者能否經人員協助借走？這決定柱外緩衝要不要建成隱藏狀態。
4. 問微笑單車或交通局：Quantity 減可借再減可還的差額代表什麼，故障車、停用柱還是 2.0E？快照中佔 7.5%，影響每站有效容量。
5. 問微笑單車客服：目前「無位可還」給 15 還是 30 分鐘？每趟能申請幾次？這決定滿站時使用者的還車行為與費用。
6. 問交通局：契約中的調度 KPI 與罰則，例如無車多久算違約、見車率目標？這可以直接變成獎勵函數或限制條件。
7. 問總務處事務組：無車化試辦期間 YouBike 貨車與三輪車可走的路線與時段，以及「不介入調度站點」名單？這決定路網上哪些邊與站點可以被調度車拜訪。
8. 問總務處事務組：能否提供 2023 年「臺大生活圈 Youbike2.0 站點現況調查與改善建議報告」？其中的使用率、滿意度與調度分析是唯一的臺大專屬行為資料。
9. 問交通局或微笑單車：能否取得臺大站逐筆借還紀錄或分鐘級歷史站況？開放資料只有即時值，校準需求需要歷史資料。
10. 問許聿廷教授：2016 年 TRR 論文中願意現場等候的比例與等候時間分布？這是臺北 YouBike 專屬的等候耐心數據，教授也主持無車化計畫。
11. 團隊自己對臺大學生做簡短問卷：騎前是否先查 App、下課時願走幾公尺換站、遇空站或滿站會怎麼做？這三個比例目前都沒有臺灣數據。
12. 問微笑單車：臺大站在下課尖峰是否派現場人員做壓縮與投車？若有，模擬器需要一種「駐站人員」動作，與貨車分開建模。
