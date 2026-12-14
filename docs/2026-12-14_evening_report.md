# 小灯项目系统 · 晚间运行报告

- 生成时间：2026-12-14 18:05:05
- build：2026-12-11-r294
- P2 健康：ok（状态年龄 0.7s）
- active：'记住约定'（source=memory）
- project：空
- 项目门禁：no_allowed_source
- 目标阻塞：无

## 项目历史

- 总数 16 / 完成 9 / 放弃 7
- 完成率 56.2%
- 不同主题 4
- 旧自述污染主题 0
- 阶段数 46，阶段成功率 30.4%
- 来源分布 {'unknown': 16}

## Soak

- ticks 23
- 真实 health 失败 0
- 未知维护失败 5
- 维护 tick 9
- audit 失败 0
- 项目出现 tick 0
- 来源 {'': 13, 'memory': 10}
- 最大目标空闲 25.6s

## 一致性

- audit ok：True
- errors：[]
- warnings：[]

## 边界

- 项目主题只接受 input/concern/self 来源；memory/recall 不建项目。
- 没有干净主题或合法来源时允许项目为空，不硬凑。
- 主观体验/意识未证明。
