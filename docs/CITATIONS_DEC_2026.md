# Independent Live Verification Report: Citations, Views & Downloads (25 Dec 2026)

- **Verification Timestamp (UTC):** `2026-12-25T13:15:41Z`
- **Scope:** Line-by-line recheck of an internal citation report. "Report" below means that earlier document.
- **Limits:** Counts are floors on public records found that day. A citation shows that a work was referenced, not that it was checked or endorsed. None of the citing works is peer reviewed yet.
- **Method:** Direct public REST API and HTTP verification (Zenodo API, OpenAlex API, arXiv API + full HTML, Wolfram MathWorld HTML, GitHub API, Semantic Scholar API, tomdco.com HTML). All requests ran politely within documented rate limits; zero endpoints were blocked or left unchecked.

## 1. Headline Verification Table

| Metric | Report Claim | Live Verified Value | Status |
| :--- | :--- | :--- | :--- |
| Zenodo works (owner 2045934, deduplicated concepts) | 702 (699 Correia, Tomas + 3 Toolbloxindex lab) | 702 (699 Correia, Tomas + 3 Toolbloxindex lab) | **CONFIRMED** |
| Zenodo versions (owner 2045934) | 1,586 (1,552 Correia + 34 Toolbloxindex lab) | 1,586 (1,552 Correia + 34 Toolbloxindex lab); cross-checked via all_versions queries: 1,178 - 3 + 411 = 1,586 | **CONFIRMED** |
| Zenodo combined views / unique views | 20,184 views / 19,305 unique views (19,780/18,930 Correia + 404/375 Toolbloxindex lab) | 20,184 views / 19,305 unique views (19,780/18,930 Correia + 404/375 Toolbloxindex lab) | **CONFIRMED** |
| Zenodo combined downloads / unique downloads | 34,344 downloads / 33,586 unique downloads (34,169/33,448 Correia + 175/138 Toolbloxindex lab) | 34,344 downloads / 33,586 unique downloads (34,169/33,448 Correia + 175/138 Toolbloxindex lab) | **CONFIRMED** |
| Zenodo medians (views / downloads per concept) | median 20 views / 44 downloads | median 20 views / 44 downloads (unique medians: 20 / 43) | **CONFIRMED** |
| Zenodo excluded non-owner namesakes | 3 records excluded: 19775100, 21889848, 23863307 | 3 records confirmed non-owner (owners 1366679, 1819460, 1802380); 6 additional 'Tomas Correia' first-last records also all non-owner | **CONFIRMED** |
| Zenodo credit-metadata ('Toolbloxindex lab') | 411 versions across 207 concepts carry 'Toolbloxindex lab' | 411 versions across 207 unique concepts (all owner 2045934) | **CONFIRMED** |
| OpenAlex citing works (author A5144354348) | 134 = 86 self-citations + 48 independent indexed (49 known incl. Rhys Chappell 25134829) | 134 unique citing works = 86 self + 48 independent (246 citation edges = 193 self + 53 independent); all 48 match report items 1-to-1, only Chappell 25134829 unlinked | **CONFIRMED** |
| OpenAlex ORCID mismatch on A5144354348 | ORCID mismatch (0009-0003-5536-3714 vs 0009-0002-4052-0142) | STILL LIVE: A5144354348 carries 0009-0003-5536-3714 (a different researcher with the same name, with 2 of their Zenodo records W7202123144 & W7225065506 merged in, 0 citations); real ORCID 0009-0002-4052-0142 has 0 OpenAlex author profiles | **CONFIRMED** |
| Independent citing works total (floor) | at least 49, from 35 author groups (preprints + 1 software deposit; none peer-reviewed) | All 49 report items verified (7/7 arXiv + 42/42 Zenodo); PLUS 4 newly surfaced Dec 23-25 Zenodo citing works verified -> live floor is at least 53 works from 38 author groups (or 39 separating 2 distinct Anonymous Zenodo accounts). Note: 3 Zenodo records (#7, #17, #19) are typed 'software' on Zenodo, not 1; 2 new works are typed 'dataset'. None peer-reviewed. | **UPDATED** |
| Independent citing arXiv preprints | 7 arXiv preprints (2612.19759, 2612.19879, 2612.28892, 2612.33470, 2612.34631, 2612.35992, 2612.39642) | 7/7 verified live on arXiv API and full HTML text; every cited Zenodo DOI and arXiv:2612.27195 confirmed verbatim | **CONFIRMED** |
| Wolfram MathWorld editorial citations | at least 15 entries / 19 citations (floor) | 15/15 listed URLs returned HTTP 200; exact 19 bibliographic reference citations to Correia, T. confirmed (every per-page count matched 100%) | **CONFIRMED** |
| External reuse: formal-conjectures PR #9281 | google-deepmind/formal-conjectures PR #9281 (merged 10 Dec 2026) | Merged 2026-12-10T10:58:35Z by boraberk; GraphConjecture392b.lean explicitly cites Tomas Correia & PALOMAR-2026-11-28-000048 | **CONFIRMED** |
| External reuse: Heilbronn site PR #493 | Heilbronn site PR #493 (merged 14 Dec 2026) | tejstead/heilbronn-site PR #493 merged 2026-12-14T23:00:00Z; marks square n=11 proven credited to Tomas Correia (plus earlier merged PR #434 on 2026-12-12T22:51:40Z by rhyschappell added reference correia-2026-square11 / doi:10.5281/zenodo.24895662) | **CONFIRMED** |
| Semantic Scholar author 2598366828 | 104 papers, citationCounts sum 26 | HTTP 200: paperCount=104 (papers array returns 119), author-level citationCount=0, sum(paper.citationCount)=26 across 22 cited papers | **CONFIRMED** |
| Toolbloxindex/solved-problems CITATION.cff | lists entity 'Solved Problems project' | HTTP 200: authors: [{name: 'Solved Problems project'}], version 1.0.0, date-released 2026-11-26 | **CONFIRMED** |
| tomdco.com/research catalogue count | 857 results (25 Dec 2026) | HTTP 200: JSON-LD ItemList reports numberOfItems=857 | **CONFIRMED** |

## 2. Discrepancies, Caveats & Newly Surfaced Works

1. **[UPDATE (NEWLY SURFACED WORKS)] Independent Citing Works (Zenodo Dec 23-25, 2026):** Live Zenodo search for Dec 23-25 non-owner deposits mentioning 'Correia' surfaced 4 additional verified independent citing works not yet in OpenAlex or the 49-item report: (1) Zenodo 25627414 (KLambdaRMA Research, 25 Dec 2026, dataset, cites 25258395/25260744), (2) Zenodo 25618485 (Roberto Blanco Gomez, 25 Dec 2026, dataset, builds directly on 25420203 and reuses verify.py unchanged), (3) Zenodo 25580179 (FormalChem Collaboration & Keqin Hu, 23 Dec 2026, publication, cites ERK network preprint 25021460), and (4) Zenodo 25523552 (Werner Alois Stanggassinger, 23 Dec 2026, publication, cites volume-determinant preprint 24871989). This raises the live floor from 49 works / 35 groups to 53 works / 38 author groups (or 39 if splitting the two Anonymous Zenodo accounts).
2. **[MINOR ERROR] Report Section 1, Entry #20 (Zenodo 25457983):** Report lists 'Daniel Blanco Gomez - Zenodo 25457983'. Live Zenodo metadata lists creator 'Blanco Gomez, Roberto' (owner 1915386). First name should be Roberto, not Daniel.
3. **[MINOR CLASSIFICATION DISCREPANCY] Headline 'preprints + 1 software deposit':** Report highlights only #7 (Akira Okayama, Zenodo 25362725) as a software deposit. Live Zenodo metadata shows 3 of the 42 Zenodo citing records have resource_type='software' (all three by Akira Okayama, owner 2100055: #7 25362725/25362726, #17 25437319, and #19 25437391, each a Lean 4 repository zip with embedded proof notes). Additionally, 2 of the 4 newly discovered citing works (25627414, 25618485) have resource_type='dataset'.
4. **[COUNTING NUANCE] Headline '35 author groups' (Anonymous accounts):** Among the 49 report items, collapsing all 3 'Anonymous' deposits (#15 25349269, #21 25462517, #22 25462853) into one group yields exactly 35 author groups (34 in OpenAlex + Rhys Chappell). However, live Zenodo owner IDs show #15 belongs to owner 1786619 while #21 and #22 belong to owner 1333512, meaning there are 36 distinct author/account groups among the 49 items (and 39 including the 3 newly surfaced author groups).
5. **[TECHNICAL NOTE] Zenodo API stats field semantics:** In Zenodo's REST API, stats.views / stats.unique_views / stats.downloads / stats.unique_downloads represent ALL-VERSIONS concept totals, whereas stats.version_views / stats.version_downloads represent ONLY the single record version. Summing latest-record concept stats gives exact totals (20,184 views / 34,344 downloads), whereas summing stats.version_* on latest records alone would severely undercount (14,012 views / 21,539 downloads).
6. **[TECHNICAL NOTE] OpenAlex A5144354348 profile integrity & Toolbloxindex lab split:** OpenAlex A5144354348 still carries wrong ORCID 0009-0003-5536-3714 (a different researcher with the same name) and merges 2 namesake records (W7202123144, W7225065506, both 0 citations), giving works_count=709 (708 returned via /works filter). Meanwhile, the 3 'Toolbloxindex lab' concepts are indexed under a separate OpenAlex author A5165166250 (3 works, 0 citations). Rhys Chappell (25134829) IS indexed in OpenAlex as W7250720982, but OpenAlex only parsed 2 references from its multi-PDF bundle (neither Correia), explaining the exact 48 vs 49 gap.
7. **[BONUS FINDING] External reuse: additional merged Heilbronn PR #434:** Prior to tejstead/heilbronn-site PR #493 (merged 14 Dec 2026), PR #434 by rhyschappell (merged 2026-12-12T22:51:40Z) already added 'correia-2026-square11' (doi:10.5281/zenodo.24895662) to data/curated/references.json and credited Tomas Correia in changelog.json. Two other formal-conjectures PRs matched 'Correia' in GitHub search (#9746 closed unmerged; #11260 open, cites different mathematician David Munha Correia) and were correctly excluded.

### Newly Discovered Independent Citing Works (4 Zenodo Deposits, Dec 23-25, 2026)

| Zenodo ID (Concept) | Created | Creators | Resource Type | Title | Cited Correia Work(s) | New Author Group? |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `25627414` (`25627413`) | 2026-12-25 | KΛRMA Research | dataset | Improved upper bounds for general nonbinary codes A_q(n, d) (q = 3, 4, 5): exact certificates and verification | 25258395 (v1); 25260744 (v2, concept 25258394) | Yes |
| `25618485` (`25618484`) | 2026-12-25 | Blanco Gómez, Roberto | dataset | A lower bound of 0.8383 for Lebesgue's universal covering problem: designed Reuleaux test bodies, block certificate with links, and verifiers | 25420203 (concept 25420202) | No (same author as #20) |
| `25580179` (`25106428`) | 2026-12-23 | FormalChem Collaboration, Hu, Keqin | publication | Tristability and Five Positive Steady States in the Full ERK Dual-Site Phosphorylation Network: Disproof of Conjecture 5.10 and a Complete Lean 4 Formalization | 25021460 (concept 25002164) | Yes |
| `25523552` (`23156040`) | 2026-12-23 | Stanggassinger, Werner Alois | publication | Vol-Det, Fox, Hoste and a conjecture of Hirasawa–Murasugi for all prime alternating knots with at most 19 crossings, Fox and Hoste with at most 22 | 24871989 (concept 24866510) | Yes |

## 3. Zenodo Public API Full Enumeration (Owner ID `2045934`)

- **Stats Field Semantics Verified:** Zenodo's `stats.views`, `stats.unique_views`, `stats.downloads`, and `stats.unique_downloads` are **all-versions concept totals**, whereas `stats.version_*` are **single-version** counts (latest-version-only sums are 14,012 views / 21,539 downloads).
- **Combined (702 concepts, 1,586 versions):** 20,184 views (19,305 unique), 34,344 downloads (33,586 unique); medians 20 views / 44 downloads (unique medians 20 / 43); means 28.75 views / 48.92 downloads.
- **Correia, Tomas subset (699 concepts, 1,552 versions):** 19,780 views (18,930 unique), 34,169 downloads (33,448 unique).
- **Toolbloxindex lab subset (3 concepts, 34 versions; records `24861503`, `24879451`, `24881560`):** 404 views (375 unique), 175 downloads (138 unique).
- **Version Count Dual Cross-Check:** `sum(version_index + 1)` across all 702 latest records = **1,586**; independently, `all_versions=true` totals give `1,178` (`Correia, Tomas`) - `3` (namesake versions) + `411` (`Toolbloxindex lab`) = **1,586**.
- **Credit-Metadata Check:** Querying `creators.name:"Toolbloxindex lab"` with `all_versions=true` returns **411** versions across **207** unique concepts (all owner `2045934`), exactly matching the report.
- **Excluded Namesakes:** Confirmed 3 non-owner records under `creators.name:"Correia, Tomas"`: `19775100` (owner `1366679`), `21889848` (owner `1819460`), and `23863307` (owner `1802380`). Six additional records under `creators.name:"Tomas Correia"` (first-last order) are all non-owner (`0` owned by `2045934`).

### Top 5 by Concept Downloads

| Rank | Record ID (Concept) | Downloads (Unique) | Views (Unique) | Versions | Title |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | `24877129` (`24856508`) | **226** (214) | 93 (87) | 5 | Infinite smooth concordance order for generalized Conway knots with 3 ≤ r ≤ 20 and every nonzero twist (computer-assisted) |
| 2 | `24877091` (`24842694`) | **214** (209) | 162 (153) | 11 | Every finite planar cover of K₁,₂,₂,₂ has fold at least 30 |
| 3 | `24963225` (`24955343`) | **185** (170) | 61 (58) | 2 | Degree-truncated ten-choosability of planar graphs from three-neighbor Gallai certificates and degree-four singletons |
| 4 | `25071422` (`25013106`) | **185** (176) | 51 (49) | 4 | Positive hyperbolic periodic orbits in fully open reaction paths with everywhere Hurwitz Jacobians |
| 5 | `24895662` (`24876834`) | **185** (172) | 117 (106) | 5 | The eleven-point Heilbronn value in the unit square is 1/27 (computer-assisted) |

### Top 5 by Concept Views

| Rank | Record ID (Concept) | Views (Unique) | Downloads (Unique) | Versions | Title |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | `24873758` (`24862207`) | **265** (226) | 117 (114) | 3 | Every knot closure of a positive length-41 four-braid followed by three negative full twists has Jones polynomial different from 1: a computer-assisted proof |
| 2 | `24958659` (`24876328`) | **258** (246) | 161 (158) | 4 | A positive lower proportion of primes are conjugacy class counts of nonabelian, non-Frobenius groups of odd order less than 81 times the class count |
| 3 | `24868902` (`24868901`) | **254** (230) | 50 (49) | 1 | No Two-Edge Cut Contains Exactly One Suppression Edge in the Suppressed Connected Bridgeless Exterior of a 12-Cycle in a Smallest Counterexample to Tutte's Nowhere-Zero 5-Flow Conjecture |
| 4 | `25021526` (`24981058`) | **244** (234) | 119 (118) | 4 | Langlands-dual monomial inequalities define Kashiwara embedding images in symmetrizable type for every adapted sequence |
| 5 | `25051342` (`24983067`) | **215** (212) | 144 (142) | 4 | Dyadic integrality of every entry of the half-plane percolation kernel |

## 4. OpenAlex Public API (`A5144354348`)

- **Author Profile Summary:** `works_count = 709` (708 returned via `/works?filter=author.id:A5144354348`), `cited_by_count = 246`, `h_index = 5`.
- **Citing Works Split (EXACT MATCH):** **134** unique citing works = **86** self-citations + **48** independent indexed works (**246** total citation edges = **193** self + **53** independent across 120 cited works).
- **1-to-1 Cross-Check vs Report 49:** All 48 independent indexed works in OpenAlex match 48 of the 49 report items 1-to-1 (4 match by concept DOI vs version DOI: `24756892`=#1, `25110576`=#9, `25212943`=#11, `25403145`=#17). The sole missing item from OpenAlex is Report #3 (Rhys Chappell, Zenodo `25134829`), which is indexed as `W7250720982` but has only 2 parsed references (`W1963549572`, `W7243457026` Ethan Hendren) and misses Correia.
- **ORCID Mismatch (STILL LIVE):** `A5144354348` displays `https://orcid.org/0009-0003-5536-3714` (a different researcher with the same name) and merges 2 of their Zenodo records (`W7202123144`, `W7225065506`, both 0 citations). Correia's actual Zenodo ORCID `0009-0002-4052-0142` returns 0 OpenAlex author profiles. Separately, `Toolbloxindex lab` is indexed as `A5165166250` (3 works, 0 citations).

## 5. All 7 Independent Citing arXiv Preprints

| arXiv ID | Live Authors | Published | Source Checked | Cited Correia Work(s) Verified | Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `arXiv:2612.19759` | Yan Xiao, Yiming Gong | 2026-12-12 | html (200) | `10.5281/zenodo.24986263` (ref [5], cited in §1.1, §7.4, Ex. D.2) | **CONFIRMED** |
| `arXiv:2612.19879` | Ting Huang, Yanbo Zhang, Yaojun Chen | 2026-12-12 | html (200) | `10.5281/zenodo.24920487` (ref [7]) | **CONFIRMED** |
| `arXiv:2612.28892` | Moritz Gangl | 2026-12-17 | html (200) | Gog & Magog pentagons preprint (ref [5], §8 Independent work) | **CONFIRMED** |
| `arXiv:2612.33470` | Hongyang Wang | 2026-12-20 | html (200) | Zenodo `25409837` (ref [10], Borodin-Kostochka threshold 279) | **CONFIRMED** |
| `arXiv:2612.34631` | Aabhas Gulati, Ion Nechita, Sang-Jun Park | 2026-12-21 | html (200) | `arXiv:2612.27195` (Correia & Faisal [CF26]) + `10.5281/zenodo.25118710` ([Cor26]) | **CONFIRMED** |
| `arXiv:2612.35992` | Minyu Chen, Guoqiang Li | 2026-12-21 | html (200) | `10.5281/zenodo.25110264` (ref [COR26], §1.2, §6.1) | **CONFIRMED** |
| `arXiv:2612.39642` | Ivan Filković | 2026-12-23 | html (200) | `10.5281/zenodo.24876550` (ref [4], plane thrackles 1991/1602) | **CONFIRMED** |

## 6. Zenodo Independent Citing Records Verification (All 42 Metadata + 20 Deep File Checks)

- **All 42 / 42** Zenodo citing records listed in Report Section 1 exist on Zenodo (`HTTP 200`), and **all 42 / 42** are verified non-Correia authorship (none owned by `2045934`, none listing Correia as creator).
- **41 / 42** are independently verified as citing `A5144354348` in OpenAlex; the 42nd (#3 Rhys Chappell `25134829`) is verified via Zenodo metadata description, `README.md`, and `tejstead/heilbronn-site` PR #434 (`10.5281/zenodo.24895662`).
- **20 / 20** deep file/PDF/archive spot-checks passed (`file_mentions_correia = True` on every single one): `#1, #2, #3, #4, #7, #8, #12, #15, #21, #23, #24, #29, #32, #33, #37, #45, #46, #47, #48, #49`.

### Required Spot-Check Highlights

| Report # | Report ID (Resolved ID) | Live Creators (Owner) | Type | Citation Evidence Verified |
| :--- | :--- | :--- | :--- | :--- |
| #1 | `24771115` (`24771115`) | Schubr, Scott (`2018575`) | publication | OpenAlex `W7242101263`, Zenodo metadata, Full PDF/archive text |
| #2 | `25135474` (`25135474`) | Schubr, Scott (`2018575`) | publication | OpenAlex `W7250719320`, Zenodo metadata, Full PDF/archive text |
| #3 | `25134829` (`25134829`) | Chappell, Rhys (`2090547`) | publication | Zenodo metadata, Full PDF/archive text (README.md + Zenodo description + heilbronn-site PR #434; unlinked in OpenAlex) |
| #7 | `25362725` (`25362726`) | Okayama, Akira (`2100055`) | software | OpenAlex `W7252677285`, Zenodo metadata, Full PDF/archive text (related_identifiers cites `10.5281/zenodo.25292879` + verified inside zip) |
| #20 | `25457983` (`25457983`) | Blanco Gómez, Roberto (`1915386`) | publication | OpenAlex `W7253493564`, Zenodo metadata (NOTE: Report says 'Daniel', live is 'Roberto') |
| #23 | `25503092` (`25508260`) | Wu, Peiwei, Peng, Qian (`2061518`) | publication | OpenAlex `W7253810994`, Full PDF/archive text |
| #29 | `25487033` (`25487034`) | Song, Hohyeon (`2094086`) | publication | OpenAlex `W7253867444`, Zenodo metadata, Full PDF/archive text |
| #33 | `25536234` (`25560179`) | Choi, Junhui (`2119791`) | publication | OpenAlex `W7254001781`, Zenodo metadata, Full PDF/archive text |
| #45 | `24767320` (`25599602`) | Schubr, Scott (`2018575`) | publication | OpenAlex `W7242458157`, Zenodo metadata, Full PDF/archive text |
| #46 | `25534788` (`25534789`) | Ma, Haobo, Zhang, Wenlin (`1399008`) | publication | OpenAlex `W7253962105`, Full PDF/archive text |
| #47 | `25572802` (`25572803`) | Benenson, Adam (`2085001`) | publication | OpenAlex `W7254192014`, Full PDF/archive text |
| #48 | `25552443` (`25552444`) | Demin, Daniil (`2085274`) | publication | OpenAlex `W7254205098`, Full PDF/archive text |
| #49 | `25293207` (`25510771`) | Henriksson, Adam (`1978395`) | publication | OpenAlex `W7252543625`, Full PDF/archive text |

## 7. Wolfram MathWorld Editorial Citations (All 15 URLs)

| # | MathWorld Entry | HTTP | Claimed | Verified Refs | Page Correia Mentions | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | `DominationNumber.html` | 200 | 1 | 1 | 2 | **CONFIRMED** |
| 2 | `InverseTangent.html` | 200 | 2 | 2 | 4 | **CONFIRMED** |
| 3 | `Jacobi-StirlingNumbers.html` | 200 | 1 | 1 | 2 | **CONFIRMED** |
| 4 | `Stack-SortablePermutation.html` | 200 | 1 | 1 | 2 | **CONFIRMED** |
| 5 | `TypeBStirlingNumbers.html` | 200 | 1 | 1 | 2 | **CONFIRMED** |
| 6 | `Node-Kayles.html` | 200 | 1 | 1 | 2 | **CONFIRMED** |
| 7 | `CW-Complex.html` | 200 | 1 | 1 | 2 | **CONFIRMED** |
| 8 | `ParacompactSpace.html` | 200 | 1 | 1 | 2 | **CONFIRMED** |
| 9 | `BunkbedConjecture.html` | 200 | 2 | 2 | 5 | **CONFIRMED** |
| 10 | `GraphGrabbingGame.html` | 200 | 1 | 1 | 4 | **CONFIRMED** |
| 11 | `PPT-SquaredConjecture.html` | 200 | 2 | 2 | 3 | **CONFIRMED** |
| 12 | `HappyEndProblem.html` | 200 | 2 | 2 | 4 | **CONFIRMED** |
| 13 | `SendovConjecture.html` | 200 | 1 | 1 | 3 | **CONFIRMED** |
| 14 | `YoungTableau.html` | 200 | 1 | 1 | 2 | **CONFIRMED** |
| 15 | `PolynomialFreiman-RuzsaTheorem.html` | 200 | 1 | 1 | 2 | **CONFIRMED** |
| **Total** | **15 / 15 entries** | **All 200** | **19** | **19** | - | **CONFIRMED** |

## 8. External Reuse PRs, Semantic Scholar & Repository Metadata

- **`google-deepmind/formal-conjectures` PR #9281:** CONFIRMED merged `2026-12-10T10:58:35Z` by `boraberk`. `FormalConjectures/WrittenOnTheWallII/GraphConjecture392b.lean` explicitly cites Tomas Correia and `PALOMAR-2026-11-28-000048`.
- **`tejstead/heilbronn-site` PR #493:** CONFIRMED merged `2026-12-14T23:00:00Z` by `tejstead`. Marks square `n = 11` proven, credited to Tomas Correia (`value 1/27`, mapping `square/11` -> `correia-2026-square11`). Bonus: earlier merged PR **#434** (`2026-12-12T22:51:40Z` by `rhyschappell`) added `correia-2026-square11` (`doi:10.5281/zenodo.24895662`) to `references.json` and credited Correia in `changelog.json`.
- **Semantic Scholar (`2598366828`):** CONFIRMED via public API (`HTTP 200`, not rate-limited). `paperCount = 104` (returned papers array length `119`), author-level `citationCount = 0`, sum of per-paper `citationCount` = **26** across 22 cited papers.
- **`Toolbloxindex/solved-problems` `CITATION.cff`:** CONFIRMED (`HTTP 200`). Lists `authors: - name: "Solved Problems project"`, `version: "1.0.0"`, `date-released: 2026-11-26`.
- **`https://www.tomdco.com/research`:** CONFIRMED (`HTTP 200`). Embedded JSON-LD `ItemList` reports `numberOfItems: 857`.
