# Block-based Windowed Space-Saving for Recent Top-k Flow Monitoring
## Accuracy, Certification, and Resource Trade-offs

> **課程**：軟體定義網路及網路功能虛擬化（SDNFV）期末專題  
> **組員**：Akhilesh1004（學號待補）、何錦鵬（學號待補）、李曄（學號待補）  
> **版本狀態**：最終整合版（2026-12-10；已同步 `main` 分支 `b23039e`，全面整合實體機 Linux 受限 Container 唯一正式 run `20261207T151750Z-dbe7258` 之 Part 3 完整 6 預算 Periodic Sensitivity 1,728 列、5 種 Challenging Workloads 2,160 列、因素 Sweep、補充實驗 A3／A4／A6、MAWI 真實 Trace A5、實體機 Batch-timed Benchmark 與 16 項 Correctness Audit；保留組員學號待補）

---

## 摘要

在高速網路流量監控中，量測節點的計數器（Counter）記憶體往往高度受限，且熱門 Flow 會隨時間劇烈變動；維運系統需要即時掌握「最近一段時間」內最熱門的前 $k$ 條 Flow，而非開機以來的歷史累積排名。經典的 Space-Saving 演算法（Metwally et al., ICDT 2005）雖可在極小空間內以確定性頻率誤差界追蹤整個資料流的 Top-k 熱門項目，但因累積全部歷史封包且無法直接扣除過期流量，在流量分布改變後會受到舊歷史汙染而難以及時反映近期熱門 Flow。

本專題在封包串流情境下，以「最近 $W$ 筆封包（count-based sliding window）」作為近期視窗之可控近似，於固定計數器預算 $M$ 下完成：(1) ICDT 2005 Figure 6 之方法對齊部分重現（Space-Saving vs. CountSketch）；(2) Space-Saving 計數器預算敏感度實驗；(3) **Block-based Windowed Space-Saving** 之系統性評估，在實體 Linux 主機（Intel Core i7-12700KF）受限 Docker Container 內（`--network none`、唯讀原始碼）一次跑完全部實驗階段，對比 Cumulative、Periodic-Reset、Naive Block Merge 與 Bound-Aware Block Merge（$B \in \{2, 4, 8\}$）於 **4 種原始情境、5 種預先登記 Challenging Workloads、因素 Sweep、切換間隔（A3）、Block 邊界（A4）、8 個查詢相位（A6）、MAWI 真實封包 Trace（A5）與 Batch-timed Benchmark** 的表現。

實證結果顯示：**Block-based 的核心價值不在於「整體 Recall 總是較高」，而在於「任何 Block 邊界都能看到完整的最近 $W$ 筆封包」**。在熱門 Flow 會在一個 $W$ 內更替的情境（`switching`、`burst`、`repeated`、`neartie`）中，Block-based 在 $M \ge 1,600$ 時整體平均領先 Periodic-Reset `+6.8` 到 `+10.0` 個百分點（pp，9/9 配對勝），非對齊查詢平均領先約 `+16` 到 `+20 pp`；在 **MAWI 真實 Trace（A5）**非對齊查詢中，Block（$M/B \ge 200$）於全部 60 個設定 5/5 全勝 Periodic-Reset（5-tuple 領先 `+19.3` 到 `+26.9 pp`，來源位址領先 `+10.1` 到 `+10.7 pp`）。然而高基數＋低記憶體（`highcard`，$M=400$）時大 $B$ 顯著落後 Periodic（`−10` 到 `−28 pp`）。此外，Bound-Aware 雖在 44,078 次認證查詢中達成 **100% 集合正確性**且全體實驗 **0 次頻率界限違規**，但因未追蹤區塊保守上界會膨脹短命熱門 Flow 的區間中點，在 `switching`、`burst` 與 MAWI 真實 Trace 上準確率反而不如 Naive（5-tuple $M=400, B=8$ 低 `11.8 pp`），查詢延遲亦為 Naive 的 `1.5–2.1×`，故**不建議預設使用，僅在需要形式認證時選用**。最後，Batch Benchmark 推翻了舊逐筆計時（每封包多 `11.8–14.1 ns` 且反轉排序）的誤差：Block 與 Periodic 的更新成本同等級，兩者皆比 Cumulative 慢 `13–26%`。

---

## 第 1 章：緒論與研究問題

### 1.1 研究背景與動機
在 SDN/NFV 網路量測、流量工程（如 Elephant Flow 動態識別與路徑重導）、突發擁塞緩解以及異常／DDoS 源頭偵測等場景中，控制器關心的是「**最近一段時間**內誰正在消耗頻寬」，而非自系統啟動以來的長期累積總量。若一條過去曾經龐大的 Flow 早已結束，歷史累積排名仍會長期將其列於前茅，導致即時流量調度與異常判斷失真；反之，若直接以精確滑動視窗（FIFO 佇列搭配完整雜湊表）紀錄所有出現過的 Flow，記憶體開銷會隨視窗長度 $W$ 與活躍 Flow 數膨脹，難以部署於計數器資源受限的網路節點。

經典的 **Space-Saving** 演算法雖能以固定且極小的計數器預算 $M$ 提供確定性頻率誤差界 $[c-e,\, c]$，但其結構本質是單調累加整段歷史，缺乏時間或視窗維度，無法在不破壞誤差界的前提下扣除已過期封包。因此，當網路流量分布發生切換時，舊熱門 Flow 累積的高計數會長期佔據排行榜（歷史汙染），使新竄起的近期熱門 Flow 難以及時進入 Top-k。為突破此限制，本專題提出以 **Block-based Windowed Space-Saving** 處理「最近 $W$ 筆封包（count-based sliding window）」作為近期時間視窗之可控近似（兩者語義差異詳見第 2.3 節與第 6 章），並透過切分區塊與整塊淘汰來追蹤近期 Top-k。

在整體研究脈絡上，本專題分為三個遞進部分：**Part 1** 先重現 ICDT 2005 Figure 6 以驗證自建 Space-Saving 實作並釐清其於高偏度流量下的空間優勢；**Part 2** 進一步量測單一摘要於不同計數器預算 $M$ 下的準確度轉折點；最後 **Part 3** 針對原始演算法無法遺忘歷史的缺陷，系統性比較 Cumulative、Periodic-Reset、Naive Block Merge 與 Bound-Aware Block Merge 在準確率、可認證性、偵測延遲、記憶體與處理成本上的設計優缺點。（註：本專題經與助教確認聚焦於 Sliding Window 近期 Top-k，不包含早期門檻告警方向。）

### 1.2 核心研究問題
> **Under a fixed counter budget, how do block granularity and summary aggregation strategies affect the accuracy, certifiability, detection delay, and processing overhead of recent Top-k flow monitoring?**
>
> 在固定計數器預算（$M$）下，區塊切分粒度（$B$）與摘要合併策略，會如何影響近期熱門 Flow 偵測的**準確率、結果可認證性、偵測延遲及執行成本**？

細分為五項實證研究子問題（RQ1–RQ5）：
- **RQ1**：Block-based 是否比 Cumulative 和 Periodic-Reset 更能追蹤近期 Top-k？優勢在什麼條件下成立或失效？
- **RQ2**：在固定 Counter 預算 $M$ 下，區塊數 $B \in \{2, 4, 8\}$ 如何影響準確度與查詢粒度？
- **RQ3**：Bound-Aware Merge 相較 Naive Merge 的準確率得失、機制成因、認證健全性與查詢成本為何？
- **RQ4**：四種方法在無計時器偏差（Batch-timed）下的 Update／Query 時間與記憶體成本為何？
- **RQ5**：既然 Periodic-Reset 在視窗邊界已經很準，實務上何時還需要 Block-based？

### 1.3 專題三大組成與內容定位

| 組成部分 | 實驗與實作內容 | 在專題中之角色 |
| --- | --- | --- |
| **Part 1 · 原論文部分重現** | ICDT 2005 Figure 6：Space-Saving vs. CountSketch，Zipf $\alpha \in [0, 3]$ 之 Precision / Recall / Runtime / Memory | 演算法基礎 |
| **Part 2 · 參數敏感度補充** | Space-Saving Counter Budget Sensitivity：$\alpha$-specific 配置 vs. 固定 $M \in \{500, 1\text{K}, 2\text{K}, 4\text{K}, 8\text{K}, 10\text{K}\}$ | 資源行為補充 |
| **Part 3 · 主要研究延伸** | Block-based Windowed Space-Saving：於實體機受限 Docker Container 完成 9 種合成情境（原 4 情境 1,728 列＋5 種 Challenging Workloads 2,160 列）、因素 Sweep、補充實驗 A3／A4／A6、MAWI 真實 Trace（A5）、Batch Benchmark 與 16 項 Correctness Audit | **核心研究** |

---

## 第 2 章：文獻回顧與方法定位

### 2.1 相關研究比較
滑動視窗 Top-k 與近期 Heavy Hitter 監控在資料流與網路量測領域已有豐富前人研究。下表整理本專題對照的核心文獻與關鍵差異（註：除 Homem & Carvalho 2011 已精讀全文對照外，其餘相關文獻目前僅核對書目資料與摘要，見第 6 章限制 10）：

| 相關文獻 | 任務與核心機制 | 與本專題實作之關鍵差異 |
| --- | --- | --- |
| **Metwally et al. (ICDT 2005)**<br>*Efficient Computation of Frequent and Top-k Elements in Data Streams* | 提出 Space-Saving 與 Stream-Summary 結構，提供確定性頻率誤差界 $[c-e, c]$ 與 Top-k 檢查條件。 | 本專題 Part 1 為獨立方法對齊的部分重現（未實作 Probabilistic-InPlace，部分參數為專案自選）；Part 3 將其延伸至區塊式近期視窗。 |
| **Homem & Carvalho (Evolving Systems 2011)**<br>*Finding Top-k Elements in a Time-Sliding Window* | 基於 Filtered Space-Saving（FSS）提出 **FSP**（分區）與 **FSW**（時間直方圖）演算法處理時間滑動視窗 Top-k。 | 本專題保留原始 Space-Saving、採用封包計數視窗與 Ring Buffer 整塊淘汰，**並非 FSW（亦非 FSP）的完整重現**。 |
| **Agarwal et al. (ACM TODS 2013)**<br>*Mergeable Summaries* | 形式化定義摘要可合併性，並證明 Misra-Gries 與 Space-Saving 之等價性與重壓縮誤差界。 | 本專題於查詢階段對 $B$ 份獨立區塊摘要做保守上下界加總，未提出新的重壓縮可合併摘要定理。 |
| **Song et al. (Information Sciences 2019)**<br>*Floating Top-k* | 採用隨機層級與緊湊元組池，支援查詢當下指定任意視窗長度。 | 本專題為固定封包數視窗 $W$ 且僅支援區塊邊界對齊查詢，非任意視窗方案（未作為已實作 Baseline）。 |
| **Ben Basat et al. (INFOCOM 2016; CoNEXT 2018 / ToN 2022)**<br>*Memento* 等 | 針對網路監控之線上滑動視窗門檻型 Heavy Hitter / HHH 監測，強調即時偵測與常數時間點查詢。 | 任務輸出為門檻型 Heavy Hitter 而非固定 $k$ 之 Top-k 排名與成員認證，任務定義不同（未作為已實作 Baseline）。 |
| **Han et al. (Computer Networks 2025)**<br>*Expiration Filter* | 面向資源受限硬體交換器，結合小流過濾與單筆過期紀錄自清理機制。 | 本專題為 CPU 軟體原型並採整塊淘汰，無交換器線速效能宣稱（未作為已實作 Baseline）。 |

### 2.2 FSP、FSW 與本專題方法之逐項對照

| 比較項目 | 論文 FSP（2011, Sec. 3） | 論文 FSW（2011, Sec. 4） | 本專題方法（`BlockWindowedSpaceSaving`） |
| --- | --- | --- | --- |
| **底層演算法** | Filtered Space-Saving（FSS，具雜湊過濾器） | Filtered Space-Saving（FSS，具雜湊過濾器） | **原始 Space-Saving**（無雜湊過濾器） |
| **視窗定義** | **時間視窗**（多個時間子視窗） | **時間視窗**（多個時間子視窗） | **封包計數視窗**（最近 $W$ 筆封包，均分為 $B$ 區塊） |
| **資料保存結構** | 分區列表、活動監控列表、合併資訊與過濾器 | 每個監控項目與雜湊過濾器各保存一組**時間直方圖** | 長度為 $B$ 的 Ring Buffer，每槽保存一份獨立 `SpaceSaving(M/B)` |
| **資料更新方式** | 更新活動分區（論文亦描述維護全域列表） | 更新對應項目或過濾器之直方圖桶 | 僅更新當前槽位 `blocks_[current_slot_]` |
| **資料過期機制** | 移除過期分區對總計數之貢獻 | 輪替直方圖桶、批次扣除過期貢獻並重排監控列表 | **整塊淘汰**：新區塊開始時以新 `SpaceSaving(M/B)` 直接覆寫最舊區塊 |
| **查詢與保證方式** | 合併分區或直接查詢全域列表 | 由持續維護之監控列表直接取得結果 | **僅於區塊邊界查詢**，合併跨區塊保守上下界並進行嚴格成員／順序認證 |
| **主要成本來源** | 分區列表、合併維護與更新 | 時間直方圖空間、過期批次扣除與重排序 | 多份摘要常駐空間、查詢時聯集合併與排序 |

### 2.3 重要定位聲明：為何本專案「不是完整重現 FSW」
本專題參考 Homem & Carvalho (2011) 作為近期 Top-k 滑動視窗之研究動機與設計參照，但**嚴格區分本實作與 FSW／FSP 的邊界，不宣稱本專題為 FSW 的完整重現**：

1. **底層演算法與資料結構不同**：FSW 建立在帶有雜湊過濾器的 FSS 上，且需維護細粒度的時間直方圖；本專題採用無過濾器的原始 Space-Saving 搭配 Ring Buffer 區塊管理。
2. **視窗語義不可直接等同**：FSW 針對**時間視窗**，本專題針對**封包計數視窗（最近 $W$ 筆封包）**；當封包到達速率隨時間劇烈變化時，兩者所涵蓋之區間意義並不相同（例如在真實 MAWI Trace 上 $W=100,000$ 封包僅對應約 `0.2 秒`）。
3. **過期與查詢策略不同**：本專題不維護全域即時排序結構，也不做逐筆或直方圖桶扣減，而是犧牲任意時刻查詢彈性（限定於區塊邊界查詢）以換取單純的更新路徑與明確的區塊過期。
4. **理論保證不可直接搬用**：FSW 的誤差與正確性定理依賴其過濾器與直方圖更新規則，因此**不能直接套用 FSW 定理作為本專題的正確性證明**；本專題的保證完全建立於各獨立區塊的 Space-Saving 上下界疊加推導、Exact Sliding Window 差分驗證、性質測試與可手算案例之上。

> **研究定位總結**：本專題不宣稱首次提出 Sliding Window、區塊淘汰、摘要合併或 Space-Saving 頻率上下界，而是定位為課程中之**演算法整合實作、方法組合與受控實驗分析**，重點在於量化固定計數器預算下不同切分粒度與合併策略的取捨。

---

## 第 3 章：方法設計與系統實作

### 3.1 Part 1 與 Part 2：原論文部分重現之實作界線
- **Space-Saving**：參考 Cormode `frequent-items` 的 LCU（Linked-Group）設計以 C++17 獨立實作，使用預配置 `Element`／`Bucket` 陣列與長度為 `3*capacity + 1` 的鏈結雜湊表（SplitMix64），嚴格依估計值 `count`（而非 `count - error`）挑選最小計數項目進行替換。
- **CountSketch**：實作 $d=7$ 列、寬度 $w=8192$ 之簽名雜湊陣列，採用 64-bit 乘法移位雜湊與 Hoare median-of-three 選取中位數，搭配固定容量 $k$ 之候選群組結構。
- **與原論文 Figure 6 之差異交代**：本專題未實作 Probabilistic-InPlace；保留原論文 $N=10^7$、$k=100$、$\alpha \in \{0, 0.5, 1, 1.5, 2, 2.5, 3\}$，但字母表 $A=10,000$、Vose's Alias Table IID Zipf 生成器、隨機種子與 CountSketch `7×8192` 維度皆為專案自選參數。在 Space-Saving 的 $\alpha$-specific 政策下，**$\alpha < 1$ 因 UCSB TR 2005-23 Theorem 7 公式不適用而保守退回全字母表（$M = 10,000$），$\alpha = 1.0$ 亦因公式計算值（$\approx 108,964.6$）超過 $A = 10,000$ 而截斷為全字母表**，故 $\alpha \le 1.0$ 皆為全字母表精確計數，並非等記憶體比較；此外須注意 Theorem 7 係建立於**無雜訊 Zipf 頻率模型（noiseless Zipf）**之上，有限 IID 隨機樣本仍可能偏離理論分布。在 $\alpha = 1.5$ 時 Space-Saving 仍需 $5,969$ 個計數器（常駐空間 `764,168 B`，約 `764.2 KB`，大於 `7×8192` CountSketch 的 `471,304 B`，約 `471.3 KB`），至 $\alpha \ge 2.0$ 方於空間上勝過 CountSketch。

### 3.2 Part 3：Block-based Windowed Space-Saving
原始 Space-Saving 的計數器只增不減、且未記錄單筆封包之到達次序，若直接對單一摘要扣減過期封包，將破壞其「被踢出項目之誤差上界由最小計數 `min_count` 保護」的確定性保證。為在有限記憶體下遺忘過期歷史而不更動底層演算法結構，本專題採用以區塊為單位的整塊淘汰設計：

給定視窗長度 $W$（封包數）、區塊數量 $B$ 與總計數器預算 $M$（要求 $W \bmod B = 0$ 且 $M \bmod B = 0$）：
- 每個區塊負責連續且互不重疊的 $W/B$ 筆封包，平分得到 $M/B$ 個 Space-Saving 計數器。
- 以長度為 $B$ 的 Ring Buffer 維護摘要。每當當前區塊收滿 $W/B$ 筆封包後，下一筆封包觸發槽位輪替，直接以新配置的 `SpaceSaving(M/B)` 覆寫最舊槽位，達到整塊過期淘汰。
- **區塊邊界查詢限制（Block-aligned Query）**：僅當已處理封包數 $t \ge W$ 且 $t \bmod (W/B) = 0$（代表 $B$ 個槽位皆恰有 $W/B$ 筆完整資料）時才允許查詢（`ready() == true`）；其餘中間位置一律拒絕查詢，確保回傳結果精確對應最近 $W$ 筆封包。

```mermaid
flowchart LR
    A["封包流入 (Flow ID)"] --> B["更新當前區塊 blocks_[current_slot_]"]
    B --> C{"當前區塊已滿 W/B 筆?"}
    C -- 否 --> A
    C -- 是 --> D["下一筆到來時輪替槽位，整塊淘汰最舊摘要並重建 SpaceSaving(M/B)"]
    D --> E{"t >= W 且 t mod (W/B) == 0?"}
    E -- 否 --> F["拒絕查詢 (ready() == false)"]
    E -- 是 --> G["跨區塊合併上下界 [L(x), U(x)] 與 U_unseen"]
    G --> H["依中點排序取 Top-k，並驗證嚴格成員與順序認證"]
```

### 3.3 保守頻率上下界合併與嚴格認證機制
在每個合法查詢點，對於區塊 $b \in \{1, \dots, B\}$ 與任意項目 $x$，單區塊之保守頻率區間 $[L_b(x), U_b(x)]$ 定義如下：

$$
(L_b(x),\, U_b(x)) =
\begin{cases}
(c_b(x) - e_b(x),\; c_b(x)), & \text{若 } x \text{ 在區塊 } b \text{ 摘要中} \\
(0,\; \min_b), & \text{若 } x \text{ 不在區塊 } b \text{ 且該摘要已滿} \\
(0,\; 0), & \text{若 } x \text{ 不在區塊 } b \text{ 且該摘要未滿}
\end{cases}
$$

因各區塊涵蓋互不重疊的封包區段，項目 $x$ 在最近 $W$ 筆封包內的真實頻率 $f_W(x)$ 必然滿足：

$$
L(x) = \sum_{b=1}^{B} L_b(x) \;\le\; f_W(x) \;\le\; \sum_{b=1}^{B} U_b(x) = U(x)
$$

對於**完全未出現在任何區塊摘要中**的未見項目，其保守頻率上界為：

$$
U_{\text{unseen}} = \sum_{b:\,\text{full}} \min_b
$$

- **候選排序（點估計）**：對所有出現在候選聯集中的項目，依區間中點 $\hat{f}(x) = L(x) + \lfloor (U(x) - L(x))/2 \rfloor$ 由大到小選出前 $k$ 名集合 $S$（中點僅用於排序估計，不代表保證）。
- **嚴格成員認證（Top-k Membership Certification）**：若 $|S| = k$，當且僅當以下**嚴格分離**條件成立時，認定 $S$ 必為唯一真實 Top-k 集合：
  $$
  \min_{x \in S} L(x) \;>\; \max\left(\max_{y \notin S} U(y),\; U_{\text{unseen}}\right)
  $$
  若 $|S| < k$，僅在 $U_{\text{unseen}} = 0$ 時通過認證。使用嚴格大於（$>$）可避免將第 $k$ 名平手邊界誤判為唯一認證集合；同時，**未通過認證僅代表區間重疊而無法形式證明，不等於答案錯誤**。
- **內部順序認證（Order Certification）**：僅針對回傳集合 $S$ 內部排序，要求每個位置 $i$ 的下界嚴格大於其後所有回傳候選者的上界（`L(S[i]) > max_{j > i} U(S[j])`）。
- **最壞區間寬度與膨脹機制直覺**：每區塊單一項目誤差上界受 $\min_b \le (W/B)/(M/B) = W/M$ 限制，跨 $B$ 個區塊加總後最壞區間寬度與 $B \cdot W / M$ 成正比。需特別留意的是，對於僅出現在少數區塊的短命熱門 Flow，未追蹤它的區塊仍會補上 $\min_b$ 作為保守上界，這會使區間中點 $\hat{f}(x)$ 相對真實頻率上膨（見第 5.4 節 RQ3 機制診斷）。

### 3.4 四種方法家族與公平評估設計
本專題在相同總計數器預算 $M$ 與相同共同查詢點（每隔 $Q$ 筆封包）下比較以下四種方法，並以 `ExactSlidingWindow`（FIFO + 精確雜湊表）作為評估用 Oracle（排除於近似方法之時間與記憶體統計之外）：

1. **`Cumulative-SpaceSaving`**：單一 $M$ 計數器累積整段歷史，作為「不遺忘歷史」的對照組。其本身提供的嚴格保證係針對**整段串流**而非最近 $W$ 筆，故在最近視窗實驗之逐查詢認證欄位（`certified_rate` / `membership_certified`）定為「不適用（N/A）」。
2. **`Periodic-Reset-SpaceSaving`（Tumbling Window）**：單一 $M$ 計數器，在 $t = nW$ 時**先執行查詢**，直到第 $nW+1$ 筆封包到達才清空重建。因此於 $t = nW$ 完整覆蓋最近 $W$ 筆，但在中間查詢點（如 $t = nW + W/2$）僅覆蓋目前 Reset 區間；對最近 $W$ 筆而言同樣無跨視窗認證，認證欄位為「不適用（N/A）」。為維持比較公平，實驗同時報告：
   - **All-query 指標**：所有共同查詢點對最近 $W$ 筆精確 Top-k 的平均表現；
   - **Aligned-only 指標**：僅取 $t \bmod W = 0$ 完整視窗邊界查詢點的平均表現；
   - **Non-aligned 指標**：僅取未對齊 $W$ 邊界查詢點的平均表現；
   - **`observed_window_fraction`**：方法所涵蓋之**近期封包數跨度**占 $W$ 的比例（以 $1.0$ 為上限；在 $Q=W/2$ 網格的 39 個查詢點中，Periodic-Reset 平均為 $(20 \times 1.0 + 19 \times 0.5)/39 = 75.64\%$）。
3. **`Naive-Block-Merge`**：將 $M$ 平分給 $B$ 個區塊，查詢時僅直接加總出現區塊中的 `estimated_count`（缺席視作 $0$），不提供頻率區間與認證（`N/A`）。
4. **`Bound-Aware-Block-Merge`**：依 3.3 節計算保守上下界、以中點排序並輸出嚴格成員與順序認證。

此外，所有準確率評估皆同步採用 **Tie-aware Precision / Recall**：當第 $k$ 名邊界出現同頻平手時，凡包含所有嚴格大於邊界頻率之項目、且其餘名額皆取自邊界同頻集合者，均計為有效命中。

---

## 第 4 章：視窗輪替手算案例與正確性稽核

### 4.1 視窗輪替手算案例設定
在大規模實驗之前，本專題建立可逐筆手算驗證的小型固定案例（`tests/windowed_walkthrough.cpp`），直接呼叫核心 `BlockWindowedSpaceSaving`（$W = 8$、$B = 2$、每區塊 4 筆封包、總預算 $M = 4$、每區塊 2 個計數器、查詢 $\text{Top-}1$；合法查詢點為第 **8、12、16** 筆封包）：
- **案例一 `shift.txt`（熱門來源切換）**：`1, 1, 1, 1, 2, 2, 2, 3, 4, 4, 4, 4, 4, 4, 4, 4`（共 16 筆）。
- **案例二 `replacement.txt`（強制替換與平手未認證）**：`1, 2, 3, 4, 5, 6, 7, 8, 9, 9, 9, 9, 9, 9, 9, 9`（共 16 筆）。

### 4.2 手算驗證結果表

| 案例 | 查詢序號 | 視窗範圍 | 視窗內 8 筆封包 | 精確 Top-1（次數） | 回傳 Top-1 | 回傳頻率界限 $[L, U]$ | 未見上界 $U_{\text{unseen}}$ | 集合認證 |
| --- | ---: | --- | --- | --- | --- | --- | ---: | --- |
| `shift` | 8 | 1–8 | `1 1 1 1 2 2 2 3` | 1（4） | **1** | `[4, 5]` | 1 | **是** |
| `shift` | 12 | 5–12 | `2 2 2 3 4 4 4 4` | 4（4） | **4** | `[4, 5]` | 1 | **是** |
| `shift` | 16 | 9–16 | `4 4 4 4 4 4 4 4` | 4（8） | **4** | `[8, 8]` | 0 | **是** |
| `replacement` | 8 | 1–8 | `1 2 3 4 5 6 7 8` | 1（1）※ | **3** | `[1, 4]` | 4 | **否** |
| `replacement` | 12 | 5–12 | `5 6 7 8 9 9 9 9` | 9（4） | **9** | `[4, 6]` | 2 | **是** |
| `replacement` | 16 | 9–16 | `9 9 9 9 9 9 9 9` | 9（8） | **9** | `[8, 8]` | 0 | **是** |

> ※ `replacement` 第 8 筆時，ID 1–8 真實頻率全部為 1（完全平手），精確基準以較小 ID 打破平手，回傳 ID `3` 亦為合法有效答案；此時因 $U_{\text{unseen}} = 2 + 2 = 4$，下界 `1` 未大於 `4`，系統誠實回報「未認證」，示範「**未認證不等於答案錯誤**」。全數 6 個查詢點 × ID `1–9`（54 筆檢查）達成 `bound_violations == 0`。

### 4.3 系統性正確性稽核（16 項 Correctness Audit）
除手算案例外，正式實驗程式碼（commit `dbe7258`）已通過完整 16 項逐條正確性稽核（詳見 [`docs/CORRECTNESS_AUDIT.md`](../SpaceSaving_CountSketch_Integrated/docs/CORRECTNESS_AUDIT.md)）：
1. **單元與性質測試**：Container 內 `make test` 共 **13 項測試**（含 **637,971 項**隨機差分與不變量性質檢查），於 `accuracy`、`supplementary`、`phase`、`trace` 四個 stage 各自建置後全數通過。
2. **動態執行期強制驗證（`--validate`）**：全部實驗（1,728 列 Periodic Sensitivity + 2,160 列 Challenging 主網格 + 3,744 列 Sweep + 1,944 列 A6 + 480 列 A5 Trace）皆開啟 `--validate`，逐一驗證 Exact Oracle 中每個視窗內 ID 與真實次數為 `0` 之合併候選項目，全數達成 **`bound_violations == 0`**，且全部 **44,078 次**（主網格）與 **3,730 次**（MAWI Trace）認證查詢 **100% 正確**。
3. **跨工具與回歸驗證**：新共用 Workload Generator 產出與 `cabdc85` 舊版在非計時欄位完全 **IDENTICAL**；Episode 分類由 Python（`analyze_accuracy.py`）與獨立 `awk` 腳本（`episode_categories.awk`）交叉驗證完全吻合（240 列最大差 `0.00005 pp`）；並已修正審計期間發現的 F1–F8 問題（包含 fresh ID 驗證補全與 episode 對齊查詢排除重複計數）。

---

## 第 5 章：實驗設計與驗證結果

> **資料口徑與覆蓋邊界說明**：
> 1. **Part 3 核心實驗（準確率、A3／A4／A6、MAWI A5 與 Batch Benchmark）**：全部數字皆來自**同一次**實體機受限 Container 正式 run（[`20261207T151750Z-dbe7258`](../SpaceSaving_CountSketch_Integrated/results/native-container/2026-12-07/20261207T151750Z-dbe7258/run_info.txt)）。**準確率 CSV（`sensitivity/`、`challenging/`、`sweeps/`）內的 `update_ms`、`query_ms`、`runtime_ms` 為 6 個 Job 併行且含逐筆計時器之相容保留欄位，絕對不可作為效能依據**；所有效能結論一律以單核固定、獨立重播的 `batch_benchmark`（`analysis/benchmark/`）為準。
> 2. **PR #7（Colima ARM64 Linux VM，2026-12-01）定位**：為早期在 macOS 虛擬機上使用原逐筆交錯計時器重跑 $M=1,600$ 之歷史參考（[`results/linux/2026-12-01/RESULTS_ZH.md`](../SpaceSaving_CountSketch_Integrated/results/linux/2026-12-01/RESULTS_ZH.md)），不與實體機 Batch Benchmark 數值直接混比。
> 3. **Part 1（Figure 6）與 Part 2（Space-Saving 敏感度）**：沿用既有已驗證基準之常駐記憶體與準確度紀錄，其執行時間尚未於實體機重跑，故不納入跨環境效能比較。

### 5.1 實體機 Container 實驗環境與工作負載設計

| 環境與驗證項目 | 實體機受限 Container 正式規格（`20261207T151750Z-dbe7258`） |
| --- | --- |
| **實體主機與系統** | 實體機（`systemd-detect-virt = none`）、Gigabyte B760M DS3H AX DDR4、Intel Core i7-12700KF（20 logical CPUs：CPU 0–15 為 P-core，16–19 為 E-core）、31 GiB RAM、Ubuntu 24.04 HWE（Kernel `7.0.0-44-generic` `x86_64`） |
| **CPU 頻率政策** | `governor = powersave`、Turbo 開啟（依不改 Host 設定原則僅完整記錄） |
| **Container 隔離與建置** | Rootful Docker（`debian:bookworm-slim`），以 `git archive HEAD`（`dbe7258` 乾淨快照）建置；`g++ 12.2.0` `-O3 -std=c++17`；`--network none`、非 root、`--cap-drop ALL`、唯讀 rootfs 與原始碼；已通過 26 項隔離檢查 + 2 項超限實測（`env/` PASS） |
| **CPU 配置區隔** | 準確率／分析容器使用 `cpuset 0–7`（10 GiB、pids 512）；**Batch Benchmark 容器限定於 `cpuset 10,11` 且行程固定於單一 P-core 執行緒 CPU 10**（4 GiB、依序執行、5 輪獨立重播 + 1 輪 warm-up） |
| **可追溯性與完整性** | 執行結束產出 `MANIFEST.sha256`（含所有結果檔，解開 `raw.tar.gz` 後可 `sha256sum -c` 全數驗證）與 `source_sha256.txt` |

**工作負載設計（Part 3 主網格與預先登記擴充）**：
共同參數為 $N = 2,000,000$ 封包、背景 Zipf($\alpha$) 字母表 $A = 10,000$、視窗 $W = 100,000$、$k = 20$、查詢間隔 $Q = 50,000$（共 39 個查詢點：20 個位於 $t = nW$「對齊」，19 個位於 $t = (n+\frac{1}{2})W$「非對齊」）、$\alpha \in \{1.0, 1.5, 2.0\}$（每 $\alpha$ 3 個 Seed）、$B \in \{2, 4, 8\}$、$M \in \{400, 800, 1600, 3200, 6400, 10000\}$：
- **原四種情境（1,728 列 = 4 情境 × 3 $\alpha$ × 3 Seed × 6 $M$ × 8 方法）**：`static`（全 10K ID）、`shift`（第 1,050,000 筆突變至互斥後半 5K ID）、`gradual`（1 個 $W$ 內線性切換）、`overlap`（突變但保留原半部理論排名前 $\lfloor k/2 \rfloor$ 固定 ID）。
- **五種預先登記 Challenging Workloads（2,160 列，[`docs/CHALLENGING_WORKLOADS.md`](../SpaceSaving_CountSketch_Integrated/docs/CHALLENGING_WORKLOADS.md)）**：
  1. `switching`：每 $0.75W$ 輪替 20 個注入熱門 Flow；
  2. `burst`：背景流中穿插短促突發熱門 Flow 群組（長度 $0.2W$、總佔比 $0.3$）；
  3. `repeated`：在兩組互斥 Zipf 映射之間每 $1.3W$ 反覆切換；
  4. `neartie`：第 $k$ 名邊界注入 40 個頻率幾乎相同的近乎平手 Flow；
  5. `highcard`：50% 封包為只出現一次的全新雜訊 ID（高基數尾流壓力）。
- **因素 Sweep、補充實驗 A3／A4／A6 與真實 Trace A5**：切換週期、burst 形狀、highcard 比例與視窗大小 Sweep（$M \in \{400, 1600\}$；W=200K 採事前修訂 A1 $Q'=100,000$）；A3 切換間隔掃描（$0.25W \dots 2.0W$）；A4 burst 跨 Block 邊界分析；A6 查詢相位（`--blocks`，$\phi \in \{0, 1/8, \dots, 7/8\}$）；A5 MAWI `samplepoint-F` 5 段 × 2M IP 封包。
- **統計原則**：每格 9 組同 Seed 配對來自 3 $\alpha \times 3$ Seed，因不同 $\alpha$ 並非獨立樣本，本報告**不作顯著性檢定**，僅報告平均 ± SD、最小／最大值與 9 組中之勝／平／負次數。

---

### 5.2 Part 1：Figure 6 部分重現（Space-Saving vs. CountSketch）

> **資料狀態**：下表與圖 5-1 取自既有歷史基準 `results/figure6_comparison.csv`（42 筆，每 $\alpha$ 3 種子，固定 ID 打破平手）。常駐記憶體與精確度行為具參考性；圖中執行時間僅反映歷史本地環境趨勢，**尚未於上述實體主機重跑**。

![圖 5-1：Figure 6 部分重現四合一圖（歷史基準，Space-Saving vs. CountSketch）](../SpaceSaving_CountSketch_Integrated/results/comparison/figure6_comparison.png)

**表 5-1：Figure 6 部分重現之計數器配置、常駐記憶體與 Recall（$N=10^7, A=10^4, k=100$，3 種子平均 ± SD）**

| Zipf $\alpha$ | Space-Saving 政策計數器數 $M$ | Space-Saving 常駐記憶體（十進位 KB） | CountSketch 常駐記憶體（`7×8192`） | Space-Saving Recall | CountSketch Recall | 備註 |
| ---: | ---: | ---: | ---: | ---: | ---: | --- |
| `0.0` | 10,000（退回全字母表） | 1,280,136 B（1,280.1 KB） | 471,304 B（471.3 KB） | 100.00 ± 0.00% | 10.33 ± 5.13% | SS 為全字母表精確計數 |
| `0.5` | 10,000（退回全字母表） | 1,280,136 B（1,280.1 KB） | 471,304 B（471.3 KB） | 100.00 ± 0.00% | 95.67 ± 1.15% | SS 為全字母表精確計數 |
| `1.0` | 10,000（公式 `108,964.6` 截斷） | 1,280,136 B（1,280.1 KB） | 471,304 B（471.3 KB） | 100.00 ± 0.00% | 99.67 ± 0.58% | SS 為全字母表精確計數 |
| `1.5` | 5,969 | 764,168 B（764.2 KB） | 471,304 B（471.3 KB） | 100.00 ± 0.00% | 100.00 ± 0.00% | SS 空間仍大於 CS（1.62×） |
| `2.0` | 1,891 | 242,184 B（242.2 KB） | 471,304 B（471.3 KB） | 100.00 ± 0.00% | 100.00 ± 0.00% | SS 空間為 CS 之 51.4% |
| `2.5` | 1,036 | 132,744 B（132.7 KB） | 471,304 B（471.3 KB） | 100.00 ± 0.00% | 100.00 ± 0.00% | SS 空間為 CS 之 28.2% |
| `3.0` | 717 | 91,912 B（91.9 KB） | 471,304 B（471.3 KB） | 100.00 ± 0.00% | 100.00 ± 0.00% | SS 空間為 CS 之 19.5%（省 5.13×） |

---

### 5.3 Part 2：Space-Saving Counter Budget Sensitivity

> **資料狀態**：下表與圖 5-2 取自已驗證之 `results/sensitivity/ss_sweep.csv`（147 筆，7 種 $\alpha$ × 3 種子 × 7 種預算配置）。此處僅報告具確定性意義之 Tie-aware Recall 與常駐記憶體；Part 2 執行時間尚待單一實體機環境重跑。

![圖 5-2：Space-Saving 固定預算與 α-specific 政策之 Tie-aware Recall 曲線](../SpaceSaving_CountSketch_Integrated/results/sensitivity/plots/ss_tie_recall.png)

**表 5-2：Space-Saving 預算敏感度之 Tie-aware Recall 矩陣（$N=10^7, A=10^4, k=100$，3 種子平均 ± SD）**

| Zipf $\alpha$ | $M=500$<br>(`64,136 B`) | $M=1,000$<br>(`128,136 B`) | $M=2,000$<br>(`256,136 B`) | $M=4,000$<br>(`512,136 B`) | $M=8,000$<br>(`1,024,136 B`) | $M=10,000$<br>(`1,280,136 B`) | $\alpha$-specific |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `0.0` | 2.67 ± 0.58% | 1.67 ± 0.58% | 1.67 ± 0.58% | 1.33 ± 1.15% | 3.67 ± 0.58% | 100.00 ± 0.00% | 100.00 ± 0.00% (`10,000`) |
| `0.5` | 41.67 ± 8.02% | 63.67 ± 5.03% | 99.67 ± 0.58% | 100.00 ± 0.00% | 100.00 ± 0.00% | 100.00 ± 0.00% | 100.00 ± 0.00% (`10,000`) |
| `1.0` | 95.33 ± 1.53% | 100.00 ± 0.00% | 100.00 ± 0.00% | 100.00 ± 0.00% | 100.00 ± 0.00% | 100.00 ± 0.00% | 100.00 ± 0.00% (`10,000`) |
| `1.5` | 100.00 ± 0.00% | 100.00 ± 0.00% | 100.00 ± 0.00% | 100.00 ± 0.00% | 100.00 ± 0.00% | 100.00 ± 0.00% | 100.00 ± 0.00% (`5,969`) |
| `2.0` | 100.00 ± 0.00% | 100.00 ± 0.00% | 100.00 ± 0.00% | 100.00 ± 0.00% | 100.00 ± 0.00% | 100.00 ± 0.00% | 100.00 ± 0.00% (`1,891`) |
| `2.5` | 100.00 ± 0.00% | 100.00 ± 0.00% | 100.00 ± 0.00% | 100.00 ± 0.00% | 100.00 ± 0.00% | 100.00 ± 0.00% | 100.00 ± 0.00% (`1,036`) |
| `3.0` | 100.00 ± 0.00% | 100.00 ± 0.00% | 100.00 ± 0.00% | 100.00 ± 0.00% | 100.00 ± 0.00% | 100.00 ± 0.00% | 100.00 ± 0.00% (`717`) |

---

### 5.4 Part 3 準確度、區塊粒度與認證分析（RQ1–RQ3）

本節整合實體機正式 run 之 **Periodic-Reset 六預算敏感度（1,728 列）**與 **Challenging Workloads 主網格（2,160 列）**，全部實驗達成 **`bound_violations == 0`**。

#### (1) RQ1：九種合成情境總覽與非對齊查詢優勢邊界

**表 5-3：$M = 1,600$ 下 9 種合成情境之 All-query Tie-aware Recall（%，3 $\alpha \times 3$ Seed 平均）**

| 情境類型 | 情境 | Cumulative | Periodic-Reset | Naive $B=2$ | Naive $B=4$ | Naive $B=8$ | Bound $B=2$ | Bound $B=4$ | Bound $B=8$ |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 原四情境 | `static` | 98.95 | 99.22 | 100.00 | 100.00 | 99.86 | 100.00 | 100.00 | 99.80 |
| 原四情境 | `shift` | 68.45 | 99.22 | 100.00 | 100.00 | 99.97 | 100.00 | 100.00 | 99.91 |
| 原四情境 | `gradual` | 69.56 | 98.82 | 100.00 | 99.99 | 99.91 | 100.00 | 100.00 | 99.89 |
| 原四情境 | `overlap` | 79.59 | 99.22 | 100.00 | 100.00 | 99.97 | 100.00 | 100.00 | 99.91 |
| Challenging | `switching` | 49.72 | 90.91 | 100.00 | 100.00 | 100.00 | 99.91 | 99.76 | 99.57 |
| Challenging | `burst` | 61.25 | 89.96 | 99.93 | 99.94 | 99.93 | 99.87 | 99.69 | 99.22 |
| Challenging | `repeated` | 25.10 | 90.80 | 99.87 | 99.76 | 99.59 | 99.90 | 99.80 | 99.47 |
| Challenging | `neartie` | 77.19 | 91.77 | 100.00 | 99.97 | 99.03 | 100.00 | 99.97 | 98.56 |
| Challenging | `highcard` | 97.99 | 98.92 | 99.69 | 97.08 | **90.27** | 99.62 | 97.48 | **92.75** |

**表 5-4：同 Seed 成對差（Block − Periodic-Reset，pp，平均 ± SD 與 9 配對勝／平／負）**

| 情境 | $M$ | Naive $B=2$ | Naive $B=8$ | Bound-Aware $B=2$ | Bound-Aware $B=8$ |
| --- | ---: | --- | --- | --- | --- |
| `static` | 1600 | +0.78 ±0.21 (9/0/0) | +0.64 ±0.20 (9/0/0) | +0.78 ±0.21 (9/0/0) | +0.58 ±0.25 (9/0/0) |
| `shift` | 1600 | +0.78 ±0.28 (9/0/0) | +0.75 ±0.26 (9/0/0) | +0.78 ±0.28 (9/0/0) | +0.70 ±0.24 (9/0/0) |
| `switching` | 1600 | **+9.09 ±1.04 (9/0/0)** | **+9.09 ±1.04 (9/0/0)** | +9.00 ±1.02 (9/0/0) | +8.66 ±1.16 (9/0/0) |
| `burst` | 1600 | **+9.97 ±0.70 (9/0/0)** | **+9.97 ±0.71 (9/0/0)** | +9.91 ±0.72 (9/0/0) | +9.26 ±1.31 (9/0/0) |
| `repeated` | 1600 | **+9.07 ±0.15 (9/0/0)** | **+8.79 ±0.46 (9/0/0)** | +9.10 ±0.13 (9/0/0) | +8.68 ±0.62 (9/0/0) |
| `neartie` | 1600 | **+8.23 ±1.62 (9/0/0)** | +7.26 ±2.45 (9/0/0) | +8.23 ±1.62 (9/0/0) | +6.79 ±3.00 (9/0/0) |
| `highcard` | 400 | **−14.10 ±4.41 (0/0/9)** | **−27.69 ±5.43 (0/0/9)** | −9.97 ±3.34 (0/0/9) | −22.81 ±6.41 (0/0/9) |
| `highcard` | 1600 | +0.77 ±0.50 (8/1/0) | **−8.65 ±2.22 (0/0/9)** | +0.70 ±0.65 (7/0/2) | **−6.17 ±2.78 (0/0/9)** |

![圖 5-3：原四情境（Sensitivity）各預算下 Block − Periodic-Reset Tie-aware Recall 差異](../SpaceSaving_CountSketch_Integrated/results/native-container/2026-12-07/20261207T151750Z-dbe7258/analysis/accuracy/plots/sensitivity_diff_vs_periodic.png)

![圖 5-4：Challenging Workloads 各預算下 Block − Periodic-Reset Tie-aware Recall 差異](../SpaceSaving_CountSketch_Integrated/results/native-container/2026-12-07/20261207T151750Z-dbe7258/analysis/accuracy/plots/challenging_diff_vs_periodic.png)

**關鍵判讀**：
1. **對齊查詢平手、非對齊查詢定勝負**：只看對齊查詢（$t = nW$）時，Periodic-Reset 在 $M \ge 1,600$ 達 `99.7–100%`；全部 **324 個**（情境×$M$×方法）格子中，有 **291 格沒有任何一組配對是 Block 較好**（因 Block 把 $M$ 分給 $B$ 塊，如 `highcard` $M=1600, B=8$ 對齊點輸 `−9.64 pp`）。唯一例外是 `switching` 在 $M \le 800$（Naive $B=2/4$ 對齊點仍贏 `+1.0` 到 `+2.4 pp`，推測因 Periodic 單一摘要在一個 $W$ 內多次更替使晚出現熱門 Flow 繼承較大 `error`）。
2. **原四情境已飽和，Challenging 情境方顯現結構差距**：原四情境在 $M \ge 1,600$ 只差 `+0.6` 到 `+1.2 pp`；而在 `switching`、`burst`、`repeated`、`neartie` 下整體平均差距拉大至 **`+6.8` 到 `+10.0 pp`**，Top-k 集合完全正確率差距更顯著（`burst` $M=1600$ 時 Periodic `58.1%` vs. Naive `98.6–98.9%`；`switching` 時 Periodic `60.7%` vs. Naive `100%`）。
3. **跨 Reset 邊界逐查詢機制（表 5-5）**：依 Episode 時間表將 `burst` 與 `switching` 查詢分為三類，證實 Periodic-Reset 的損失幾乎全部發生在「熱門 Flow 有一部分落在上次 Reset 之前」的非對齊查詢（`78.46–81.70%`），且將 $M$ 增至 `≥ 6,400` 仍卡在 `81.90%`（覆蓋範圍缺失而非 counter 不足）；同時 Block（$M/B \ge 200$）維持 `98.7–100%`。

**表 5-5：熱門 Flow 跨越 Reset 邊界時之逐查詢 Tie-aware Recall（%，3 $\alpha \times 3$ Seed 平均 ± SD）**

| 情境 | $M$ | 查詢類別（每 run 查詢數） | Periodic-Reset | Naive $B=2$ | Naive $B=8$ | Bound $B=2$ | Bound $B=8$ |
| --- | ---: | --- | ---: | ---: | ---: | ---: | ---: |
| `burst` | 400 | 對齊（20） | 99.92 ±0.25 | 99.89 ±0.25 | 96.28 ±5.25 | 99.75 ±0.48 | 96.47 ±3.52 |
| `burst` | 400 | 非對齊、熱門 Flow 在 Reset 前（平均 18） | **78.46 ±1.32** | 99.35 ±0.94 | 95.83 ±5.71 | 98.83 ±1.70 | 94.30 ±6.66 |
| `burst` | 1600 | 對齊（20） | 100.00 ±0.00 | 100.00 ±0.00 | 99.97 ±0.08 | 99.97 ±0.08 | 99.72 ±0.52 |
| `burst` | 1600 | 非對齊、熱門 Flow 在 Reset 前（平均 18） | **78.46 ±1.32** | 99.88 ±0.25 | 99.88 ±0.20 | 99.78 ±0.36 | 98.67 ±2.02 |
| `switching` | 400 | 對齊（20） | 97.64 ±2.67 | 100.00 ±0.00 | 96.94 ±4.52 | 99.47 ±0.64 | 90.64 ±12.24 |
| `switching` | 400 | 非對齊、熱門 Flow 在 Reset 前（19） | **80.35 ±2.19** | 100.00 ±0.00 | 97.28 ±4.02 | 99.62 ±0.60 | 90.67 ±12.74 |
| `switching` | 1600 | 對齊（20） | 99.67 ±0.50 | 100.00 ±0.00 | 100.00 ±0.00 | 99.89 ±0.22 | 99.50 ±0.60 |
| `switching` | 1600 | 非對齊、熱門 Flow 在 Reset 前（19） | **81.70 ±2.11** | 100.00 ±0.00 | 100.00 ±0.00 | 99.94 ±0.12 | 99.65 ±0.54 |

*(註：上表結果經 Python 與獨立 `scripts/episode_categories.awk` 雙軌重算完全一致，240 列最大差異 `0.00005 pp`。)*

4. **高基數低記憶體反例與因素 Sweep（表 5-6、圖 5-5 至圖 5-11）**：`highcard` 在 $M=400$ 時 Naive $B=8$ 輸 Periodic `−27.69 pp`；在本框架每 $Q=50,000$ 取樣一次下，Periodic 與 Block 的偵測延遲皆接近 0（偵測涵蓋率 Periodic `95.8–99.5%`、Block `100%`、Cumulative `10–13%`），延遲本身不具鑑別力。四項預先登記因素 Sweep 的完整趨勢如下表與圖所示：

**表 5-6：預先登記因素 Sweep 彙整（Tie-aware Recall %，3 $\alpha \times 3$ Seed 平均）**

| Sweep 維度 | 條件與範圍 | Cumulative | Periodic-Reset | Naive $B=2$ | Naive $B=4$ | Naive $B=8$ | 關鍵現象判讀 |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- |
| `switching` 週期 | `0.25W` ($M=400 / 1600$) | 66.3 / 66.3 | 74.4 / 78.2 | 91.6 / 98.1 | **96.2 / 100.0** | 90.0 / 99.8 | 熱門 Flow 短於 0.5W 區塊時，較細 $B=4$ 首次實質勝過 $B=2$ |
| `switching` 週期 | `1.0W` / `1.5W` ($M=1600$) | 50.1 / 53.1 | **85.6** / 95.4 | 100.0 / 100.0 | 100.0 / 100.0 | 100.0 / 100.0 | Periodic 1.0W 低於 0.75W（90.9%），受切換相對 Reset 相位影響（見 A3） |
| `burst` 形狀 | `length=0.1W`, `share=0.5` ($M=1600$) | **53.8** | 88.1 | 100.0 | 100.0 | 99.9 | burst 強度越高 Cumulative 損失越多；Periodic 損失非長度單調 |
| `burst` 形狀 | `length=0.5W`, `share=0.5` ($M=1600$) | 60.8 | 93.2 | 100.0 | 100.0 | 100.0 | 長度拉長至 0.5W 時，跨多區塊使兩者差距略縮（約 6.8 pp） |
| `highcard` 比例 | `unique=0.25 → 0.75` ($M=400$) | 98.4 → 74.1 | 99.0 → 74.7 | 97.0 → **59.9** | 86.0 → 51.5 | 79.3 → **47.3** | 單次雜訊比例越高，小 $M/B$ 的替換汙染越嚴重 |
| `highcard` 比例 | `unique=0.25 → 0.75` ($M=1600$) | 98.4 → 96.5 | 99.1 → 96.9 | 100.0 → 94.3 | 99.9 → 83.1 | 97.0 → 78.1 | $M=1600$ 下 `B=8` 在 `0.75` 仍輸 Periodic `−18.8 pp` |
| 視窗長度 $W$ | `switching` `W=50K` ($Q=W$, $M=1600$) | 48.1 | **99.9** | 100.0 | 100.0 | 100.0 | $Q=W$ 使所有查詢皆為對齊點，Periodic 看似完美實為查詢時點紅利 |
| 視窗長度 $W$ | `switching` `W=200K` ($Q'=100K$, $M=1600$) | 54.3 | 89.9 | 100.0 | 100.0 | 100.0 | 依修訂 A1 對齊後，Periodic 回到 88–91%，Block 維持穩定 |

![圖 5-5：切換週期 Sweep（switching period）各方法 Recall 曲線](../SpaceSaving_CountSketch_Integrated/results/native-container/2026-12-07/20261207T151750Z-dbe7258/analysis/accuracy/plots/sweep_switch_period_all.png)

![圖 5-6：Burst 形狀 Sweep（share=0.1）](../SpaceSaving_CountSketch_Integrated/results/native-container/2026-12-07/20261207T151750Z-dbe7258/analysis/accuracy/plots/sweep_burst_shape_share=0.1.png)

![圖 5-7：Burst 形狀 Sweep（share=0.3）](../SpaceSaving_CountSketch_Integrated/results/native-container/2026-12-07/20261207T151750Z-dbe7258/analysis/accuracy/plots/sweep_burst_shape_share=0.3.png)

![圖 5-8：Burst 形狀 Sweep（share=0.5）](../SpaceSaving_CountSketch_Integrated/results/native-container/2026-12-07/20261207T151750Z-dbe7258/analysis/accuracy/plots/sweep_burst_shape_share=0.5.png)

![圖 5-9：高基數單次雜訊比例 Sweep（highcard unique share）](../SpaceSaving_CountSketch_Integrated/results/native-container/2026-12-07/20261207T151750Z-dbe7258/analysis/accuracy/plots/sweep_highcard_share_all.png)

![圖 5-10：視窗長度 Sweep — switching（含修訂 A1 Q'=100K）](../SpaceSaving_CountSketch_Integrated/results/native-container/2026-12-07/20261207T151750Z-dbe7258/analysis/accuracy/plots/sweep_window_switching.png)

![圖 5-11：視窗長度 Sweep — burst（含修訂 A1 Q'=100K）](../SpaceSaving_CountSketch_Integrated/results/native-container/2026-12-07/20261207T151750Z-dbe7258/analysis/accuracy/plots/sweep_window_burst.png)

---

#### (2) RQ2 & RQ3：區塊切分粒度 $B$、Bound-Aware 雙面效應與認證健全性

- **RQ2（$Q = W/2$ 網格下 $B=2$ 佔優）**：在 54 個「情境 × $M$」格子中，**$B=2$ 在 51 格（Naive）與 54 格（Bound-Aware）是最佳或並列最佳**（3 個例外為 `burst` $M=800\text{–}3200$，Naive $B=4$ 僅高 `< 0.1 pp`）。主要失效主因是每區塊 counter $M/B$ 不足：如 $M=400, B=8$（$M/B=50$）時原四情境 Naive 掉至 `90.6–92.4%`。唯一在 Recall 上看到較細區塊有實質幫助的條件是 `switching` 週期 `0.25W`（表 5-6）。然而 **$B=4/8$ 的真正優勢在於支援更頻繁的查詢粒度**（見第 5.5 節 A6 每 $W/8$ 查詢結果）。

**表 5-7：Bound-Aware − Naive（同 $B$）跨情境對照與 `merge_error_diagnostic` 機制差異**

| 情境 | 條件 | Bound-Aware − Naive（pp，平均 [最小, 最大]） | 機制解釋 |
| --- | --- | --- | --- |
| 原四種情境 | $M=400, B=4/8$ | **+0.95 到 +2.14**（`static` $B=8$: +2.14） | 扣掉雜訊 Flow 累積之大 `error`（$\Sigma e \approx 1.0\text{–}1.9\times$ 第 $k$ 名） |
| 原四種情境 | $M \ge 1600$ | −0.06 到 +0.01 | 飽和，兩者幾乎無差 |
| `highcard` | $M=400$ | **+4.13 到 +4.89** | 高基數尾流造成極大 $\Sigma e$，Bound-Aware 有效排除雜訊 |
| `highcard` | $M=1600, B=8$ | +2.48 [+0.77, +4.10] | 同上（注意在 MAWI 真實 Trace 反轉，見 5.5 節） |
| `switching` | $M=400, B=8$ | **−6.45 [−17.69, −0.64]** | 649/649 誤選皆為新注入 Flow：未追蹤 Block 保守上界膨脹達第 $k$ 名 `1.31×`，$\Sigma e \approx 0$ |
| `switching` / `burst` | 其餘所有 $M, B$ | 平均皆 $\le 0$（0 到 −1.57） | 短命熱門 Flow 只出現在少數 Block，中點被未追蹤 $\min_b$ 膨脹 |
| `neartie` | $M=400, B=8$ | +3.90（$M=1600, B=8$: −0.47） | 低 $M/B$ 時雜訊 `error` 主導 |

![圖 5-12：Challenging Workloads 下 Bound-Aware − Naive 差異（pp）](../SpaceSaving_CountSketch_Integrated/results/native-container/2026-12-07/20261207T151750Z-dbe7258/analysis/accuracy/plots/challenging_bound_minus_naive.png)

![圖 5-13：Challenging Workloads 下 Bound-Aware 嚴格成員認證率（%）](../SpaceSaving_CountSketch_Integrated/results/native-container/2026-12-07/20261207T151750Z-dbe7258/analysis/accuracy/plots/challenging_certification.png)

**表 5-8：Challenging Workloads 下 Bound-Aware 成員認證率 vs. 內部順序認證率（%，3 $\alpha \times 3$ Seed 平均）**

| 情境 | $M$ | $B=2$ 成員 / 順序認證 | $B=4$ 成員 / 順序認證 | $B=8$ 成員 / 順序認證 | 現象判讀 |
| --- | ---: | ---: | ---: | ---: | --- |
| `switching` | 400 | 69.8% / 29.6% | 30.8% / 0.6% | 9.4% / 0.0% | 順序認證要求任意兩名次區間不重疊，遠比成員認證嚴苛 |
| `switching` | 1600 | 83.2% / 39.9% | 77.8% / 19.9% | 76.9% / 18.5% | 每塊 200–800 計數器時，成員認證高但內部排名仍多平手／重疊 |
| `switching` | 6400 | 91.5% / 52.4% | 87.5% / 38.7% | 86.9% / 38.7% | 新舊熱門群組替換導致群內名次緊密交錯 |
| `burst` | 1600 | 91.7% / 36.2% | 88.0% / 27.1% | 83.5% / 26.5% | 突發期 5 個均勻熱門 Flow 頻率接近，拉低順序認證 |
| `repeated` | 1600 | 90.0% / 69.2% | 78.1% / 60.7% | 62.7% / 44.4% | Zipf 梯度明確時順序認證顯著較高 |
| `neartie` | 1600 | **80.1%** / **47.0%** | 77.8% / 43.6% | 52.1% / 25.9% | 至 $M=6,400$ 三種 $B$ 皆封頂於 `80.1%` / `47.0%`（40 個近乎平手項目上限） |
| `highcard` | 400 | 0.0% / 0.0% | 0.0% / 0.0% | 0.0% / 0.0% | 大量單次雜訊撐大 $\min_b$，完全無法分離 |
| `highcard` | 6400 | 98.0% / 87.2% | 91.2% / 79.5% | 56.7% / 48.4% | 須充足 $M/B \ge 800$ 才恢復雙認證能力 |

- **RQ3（Bound-Aware 的核心價值是 100% 健全認證，而非普遍更準）**：
  - **認證健全性**：在主網格全部 **44,078 次**認證查詢（`challenging` 21,736 次 + `sensitivity` 22,342 次）中，Tie-aware Recall 與 Top-k 集合正確率皆為 **100.00%**；相對地，未認證查詢集合完全正確率僅 **`49.02%` / `48.36%`**（Recall `92.70%` / `94.95%`）。認證旗標完美區分「保證正確」與「存在不確定性」的查詢。
  - **原四情境（6 預算含 Periodic-Reset，1,728 列）**：$M \ge 1,600$ 且 $B \le 4$ 時認證率達 **`97.7%–99.1%`**（$M/B \ge 400$ 跨越穩定門檻）；$M=400, B=8$（$M/B=50$）僅 `13–17%`；`highcard` $M=400$ 為 `0.0%`；`neartie` 在高 $M$ 上限為 `80.1%`（第 $k$ 名旁有 40 個幾近平手的 Flow 本質上不可嚴格分離）。
  - **合併誤差診斷（`merge_error_diagnostic`）**：區間中點同時具有「扣掉 `error`（排除雜訊）」與「加上未追蹤區塊的保守上界 $\min_b$（膨脹短命 Flow）」兩種相反效應；在合成動態切換流與真實 MAWI Trace 上後者往往蓋過前者，故**不建議預設使用 Bound-Aware**。

---

### 5.5 補充實驗（A3／A4／A6）與 MAWI 真實網路 Trace（A5）

#### (1) A3：切換間隔掃描（`repeated`，非對齊查詢相位機制）
固定從封包 0 開始切換，`repeated` 的非對齊 Recall 並非「間隔越短差距越大」，而是隨**切換時點相對 Reset 邊界的相位**呈強烈非單調變化（$M=1,600$；與 `accuracy/` 中 `epoch = 1.3W` 非計時欄位 100% IDENTICAL）：

**表 5-9：A3 切換間隔掃描（`repeated` 非對齊查詢 Tie-aware Recall，%，$M=1,600$，3 $\alpha \times 3$ Seed）**

| 切換間隔 | Periodic-Reset（實測 / 理論預期） | Naive $B=2$ | 差異 Naive $B=2$ − Periodic（9 配對） | Cumulative | 相位機制說明 |
| ---: | ---: | ---: | ---: | ---: | --- |
| `0.25W` | 50.12 ±0.23%（50.0%） | 99.82 ±0.29% | **+49.71 pp (9/9 勝)** | 21.14% | 非對齊半窗被切換平分為兩組權重相同映射 |
| `0.50W` | 50.12 ±0.33%（50.0%） | 99.94 ±0.12% | **+49.82 pp (9/9 勝)** | 17.43% | 同上，兩種映射平分 Top-k 名額 |
| `0.75W` | 66.87 ±0.69%（66.8%） | 99.59 ±0.63% | **+32.72 pp (9/9 勝)** | 19.82% | 切換點相對 Reset 呈 3 查詢循環（可見比例 0.75/0.75/0.5） |
| `1.00W` | 50.09 ±0.23%（50.0%） | 99.74 ±0.53% | **+49.65 pp (9/9 勝)** | 24.53% | 每個非對齊半窗恰為單一映射邊界平分 |
| `1.30W`（主網格） | 81.17 ±0.30%（81.6%） | 99.91 ±0.13% | **+18.74 pp (9/9 勝)** | 23.95% | 主網格設定，大多查詢落在單一映射主導區間 |
| `2.00W` | 75.23 ±0.53%（76.3%） | 100.00 ±0.00% | **+24.77 pp (9/9 勝)** | 30.15% | 19 個非對齊中 10 個無切換、9 個於 Reset 點切換 |

![圖 5-14：切換間隔掃描（A3，repeated epoch）非對齊查詢與整體 Recall 變化](../SpaceSaving_CountSketch_Integrated/results/native-container/2026-12-07/20261207T151750Z-dbe7258/analysis/accuracy/plots/sweep_shift_interval_all.png)

- **與預先登記預期 E6 對照**：全部 12 種 Block 設定皆呈相同非單調震盪，$M=400$ 的 Periodic 數值亦幾乎相同（`50.1–80.7%`），證實差距取決於切換與 Reset 之相位而非 counter 不足；對齊查詢時 Periodic 在所有間隔皆達 `99.7–100%`（$M=1,600$）。

#### (2) A4：Burst 是否跨越 Block 邊界
以平均每個 run 至少 5 個查詢為門檻篩選可解讀格：主網格 24 格（$B=2,4$）跨 Block 與同 Block 平均差異僅 `−0.05` 到 `+1.58 pp`（全在 `±2 pp` 內）；`burst_shape` sweep 72 格中 70 格在 `±2 pp` 內（$M=1,600$ 最大絕對差僅 `1.08 pp`）。未觀察到預期 E7 所稱「跨 Block 邊界較差」，但受限於跨 run SD 高達 8 pp 且為觀察性分組，檢定力有限。*(揭露：此 5 查詢門檻係在獨立審查看過早期部分 A4 結果後才訂定，改用更嚴格之「任一 run ≥ 5」結論亦不變。)*

#### (3) A6：8 個查詢相位與細粒度查詢（`--blocks`）
在 $Q = W/B$（$B=2,4,8$）掃描 8 個相位 $\phi = (t \bmod W)/W \in \{0, 1/8, \dots, 7/8\}$（75,816 筆重疊查詢與主網格 100% 一致）：

**表 5-10：A6 查詢相位對 Periodic-Reset 與 Naive $B=8$ 之 Tie-aware Recall（%，$M=1,600$）**

| 情境 | $\phi=0$ (對齊) | $\phi=1/8$ | $\phi=3/8$ | $\phi=4/8$ ($1/2$) | $\phi=7/8$ | Naive $B=8$ (8 相位範圍) | 相位平均差 (含 $\phi=0$, pp) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `switching` | 99.7 | **63.4** | 81.1 | 81.7 | 98.2 | 99.9–100.0 | **+16.2 ±1.6 (9/9)** |
| `burst` | 100.0 | **65.8** | 76.3 | 79.4 | 94.5 | 99.9–100.0 | **+17.3 ±1.1 (9/9)** |
| `repeated` | 99.9 | **67.0** | 76.7 | 81.2 | 95.1 | 99.5–99.8 | **+16.2 ±0.3 (9/9)** |
| `neartie` | 100.0 | **74.6** | 80.5 | 83.1 | 92.7 | 98.9–99.4 | **+13.8 ±3.7 (9/9)** |
| `static` | 100.0 | 96.0 | 98.3 | 98.4 | 99.4 | 99.8–100.0 | +1.4 ±0.2 (9/9) |
| `highcard` | 100.0 | 94.6 | 97.4 | 97.8 | 99.2 | **90.0–90.5** | **−7.4 ±2.0 (0/9)** |

- **Periodic 隨 $\phi$ 單調非線性上升，Block 幾乎相位不變**：愈接近 Reset 後（$\phi = 1/8$）Periodic 損失愈慘（落後達 `33–37 pp`）；Block 在同一設定下 8 相位最大差異僅 `≤ 1.0 pp`（$M=1600$）。
- **證明主網格未高估優勢**：在動態情境中，7 個非對齊相位平均差距（如 `switching +18.5 pp`）幾乎等於主網格在 $\phi=1/2$ 測得的值（`+18.3 pp`）。
- **細粒度查詢能力**：當應用要求每 $W/8$ 回答一次時，$B=2$ 無法作答，而 $M=1600$ 下 Naive $B=8$ 在 `switching`／`burst`／`repeated`／原四情境全相位均維持 **`≥ 99.47%`** Recall（`highcard` 約 `90%`）。

#### (4) A5：MAWI 真實網路 Trace 驗證
使用預先登記之 MAWI `samplepoint-F`（2026-12-06 14:00）開頭連續 5 段 × 2,000,000 個 IP 封包（每段 3.23–3.83 秒，共約 18 秒；$W = 100,000$ 封包約對應 `0.2 秒`），以自建無外掛依賴之 `pcap_to_ids` 分別提取 **5-tuple**（每段 384,863–483,978 個不同 Flow，Top-20 佔 `25.4–33.7%`）與 **來源 IP（`src`）**（51,416–58,845 個 Flow，Top-20 佔 `51.8–59.0%`）。共 60 個 run，`bound_violations = 0`，3,730 次認證查詢全數正確：

**表 5-11：MAWI 真實 Trace 之 Tie-aware Recall 與非對齊同片段配對差（5 段平均 ± SD）**

| Flow Key | $M$ | Periodic 對齊 | Periodic 非對齊 | Naive $B=2$ 非對齊 | Naive $B=8$ 非對齊 | Cumulative | Naive $B=2$ − Periodic（非對齊） |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `5tuple` | 400 | 94.85% | 72.89 ±4.09% | 92.16 ±1.77% | 82.53 ±1.26% | 68.31% | **+19.26 pp (5/5 勝)** |
| `5tuple` | 1600 | 99.15% | 72.89 ±4.03% | 98.21 ±0.47% | 95.79 ±1.23% | 68.38% | **+25.32 pp (5/5 勝)** |
| `5tuple` | 10000 | 100.00% | 73.05 ±4.02% | 99.95 ±0.12% | 99.63 ±0.30% | 68.36% | **+26.89 pp (5/5 勝)** |
| `src` | 400 | 99.85% | 89.11 ±2.27% | 99.21 ±0.37% | 94.95 ±0.97% | 83.90% | **+10.11 pp (5/5 勝)** |
| `src` | 1600 | 100.00% | 89.21 ±2.24% | 99.95 ±0.12% | 99.53 ±0.29% | 83.92% | **+10.74 pp (5/5 勝)** |

- **真實流量同樣出現強烈非對齊優勢**：在全部 **60 個 $M/B \ge 200$ 格子中，Block 5/5 全勝 Periodic**（5-tuple `+19.3` 到 `+26.9 pp`，來源位址 `+10.1` 到 `+10.7 pp`）；5-tuple 下 Periodic 非對齊卡在 `~73%`，即使把 $M$ 放大 25 倍至 `10,000` 亦無法改善。對齊查詢時 Block 略低 `0` 到 `−4.35 pp`（$M/B=50$ 時 Bound $B=8$ 達 `−23.15 pp`）。
- **推翻「低 $M/B$ 時 Bound-Aware 總是較準」**：在 MAWI Trace 上所有 $M/B \le 100$ 的 6 個設定中，Bound-Aware **全數低於 Naive**（非對齊查詢：5-tuple $M=400, B=8$ 低 `11.84 pp`（`70.68%` vs. `82.53%`），其餘介於 `−0.05` 到 `−4.00 pp`），證實真實網際網路短命高基數 Flow 特性與 `switching`/`burst` 一致，不利於 Bound-Aware 中點排序。*(揭露：實作期間曾看過 3 次轉換統計或早期小段輸出，預先登記規則在此之前提交且未做任何更動。)*

#### (5) 預先登記預期檢核彙總（誠實報告不成立項目）
為維持研究透明度，下表如實彙整 `docs/CHALLENGING_WORKLOADS.md` 與 `docs/REAL_TRACE.md` 預先登記預期 E1–E9 中**未成立或僅部分成立**之項目：
- **E2 大部分不成立**：原預期 `neartie` 下所有方法 Recall 大降且幾乎無認證；實測 $M \ge 1,600$ 時 Block Recall 仍達 `98.6–100%`、認證率 `52–80%`。
- **E5 前半不成立、後半部分成立**：「$W$ 越大越差」不成立（Block 最多僅降 `0.19 pp`，Cumulative 反升）；「`burst` 越短 Periodic 損失越多」亦不單調（`0.2W` 最大，`0.05W` 與 `0.5W` 較小）。
- **E6 前半不成立、後半部分成立**：「切換間隔越短差距越大」不成立，實為受相位支配之非單調震盪（`1.0W` 反而比 `0.75W` 差）。
- **E7 不成立**：跨 Block 邊界的 `burst` 並未呈現一致較差表現。
- **E8 部分不成立**：原預期真實 Trace 差距會小於 `switching`/`burst`，僅對 `src`（`+10 pp`）成立，對 5-tuple（`+19` 到 `+27 pp`）並不成立。
- **E9(c) 不成立**：原預期相位平均差距會大於 $\phi=1/2$，但因相位平均計入無差距的 $\phi=0$ 且非對齊 7 相位均值接近 $\phi=1/2$，在動態情境反而是相位平均較小（如 `switching +16.2` vs. `+18.3 pp`）。

---

### 5.6 效能與記憶體基準（RQ4：實體機 Batch-timed Benchmark）

本節報告單一行程固定於 **P-core CPU 10**、5 輪獨立重播（輪替方法順序，殘差 `< 0.1%`，CV 中位數 `0.7%`）之 `batch_benchmark` 結果，並同機實測對照原逐筆計時器的偏差。

**表 5-12：Update 延遲（batch 計時，ns/packet，15 條件平均 [最小, 最大]）與同串流配對差**

| $M$ | Cumulative | Periodic-Reset | Block $B=2$ | Block $B=4$ | Block $B=8$ | Block 相對 Periodic 平均差 | Block／Periodic 相對 Cumulative |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 400 | 13.2 [7.1, 17.9] | 15.5 [10.5, 19.9] | 15.6 [10.5, 19.8] | 15.9 [10.7, 20.0] | 16.4 [10.9, 21.0] | +0.4% 到 +5.7% | +19% 到 +26% |
| 1600 | 13.9 [9.0, 18.7] | 16.1 [10.6, 20.9] | 15.6 [10.6, 20.1] | 15.6 [10.6, 20.0] | 16.1 [10.7, 20.6] | −2.5% 到 +0.7% | +13% 到 +17% |
| 6400 | 13.8 [6.8, 21.1] | 15.9 [10.8, 23.2] | 15.9 [10.8, 21.6] | 16.0 [10.8, 20.5] | 16.1 [11.1, 20.4] | +0.5% 到 +2.4% | +17% 到 +20% |

![圖 5-15：同機逐筆計時（Instrumented / Per-packet）vs. Batch 計時反轉方法排序（M=1,600）](../SpaceSaving_CountSketch_Integrated/results/native-container/2026-12-07/20261207T151750Z-dbe7258/analysis/benchmark/plots/timing_method_comparison_M1600.png)

![圖 5-16：Batch 計時 Update 延遲分布（ns/packet，M=1,600）](../SpaceSaving_CountSketch_Integrated/results/native-container/2026-12-07/20261207T151750Z-dbe7258/analysis/benchmark/plots/update_ns_per_packet_M1600.png)

![圖 5-17：Batch 計時 Update 延遲分布（ns/packet，M=400）](../SpaceSaving_CountSketch_Integrated/results/native-container/2026-12-07/20261207T151750Z-dbe7258/analysis/benchmark/plots/update_ns_per_packet_M400.png)

![圖 5-18：Batch 計時 Update 延遲分布（ns/packet，M=6,400）](../SpaceSaving_CountSketch_Integrated/results/native-container/2026-12-07/20261207T151750Z-dbe7258/analysis/benchmark/plots/update_ns_per_packet_M6400.png)

**重要效能發現**：
1. **Update 成本同等級與排序反轉（推翻舊逐筆計時結論）**：
   - 在無逐筆時鐘幹擾的 Batch 計時下，**Block 與 Periodic-Reset 更新成本屬同一等級**（45 組同串流配對平均差介於 `−2.5%` 到 `+5.7%`，個別配對分散極大如 $B=4$ 介於 `−14.5%` 到 `+10.9%`，故不解讀這幾個百分點方向），而兩者皆因多層呼叫或重置邏輯比 Cumulative 慢 **`13–26%`**；Naive 與 Bound-Aware 共用同一 update 路徑。
   - **逐筆計時器偏差實證**：以同一 binary 執行相同查詢（3,375／3,375 次重播 checksum 完全相等），僅差在是否每次 update 呼叫 `steady_clock::now()`，逐筆計時每封包固定多出 **`11.8–14.1 ns`**（`1.73–2.09×` 膨脹）。更嚴重的是，在原 `windowed_experiment` 交錯迴圈中，Cumulative 看似最慢（`shift` $M=1600$：`29.4 ns`），但在獨立重播 Batch 計時下其實是最快的（`12.5 ns`），**原逐筆交錯計時直接反轉了方法排序**。這也說明 PR #7（[`results/linux/2026-12-01/RESULTS_ZH.md`](../SpaceSaving_CountSketch_Integrated/results/linux/2026-12-01/RESULTS_ZH.md)，ARM64 Linux VM 逐筆計時：`shift` $\alpha=1.0$ 單 run 更新 `56.5–69.1 ms`、查詢 `2.04–6.62 ms`）僅適合作為原始計時方法之歷史對照，不能作為絕對或跨方法更新排序依據。

**表 5-13：Query 延遲中位數（µs，全情境匯總）與換算單區間（$Q=50,000$ 封包）Update 成本佔比**

| $M$ | Cumulative (`topk`) | Periodic (`topk`) | Naive $B=2/4/8$ | Bound $B=2/4/8$ | Bound / Naive 倍率 | $B=8$ Query / Update 佔比（Naive / Bound） |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 400 | 14.1 µs | 14.5 µs | 30.5 / 27.2 / 24.3 µs | 43.8 / 46.8 / 49.3 µs | 1.46× / 1.79× / 2.10× | 3.0% / 6.0% |
| 1600 | 66.8 µs | 63.2 µs | 130.2 / 113.6 / 100.8 µs | 196.6 / 204.4 / 203.8 µs | 1.54× / 1.80× / 2.09× | 12.6% / 25.4% |
| 6400 | 268.3 µs | 99.6 µs | 257.4 / 304.9 / 357.5 µs | 379.1 / 501.9 / **679.9 µs** | 1.51× / 1.67× / 1.91× | **44.5% / 84.7%** |

*(註：上表 Query / Update 佔比為「中位數單次查詢時間 ÷ 50,000 筆 batch 更新時間」之推導指標，非 end-to-end 吞吐量；Bound-Aware $M=6400, B=8$ 的 P99 查詢延遲達 `1,115.7 µs`。)*

**表 5-14：Bound-Aware 查詢耗時結構拆解（`query_decomposition.csv`，中位數 µs）與輪替順序位置效應**

| $M$ | $B$ | `merge_rank` (µs) | `bound` 總計 (µs) | `cert+select` 推導 (µs) | `naive` (µs) | Bound − Naive (µs) | 位置效應（`query_op_position_effect.csv`） |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 400 | 2 / 4 / 8 | 42.1 / 43.9 / 45.8 | 43.8 / 46.8 / 49.3 | 1.7 / 3.0 / 2.9 | 30.5 / 27.2 / 24.3 | +13.7 / +20.4 / +25.4 | 3 種操作每次查詢輪替順序： |
| 1600 | 2 / 4 / 8 | 184.2 / 184.6 / 187.6 | 196.6 / 204.4 / 203.8 | 13.5 / 18.7 / 16.5 | 130.2 / 113.6 / 100.8 | +63.9 / +90.8 / +105.3 | • `bound` (位置 1/2/3): `132.5 / 131.3 / 125.6 µs` |
| 6400 | 2 / 4 / 8 | 362.8 / 483.7 / 637.7 | 379.1 / 501.9 / 679.9 | 24.7 / 13.6 / 34.1 | 257.4 / 304.9 / 357.5 | +129.1 / +204.3 / +327.3 | • `naive` (位置 1/2/3): `67.9 / 75.2 / 73.3 µs` |

*(註：上表顯示 Bound-Aware 的額外時間幾乎全數消耗在跨區塊聯集建立與中點排序 `merge_rank`（佔 93–97%），`cert+select` 檢查僅佔 `1.7–34.1 µs`；且操作輪替位置對中位數影響極微，排除冷熱快取偏誤。)*

![圖 5-19：Query 延遲隨總預算 M 與區塊數 B 變化（µs）](../SpaceSaving_CountSketch_Integrated/results/native-container/2026-12-07/20261207T151750Z-dbe7258/analysis/benchmark/plots/query_latency.png)

![圖 5-20：Accuracy vs. Query Latency 權衡圖（Naive vs. Bound-Aware）](../SpaceSaving_CountSketch_Integrated/results/native-container/2026-12-07/20261207T151750Z-dbe7258/analysis/benchmark/plots/accuracy_vs_query_latency.png)

2. **Query 成本隨 $M$ 與 $B$ 快速攀升**：舊草稿在 $M=1,600$ 逐筆計時下曾推論「查詢佔比總是在 10% 以下」，但扣除逐筆計時灌水並擴展至高預算後，實體機 Batch Benchmark 顯示：在 $M=1,600$ 時 Naive $B=8$ 已達 update 成本的 `12.6%`、Bound $B=8$ 達 `25.4%`；至 $M=6,400, B=8$ 時更分別攀升至 **`44.5%`** 與 **`84.7%`**。查詢愈頻繁、$M$ 愈大，Bound-Aware 的查詢成本就越不可忽視。
3. **記憶體開銷**：常駐結構每 counter 約 `128 bytes`（$M=1,600$ 下 Periodic `204,936 B`，Block $B=2/4/8$ 為 `205,176 / 205,464 / 206,040 B`，每 Block 僅多 `120–138 B`，總差異 `< 0.6%`）。Peak RSS 探測因 2M 封包輸入串流（8 MB）主導而僅有 `0–1.8 MB` 增量，無法分辨方法差異；查詢聯集暫存空間（至多 $\le M$ 個候選）未單獨量測。

---

## 第 6 章：研究限制與威脅聲明（Threats to Validity）

1. **合成流量為主與單一短暫真實 Trace**：主網格與 Sweep 皆為合成流量（Zipf 背景 + 注入 Episode），且 `static` 使用 10K ID、`shift` 等使用前後各 5K ID；補充的 MAWI 真實 Trace（A5）僅涵蓋單一鏈路、單一時段開頭約 18 秒之 5 段連續片段（非獨立樣本），不得無條件推論至所有網際網路環境。
2. **封包計數視窗語義**：視窗以封包數 $W$ 計（MAWI Trace 上 $W=100,000$ 約 `0.2 秒`），與時間視窗（秒／分鐘級）在速率波動下語義不同，結論不可直接外推至時間視窗。
3. **主網格查詢間隔與區塊邊界限制**：`BlockWindowedSpaceSaving` 僅支援 $t \ge W$ 且 $t \bmod (W/B) = 0$ 之對齊查詢，不支援任意時刻或查詢當下變更視窗大小。主網格以 $Q=W/2$ 評估，使 RQ2「$B=2$ 最佳」僅適用於 $Q=W/2$ 網格；若需更頻繁查詢（如 $W/8$），需參考 A6 細粒度結論。
4. **取樣式偵測延遲**：延遲僅於每隔 $Q = 50,000$ 筆查詢點取樣量測，解析度不足以區分 Periodic 與 Block 的細微反應時間。
5. **非獨立配對與描述性統計**：主網格每格 9 組配對來自 $3 \alpha \times 3$ Seed（MAWI 為 5 個連續片段），並非獨立樣本，故僅報告平均、SD、範圍與勝／平／負次數，不做統計顯著性檢定。
6. **預先登記後之實作與門檻揭露**：A4 的「平均每 run 少於 5 查詢不解讀」門檻係在看過部分早期 A4 結果後才訂定（改用更嚴格之任一 run 門檻結論不變）；A5 在程式實作期間看過 3 次 Trace 統計／早期小段輸出，但 pre-registration 規則事先提交且未改動。`repeated` 之切換固定自封包 0 開始（相位由間隔決定），未測隨機相位。
7. **單機效能環境限制**：Batch Benchmark 僅於單一 i7-12700KF 實體機上以預設 `powersave` governor、Turbo 開啟狀態下量測（執行期間同機開發容器靜置未工作）；Peak RSS 探測解析度不足以區分各方法，查詢暫存空間亦未單獨量測。
8. **準確率 CSV 計時欄位不可使用**：`sensitivity/`、`challenging/`、`sweeps/` 內保留之 `update_ms`、`query_ms`、`runtime_ms` 屬併行逐筆計時，僅供欄位相容，效能比較一律以 `batch_benchmark` 為準。
9. **未實作競品與 Figure 6 部分重現**：未實作 FSW、Memento、Floating Top-k 或 Expiration Filter（僅作相關文獻討論），亦不宣稱本專題為 FSW 完整重現；Figure 6 未實作 Probabilistic-InPlace 且尚未於實體機重跑時間。
10. **文獻核對範圍**：除 Homem & Carvalho (2011) 全文精讀對照外，其餘相關文獻僅核對書目資料與摘要（`docs/RELATED_WORK.md`），未逐篇核對全文每項定理假設。

---

## 第 7 章：最終結論與實務選型建議

綜合第 4 章手算驗證與 16 項 Correctness Audit、第 5.4 節 9 種合成情境（含 6 預算 Periodic Sensitivity 與 Challenging 主網格）、第 5.5 節 A3／A4／A6 及 MAWI 真實 Trace（A5），以及第 5.6 節實體機 Batch Benchmark，本專題針對五項研究問題提出以下最終結論：

### 7.1 對準確度、粒度與切換機制的結論（RQ1 & RQ2）
- **核心優勢完全來自「非對齊查詢的完整 $W$ 覆蓋」**：在對齊邊界（$t = nW$），Periodic-Reset 以完整 $M$ 個 counter 看完整 $W$，表現已達 `99.7–100%`（324 格中有 291 格 Block 並未勝出）。唯有當熱門 Flow 在一個 $W$ 內出現又消失（或跨越 Reset 邊界）且必須在邊界之間查詢時，Periodic 因丟失 Reset 前片段使 Recall 掉至 `78–82%`（MAWI 5-tuple 甚至卡在 `~73%`，增 $M$ 無救），此時 Block-based（$M/B \ge 200$）展現決定性優勢：合成動態情境領先 **`+6.8` 到 `+10.0 pp`**（非對齊 `+16` 到 `+20 pp`），MAWI 5-tuple 非對齊領先 **`+19.3` 到 `+26.9 pp`**（60/60 格 5/5 勝）。
- **高基數低記憶體是 Block-based 的明確弱點**：將 $M$ 平分給 $B$ 個區塊會放大每區塊替換誤差；在 `highcard` 且 $M=400$ 下，Block 輸給 Periodic `−10` 到 `−28 pp`（$M=1600, B=8$ 亦輸 `−6.2` 到 `−8.7 pp`）。
- **區塊數 $B$ 的選擇取決於「查詢頻率需求」而非越多越好**：在 $Q=W/2$ 網格下，$B=2$ 在 51/54（Naive）與 54/54（Bound-Aware）格中最佳；增大 $B$ 的價值在於解鎖更細的查詢粒度（例如 $B=8$ 支援每 $W/8$ 查詢，在 $M=1,600$ 時 Naive $B=8$ 於多數情境全相位維持 `≥ 99.4%`）。

### 7.2 對 Bound-Aware 認證與效能的結論（RQ3 & RQ4）
- **認證 100% 健全，但中點排序在動態與真實流量反而較差**：Bound-Aware 在全部 44,078 次（主網格）與 3,730 次（MAWI）認證查詢達成 **100% 集合正確性**且 `bound_violations = 0`，但認證率高度受 $M/B$ 支配（通常需 $M/B \ge 400$ 才穩定達 `> 96%`）。然而在 `switching`/`burst` 與 MAWI Trace（$M/B \le 100$）上，因未追蹤區塊的保守上界 $\min_b$ 膨脹短命熱門 Flow 的中點，Bound-Aware 的 Recall 反而不如 Naive（5-tuple $M=400, B=8$ 低 `11.8 pp`）。
- **Update 同等級，Query 在高預算不可忽視**：Batch 計時證實 Block 與 Periodic 的 Update 成本同等級（約 `15.5–16.4 ns/packet`，比 Cumulative `13.2–13.9 ns` 慢 `13–26%`），原逐筆計時反轉方法排序。Bound-Aware 查詢延遲約為 Naive 的 `1.5–2.1×`，在 $M=6,400, B=8$ 時中位數達 `680 µs`，以 $Q=50,000$ 換算高達單區間 Update 成本的 `84.7%`（Naive `44.5%`）。常駐記憶體同 $M$ 下各方法差異 `< 0.6%`（$M=1,600$ 約 `205 KB`）。

### 7.3 實務選型建議（RQ5）

**表 7-1：固定預算 $M$ 下四種方法設計之優缺點總表與實務選型指南**

| 應用條件與監控需求 | 推薦方案 | 核心依據與參數建議 |
| --- | --- | --- |
| 僅需在固定視窗邊界（$t = nW$）回報結果 | **Periodic-Reset** | 對齊查詢 291/324 格不輸甚至優於 Block、查詢最快、無合併暫存空間 |
| 需在區塊邊界間查詢完整最近 $W$ 筆、熱門 Flow 快速更替、**只需排名不需認證** | **Naive Block Merge** | 非對齊勝 Periodic `+16–27 pp`（合成動態與 MAWI 5-tuple）；避開 Bound-Aware 在短命 Flow 的膨脹損失且查詢快 `1.5–2×`。建議 $M/B \ge 200$，查 $W/2$ 選 $B=2$，查 $W/8$ 選 $B=8$ |
| 需回答「**本次 Top-k 結果是否可保證正確**」 | **Bound-Aware Block Merge** | 認證查詢 100% 正確（44,078 + 3,730 次全對）；建議確保 $M/B \ge 400$ 以維持高認證率，並注意高 $M$ 下查詢成本 |
| 高基數海量單次 Flow 且記憶體極度受限（$M$ 很小） | **Periodic-Reset（避免大 $B$）** | `highcard` $M=400$ 時 Block 落後 Periodic `−10` 到 `−28 pp` |
| 流量分布變動環境（任何需要忘記歷史的情境） | **切勿使用 Cumulative** | `shift` `68%`、`switching` `50%`、`repeated` `25%`，增加 $M$ 至 10,000 亦無法改善 |

---

## 參考資料

1. Metwally, A., Agrawal, D., & El Abbadi, A. (2005). *Efficient Computation of Frequent and Top-k Elements in Data Streams*. ICDT 2005, 398–412. https://doi.org/10.1007/978-3-540-30570-5_27
2. Metwally, A., Agrawal, D., & El Abbadi, A. (2005). *Efficient Computation of Frequent and Top-k Elements in Data Streams*. UCSB Technical Report 2005-23.
3. Homem, N., & Carvalho, J. P. (2011). *Finding Top-k Elements in a Time-Sliding Window*. Evolving Systems, 2, 51–70. https://doi.org/10.1007/s12530-010-9020-z
4. Charikar, M., Chen, K., & Farach-Colton, M. (2002). *Finding Frequent Items in Data Streams*. ICALP 2002.
5. Agarwal, P. K., Cormode, G., Huang, Z., Phillips, J. M., Wei, Z., & Yi, K. (2013). *Mergeable Summaries*. ACM TODS, 38(4). https://doi.org/10.1145/2500128
6. Ben Basat, R., Einziger, G., Friedman, R., & Kassner, Y. (2016). *Heavy Hitters in Streams and Sliding Windows*. IEEE INFOCOM 2016. https://doi.org/10.1109/INFOCOM.2016.7524364
7. Ben Basat, R., Einziger, G., Friedman, R., & Kassner, Y. (2018/2022). *Memento: Making Sliding Windows Efficient for Heavy Hitters*. ACM CoNEXT 2018 / IEEE/ACM ToN 2022. https://arxiv.org/abs/1810.02899
8. Song, L., Liu, Q., Ge, J., & Ge, Y. (2019). *Top-k Frequent Items and Item Frequency Tracking over Sliding Windows of Any Size*. Information Sciences, 475, 100–120. https://doi.org/10.1016/j.ins.2018.09.066
9. Han, Z., Huang, X., Sun, Y., Liu, Y., & Chen, S. (2025). *Expiration Filter: Mining Recent Heavy Flows in High-Speed Networks*. Computer Networks, 258, 111010. https://doi.org/10.1016/j.comnet.2024.111010

### 第三方授權與實驗檔案索引
- 底層 `SpaceSaving` 實作參考 Graham Cormode `frequent-items` LCU 結構，授權聲明見 [`SpaceSaving_CountSketch_Integrated/THIRD_PARTY_NOTICES.md`](../SpaceSaving_CountSketch_Integrated/THIRD_PARTY_NOTICES.md) 與 [`figure6/THIRD_PARTY_NOTICES.md`](../figure6/THIRD_PARTY_NOTICES.md)。
- 實體機 Container 最終報告與 Run 索引：[`SpaceSaving_CountSketch_Integrated/results/native-container/RESULTS_ZH.md`](../SpaceSaving_CountSketch_Integrated/results/native-container/RESULTS_ZH.md)、[`SpaceSaving_CountSketch_Integrated/results/native-container/README.md`](../SpaceSaving_CountSketch_Integrated/results/native-container/README.md)。
- 歷史 Linux VM（2026-12-01）參考：[`SpaceSaving_CountSketch_Integrated/results/linux/2026-12-01/RESULTS_ZH.md`](../SpaceSaving_CountSketch_Integrated/results/linux/2026-12-01/RESULTS_ZH.md)。
