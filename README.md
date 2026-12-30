# 豪萨语问答中的多证据融合与自适应答案修正

给定初答、候选改写和英文检索证据，实时判断保留还是改选。上游 RAG 来自第五轮 RxTrace 快照。这里不启动语言模型，不依赖临床数据、GPU 或付费服务。

## Windows 快速启动

用 PowerShell 7 和 64 位 CPython 3.11。将源码解压到一个独立父目录下的 app 子目录，在 app 内新开终端。脚本以自身位置定位，父目录用于创建同级 local、data、runs。不要把父目录指向其他项目。建议保留 LF 原始字节，尤其是外部归档文件。

~~~powershell
./scripts/setup.ps1
./scripts/run.ps1 test
./scripts/run.ps1 decide --file examples/sample.json
./scripts/run.ps1 audit --source "D:\资料\RxTrace"
./scripts/run.ps1 experiment
./scripts/run.ps1 verify
./scripts/run.ps1 test
./scripts/run.ps1 serve
~~~

已有环境及运行结果时只需最后一行。用 Microsoft Edge 打开 http://127.0.0.1:8765/ ，Ctrl+C 停止。端口占用可加 --port 8766。安装时需要联网获取锁定的二进制轮子，也可传 --no-index --find-links 加本地轮子目录。运行阶段全离线。Windows 中文图使用微软雅黑。

无归档时直接 test、decide 或 serve 可试合成样例，跳过两项历史集成测试，M 未加载时明确退回初答。正式训练前必须 audit。输入来自有权使用的 RxTrace 副本，默认位置为 app 的上两层目录下的 RxTrace。--source 接受绝对路径。保留如下目录结构，审计会检查固定版本的 SHA-256。

- data/raw/low_resource/ 下 afriqa_hau_train.jsonl、afriqa_hau_dev.jsonl、belebele_hau_Latn.jsonl、belebele_eng_Latn.jsonl。
- results/deliverables/low_resource/hausa/ 下 manifest.json、predictions.jsonl.gz、summary.json。缺少授权归档时无法从合成样例复现论文数值。来源与限制见 SOURCES.md。

## 如何阅读

单题分析默认打开第 129 题。点开英文证据，再运行决策，最后按查看参考答案。用第 30、2、4 题对照改对、误改和漏改。在自定义页把合成改写支持分从 0.82 改为 0.34，重新计算，B2 由 C 变为 A。手动分数是模拟输入，界面不会验证它与解释在语义上是否相符。自定义样例仅演示全量模型。实验对比可选择分支、方法和结果类型，点击题号回看原始候选及 B2/M。

GET /api/health、/api/cases、/api/cases/129、/api/key/129、/api/results?branch=assisted&method=M。POST /api/decide 使用 application/json，最大 128 KiB。历史题传 {"n":129,"branch":"assisted"}，自定义输入结构见 examples/sample.json，doc 是从 0 开始的证据序号，new 可为 null。命令行 decide --file 接受相同对象。Python 模块入口为 src.service.Study().predict(body)，纯函数见 src.decision.decide。历史预测不读取 labels.json，显示答案和复算需要该文件。

## 实验

configs/protocol.json 固定种子、网格和选择规则。src/archive.py 对齐两语并隔离标签。src/decision.py 的 S 包含两个支持分及支持、矛盾、一致性差，R 包含前两名分差、保留数、低置信标志及两次最高支持文档是否相同。A 将两份解释的明确字母和数字线索各编码为匹配、冲突或未知。含否定、引用及多字母时谨慎处理。src/learn.py 仅在改选且恰有一个候选正确的训练子集上标准化、拟合逻辑回归。分数是条件倾向。若只剩一类则回退。选择阈值时计入两项皆错题。B0 保留，B1 全采纳，B2 要求新支持分至少 0.5 且严格提高，B3 用支持分差，M 为完整模型，M-R/A/S 表示分别删除一组特征并重新选择参数。

每次 experiment 新建 ../runs/时间戳/。latest.json 指向最近完成的实验。查 config.json、splits.csv（折号从 0 开始，内层 −1 表示外层留出）、grid.json、models.json、两份 features.json、predictions.csv、metrics.json、ablation.csv、figures、cases.md、run.log。verify 独立逐题复算。标签与候选均按归档顺序从 1 编号。计时含校验、特征、决策，不含训练、网络或上游生成。不同机器计时会变化。

参考结果为翻译辅助 M 337/900、B2 350/900，配对差 −1.44 个百分点。无翻译 M 248/900、B2 221/900，区间跨零。两条分支共用题目，属于回顾性研究。主实验没有支持替换原规则。
