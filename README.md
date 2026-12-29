# daily-vibe-apps

> 每天一个小应用（Daily Vibe Coding Challenge）：由定时任务每天自动生成一个
> **可独立运行、经过验证**的小工具 / 小游戏 / 小可视化，按日期归档到 `apps/`。

## 规则（每日任务遵循）

1. 每个应用位于 `apps/YYYY-MM-DD-<slug>/`，自带 README，可独立运行；
2. 技术选型优先**零依赖**：Python 标准库（附 `unittest`）或单文件 HTML/CSS/JS；
   确需前端框架时使用 Vite，且必须 `npm run build` 通过；
3. Python 应用必须跑通单元测试；所有 commit 使用真实当前时间，不回改日期；
4. 每天分 2~4 个有意义的 conventional commits 提交，并更新下方索引表。

## 应用索引

| 日期 | 应用 | 技术 | 简介 |
|---|---|---|---|
| 2026-09-03 | [text-stats](./apps/2026-09-03-text-stats) | Python 标准库 | 文本统计：词数/句数/阅读时长/高频词，含 CLI 与单测 |
| 2026-09-04 | [cron-next](./apps/2026-09-04-cron-next) | Python 标准库 | cron 表达式解析与下 N 次执行时间计算，含 CLI 与单测 |
| 2026-09-05 | [huffman-codec](./apps/2026-09-05-huffman-codec) | Python 标准库 | 哈夫曼压缩编解码器：前缀码/比特打包/自描述码表头，含 CLI 与单测 |
| 2026-09-06 | [bf-interpreter](./apps/2026-09-06-bf-interpreter) | Python 标准库 | Brainfuck 解释器：括号跳转表/纸带回绕/字节 IO，含 CLI 与示例 |
| 2026-09-07 | [maze-solver](./apps/2026-09-07-maze-solver) | Python 标准库 | 随机 DFS 生成完美迷宫 + BFS 最短路 + ASCII 可视化，含 CLI |
| 2026-09-08 | [line-diff](./apps/2026-09-08-line-diff) | Python 标准库 | 基于 LCS 的 unified diff，支持补丁应用与反向回滚，含 CLI |
| 2026-09-09 | [game-2048](./apps/2026-09-09-game-2048) | Python 标准库 | 种子可复现的 2048 游戏核心：滑动合并、四向移动、终局判定与文本 CLI |
| 2026-09-14 | [tasksched](./apps/2026-09-14-tasksched) | Python 标准库 | DAG 任务调度器：确定性拓扑排序、分层并行、ASAP 排程与关键路径分析 |
| 2026-09-15 | [markov-text](./apps/2026-09-15-markov-text) | Python 标准库 | 1/2 阶马尔可夫链文本生成器，种子可复现，含 CLI 与示例语料 |
| 2026-09-16 | [game-of-life](./apps/2026-09-16-game-of-life) | Python 标准库 | 康威生命游戏 B3/S23，有界/环面边界、经典图案库与 ASCII CLI |
| 2026-09-17 | [expr-eval](./apps/2026-09-17-expr-eval) | Python 标准库 | 调度场表达式求值器：优先级/一元符号/函数/变量，含 RPN 调试与 REPL CLI |
| 2026-09-18 | [lsystem](./apps/2026-09-18-lsystem) | Python 标准库 | L-system 分形生成器：字符串重写+海龟绘图，输出 SVG/ASCII，内置 6 种预设 |
| 2026-09-19 | [bloom-filter](./apps/2026-09-19-bloom-filter) | Python 标准库 | 布隆过滤器：最优参数设计/双哈希/并交集/序列化，含建库查询 CLI 与单测 |
| 2026-09-20 | [spellcheck](./apps/2026-09-20-spellcheck) | Python 标准库 | 拼写检查器：Levenshtein 编辑距离 + BK-tree 剪枝最近邻，含建议/文本检查 CLI |
| 2026-09-21 | [sudoku](./apps/2026-09-21-sudoku) | Python 标准库 | 数独求解/校验/生成：MRV 回溯、解计数判唯一、挖洞生成可复现题面 |
| 2026-09-22 | [jsonlite](./apps/2026-09-22-jsonlite) | Python 标准库 | 手写递归下降 JSON 解析器：严格文法/转义代理对、美化压缩、路径查询与 CLI |
| 2026-09-23 | [ratelimit](./apps/2026-09-23-ratelimit) | Python 标准库 | 四种限流算法实验台：令牌桶/固定窗口/滑动日志/滑动计数，含突发对比与回放 CLI |
| 2026-09-28 | [minregex](./apps/2026-09-28-minregex) | Python 标准库 | 回溯式迷你正则引擎：字符类/分组捕获/交替/贪婪惰性量词，含 grep/find CLI |
| 2026-09-29 | [consistent-hash](./apps/2026-09-29-consistent-hash) | Python 标准库 | 一致性哈希环：虚拟节点/增删迁移计划，验证单调性与负载均衡，含 demo/dist CLI |
| 2026-09-30 | [cache-lab](./apps/2026-09-30-cache-lab) | Python 标准库 | LRU/LFU 缓存实验台：手写链表 O(1) 淘汰、TTL、命中率统计，含 Zipf 负载对比 CLI |
| 2026-10-01 | [minesweeper](./apps/2026-10-01-minesweeper) | Python 标准库 | 扫雷：首击安全布雷、零区泛洪、插旗与和弦展开、自动胜负，含交互/演示 CLI |
| 2026-10-02 | [trie-autocomplete](./apps/2026-10-02-trie-autocomplete) | Python 标准库 | 前缀树自动补全：词频 top-k、'.' 通配匹配、删除剪枝、词表序列化，含查询 CLI |
| 2026-10-03 | [md2html](./apps/2026-10-03-md2html) | Python 标准库 | Markdown→HTML：标题/围栏代码/引用/列表/行内格式，转义原始 HTML 并拦截危险 URL |
| 2026-10-04 | [minisearch](./apps/2026-10-04-minisearch) | Python 标准库 | 倒排索引迷你搜索引擎：布尔 AND 交集、TF-IDF 排名、停用词、增删文档与 JSON 持久化 |
| 2026-10-05 | [csvkit-lite](./apps/2026-10-05-csvkit-lite) | Python 标准库 | 手写 RFC4180 CSV 解析与查询：选择/过滤/排序/limit、JSON 与 Markdown 导出、分组聚合 |
| 2026-10-07 | [fsm-lab](./apps/2026-10-07-fsm-lab) | Python 标准库 | 有限状态机实验台：DFA 模拟与轨迹、epsilon NFA 子集模拟、子集构造确定化与等价性核对 |
| 2026-10-08 | [merkle-tree](./apps/2026-10-08-merkle-tree) | Python 标准库 | Merkle 树：SHA-256 根哈希、对数级包含证明与验证、篡改检测、文件分块完整性校验 |
| 2026-10-09 | [graph-route](./apps/2026-10-09-graph-route) | Python 标准库 | 图最短路径实验台：Dijkstra、Bellman-Ford 负权与负环检测、Floyd-Warshall 全源对比 |
| 2026-10-10 | [union-find](./apps/2026-10-10-union-find) | Python 标准库 | 并查集实验台：路径压缩+按权合并、连通分量与成环检测、Kruskal 最小生成树森林 |
| 2026-10-11 | [strmatch](./apps/2026-10-11-strmatch) | Python 标准库 | 字符串模式匹配实验台：KMP 前缀函数、Rabin-Karp 滚动哈希、朴素对照与 grep 式 CLI |
| 2026-10-13 | [astar](./apps/2026-10-13-astar) | Python 标准库 | 网格寻路实验台：A* 曼哈顿/切比雪夫启发式、Dijkstra 最优性对照、8 邻域对角与穿墙拦截 |
| 2026-10-15 | [cipher-lab](./apps/2026-10-15-cipher-lab) | Python 标准库 | 古典密码实验台：Caesar/ROT13、Vigenere 多表替代、英文字母频率卡方自动破解 |
| 2026-10-18 | [heaplab](./apps/2026-10-18-heaplab) | Python 标准库 | 二叉堆实验台：手写堆/heapify、堆排序、O(n log k) 流式 top-k、多路归并、双堆中位数 |
| 2026-10-21 | [btree](./apps/2026-10-21-btree) | Python 标准库 | B 树实验台：多路平衡树、节点分裂、删除借键/合并、范围查询，对应数据库索引结构 |
| 2026-10-28 | [totp](./apps/2026-10-28-totp) | Python 标准库 | TOTP/HOTP 动态口令：Base32、HMAC 动态截断、时间窗口校验，对应两步验证 |
| 2026-11-02 | [skiplist](./apps/2026-11-02-skiplist) | Python 标准库 | 跳表实验台：概率平衡多层链表、增删查、排名与范围查询，对应 Redis zset 底层 |
| 2026-12-07 | [snowflake-id](./apps/2026-12-07-snowflake-id) | Python 标准库 | Snowflake 分布式 ID：64 位时间戳/机器位/序列号、时钟回拨保护、多线程唯一，含单测 |
| 2026-12-10 | [hyperloglog](./apps/2026-12-10-hyperloglog) | Python 标准库 | HyperLogLog 基数估计：固定内存调和平均、线性计数修正、可合并可序列化，含单测 |
| 2026-12-16 | [pagerank](./apps/2026-12-16-pagerank) | Python 标准库 | PageRank 幂迭代：阻尼随机游走、悬挂节点与不可达处理、平稳分布排名，含单测 |
| 2026-12-17 | [segment-tree](./apps/2026-12-17-segment-tree) | Python 标准库 | 通用 monoid 线段树：点更新/区间聚合、非交换操作保序、内建求和与最值，含单测 |
| 2026-12-18 | [fft](./apps/2026-12-18-fft) | Python 标准库 | 快速傅里叶变换：Cooley-Tukey radix-2、自动补零、逆变换与单边频谱，含单测 |
| 2026-12-20 | [kmeans](./apps/2026-12-20-kmeans) | Python 标准库 | K-means 聚类：k-means++ 初始化、空簇兜底、SSE 惯性与新点归类，含单测 |
| 2026-12-21 | [rsa](./apps/2026-12-21-rsa) | Python 标准库 | 教学版 RSA：Miller-Rabin 素性检测、模逆、加解密与 SHA-256 签名验签，含单测 |
| 2026-12-22 | [logistic-regression](./apps/2026-12-22-logistic-regression) | Python 标准库 | 逻辑回归二分类：批量梯度下降、L2 正则、混淆矩阵与 ROC/AUC，含单测 |
| 2026-12-27 | [max-flow](./apps/2026-12-27-max-flow) | Python 标准库 | 最大流/最小割：Edmonds-Karp BFS 增广、残量网络、流量守恒与割边，含单测 |
| 2026-12-28 | [kalman-filter](./apps/2026-12-28-kalman-filter) | Python 标准库 | 卡尔曼滤波：一维与通用多维预测/更新、自带矩阵求逆、电压估计与运动跟踪，含单测 |
| 2026-12-29 | [min-spanning-tree](./apps/2026-12-29-min-spanning-tree) | Python 标准库 | 最小生成树：Kruskal 并查集与 Prim 最小堆、两算法互验、不连通检测，含单测 |

## 本地结构

```
daily-vibe-apps/
  apps/
    YYYY-MM-DD-slug/
      README.md
      ...源码与测试
```

## License

MIT
