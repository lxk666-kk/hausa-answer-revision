# 来源和使用范围

## 已有工作

RxTrace 小组课堂报告 1 至 4 分别提供规则证据追踪、不确定性融合、误剪枝与小样本校准启发，未移植相关系统。报告 5 提供题目、翻译辅助与非翻译的检索、生成、核验、原始采纳及独立评审记录。版本依据为本机归档 manifest.json 的 source_commit f9ff04cf8b94ff17d7a27abfca346c957d513af3。报告记录数据快照 0fa2912。参考 corpus.py 和 review.py 核对规则。本机副本未见明确的整体再分发授权，公开下载可用性未确认。仅由使用者从其合法持有的副本导入。本仓库不分发原仓库代码或真实逐题预测、题库及模型。

## 第三方

- [Belebele 数据说明与许可](https://github.com/facebookresearch/belebele#license)，[原论文](https://aclanthology.org/2024.acl-long.44/)。英语与豪萨语两份平行评测，固定版 7899cdfa4e1e0d733fd77c848e2c273cb1d32be2。评测材料 CC BY-SA 4.0。原文链接保留于证据与标签中。本机处理包括按题对齐、提取字段、分组与计分。引用或改编材料应保留署名、来源、变更和相同方式共享要求。
- [AfriQA](https://aclanthology.org/2023.findings-emnlp.997/)，固定版 5c29933753692c28773c34ac1f68482007f1d2bb。[项目](https://github.com/masakhane-io/afriqa)标注 CC BY 4.0，[段落数据卡](https://huggingface.co/datasets/masakhane/afriqa-gold-passages)标注 CC BY-SA 4.0。仅核对上游清单，不将训练材料与评测合并。
- 依赖版本见 requirements.lock，各包沿用各自许可。合成样例为本次编写，未用于统计。

## 本次新增与署名

本次独立目录新增只读对齐程序、条件改选模型、三类特征、分组嵌套评估、消融、复算、离线服务、网页与测试。学生选定研究问题、研究范围及本机约束，提供课程材料和小组归档。Codex 依据执行计划辅助完成代码、运行、分析及文稿。未将工具生成内容或小组成果宣称为学生自行手写、标注或独立训练的工作。学生个人修改、理解、复核及课程允许的使用范围需本人核实。
