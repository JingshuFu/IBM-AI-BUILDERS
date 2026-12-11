# 服务型创业公司的市场规模 · 美国与加拿大

更新于 2026 年 12 月 10 日。产品面向正准备接第一单的服务型创业者，也帮助开始雇人的团队建立内部管理流程。本页数据覆盖其中已有雇员的企业。加拿大广义服务业数据给出小型雇主的规模背景。首个产品演示选用住宅家电维修，因此另列美国个人及家庭用品维修行业中年轻雇主企业的数量。两组数据的行业范围、年份和企业筛选条件不同，应分别引用。

## 加拿大有多少小型服务团队？

2024 年 12 月，加拿大广义服务业有 **649,463 家拥有 1–9 名有薪员工的企业**，比一年前多 2,316 家，同比增长 **0.36%**。下表按加拿大创新、科学与经济发展部（ISED）两份报告表 2 的员工规模分组计算。[2023 年 12 月数据](https://ised-isde.canada.ca/site/sme-research-statistics/en/key-small-business-statistics/key-small-business-statistics-2024) · [2024 年 12 月数据](https://ised-isde.canada.ca/site/sme-research-statistics/en/key-small-business-statistics/key-small-business-statistics-2025)

| 有薪员工人数 | 2023 年 12 月 | 2024 年 12 月 |
| --- | ---: | ---: |
| 1–4 人 | 497,978 | 498,460 |
| 5–9 人 | 149,169 | 151,003 |
| **1–9 人合计** | **647,147** | **649,463** |

这项统计包含不同企业年龄，行业范围也包括零售等服务行业。尚未雇人的独立创业者在这组数据之外。[ISED 企业定义与行业分类，见表 2、表 3](https://ised-isde.canada.ca/site/sme-research-statistics/en/key-small-business-statistics/key-small-business-statistics-2025)

### 每年有多少企业进入和退出？

2017–2021 年，加拿大服务业中拥有 **1–99 名有薪员工**的小企业，平均每年有 **62,550 家进入、57,629 家退出**，两者相差约 4,921 家。同期平均企业出生率为 **8.4%**。这个比例描述新企业进入的频率。上表的 0.36% 则衡量 1–9 人企业在 2023–2024 年间的存量变化。[ISED 企业进入与退出统计，见第 1.2 节](https://ised-isde.canada.ca/site/sme-research-statistics/en/key-small-business-statistics/key-small-business-statistics-2025)

## 美国家庭用品维修行业有多少年轻雇主企业？

洗衣机、烘干机和冰箱维修属于美国家电维修与保养行业（NAICS 811412）。下表使用其上级行业 **个人及家庭用品维修与保养（NAICS 8114）**。这一范围还包含园艺设备、家具、鞋类等维修，适合说明邻近行业的雇主规模。只做家电、且提供上门服务的企业数仍待单独核实。[美国人口普查局行业分类手册，8114 与 811412](https://www.census.gov/naics/reference_files_tools/2022_NAICS_Manual.pdf#page=573)

按美国人口普查局企业动态统计（BDS）的 2023 年版 CSV，筛选 `vcnaics4 = 8114`。每年分别取 `fage` 为 0、1、2、3、4 岁的五行，将企业数 `firms` 相加得到第一行，单取 0 岁得到第二行。[BDS 行业与企业年龄原始数据（CSV）](https://www2.census.gov/programs-surveys/bds/tables/time-series/2023/bds2023_vcn4_fa.csv) · [BDS 数据说明](https://www.census.gov/data/datasets/time-series/econ/bds/bds-datasets.html)

| 雇主企业指标 | 2021 年 | 2022 年 | 2023 年 | 2023 年同比 |
| --- | ---: | ---: | ---: | ---: |
| 雇主企业年龄 0–4 年 | 5,840 | 6,326 | **6,688** | **+5.72%** |
| 其中，首次记录有雇员（年龄 0 年） | 1,778 | 1,974 | **1,939** | **−1.77%** |

第二行是第一行的子集。BDS 按有雇员的历史计算企业年龄，所以一家先由老板独立经营、后来才雇人的公司，首次记录有雇员的年份可能晚于注册年份。这与产品关注的“老板开始把工作交给员工”直接相关。[美国人口普查局 BDS 口径说明](https://www.census.gov/programs-surveys/bds/about/faq.html)

## 在比赛里怎么用

加拿大的 **约 65 万家 1–9 人服务业雇主企业**可用于说明小团队的普遍性。试点应另行验证产品价值。管理演示可以观察新人能否独立找到自己的待办和对应客户记录。接单助手可以记录从收到报修到确认工单的耗时，以及需要向老板补问的次数。估算可服务客户数时，还需核实目标地区实际提供上门家电维修的小企业数量。[项目说明与上门维修案例](README.md)
