# 契约：通信总览

> 本契约约束进程拓扑、topic 命名、端口分配和事件时序。
> 不在本契约拓扑中的跨进程通信，视为架构违规。

## 1. 原则

- 事件驱动，无全局 tick、无同步屏障；
- 跨进程只走 ZeroMQ PUB/SUB；进程内用共享对象和函数调用；
- 相位来源是 L0 的包络事件，L7 只解释和命名相位，不拥有相位；
- 消费方对陈旧/缺失事件自行降级，不要求发送方 ack；
- 端口固定，运行时不得修改。

## 2. 进程与层

| 进程 | 入口 | 层次 | 常驻 | PUB |
|---|---|---|---|---|
| P1 | `src/runtime/process_1_fast.py` | L0；保留 `l1`/`l2` topic 命名空间 | 是 | 5561 |
| P2 | `src/runtime/process_2_mind.py` | L4、L5、对话/目标/项目 | 是 | 5562 |
| P3 | `src/runtime/process_3_life.py` | L3、L7、L8 | 是 | 5563 |
| P4 | `src/runtime/process_4_voice.py` | L6、表达输出门 | 是 | 5560 |

`tools/keeper.py` 看护 P1、P3、P2、P4。
P2 单实例锁 `data/state/p2.lock`；新 build 通过 `data/state/p2.reload_request` 交接。

## 3. Topic

格式：`<source>.<kind>[.<subkind>]`

```text
source = l0 | l1 | l2 | l3 | l4 | l5 | l6 | l7 | l8
kind   = state | event | out
subkind 可选，小写短词
```

禁止：跨进程 topic 不以层号开头；大写字母；空格。
`l1.*`、`l2.*` 是 P1 进程的过渡命名空间，当前由 P1 发布。

## 4. 端口

| 端口 | 协议 | 进程 | 主要 topic | 订阅方 |
|---|---|---|---|---|
| 5560 | PUB | P4 | `l6.out`、`l6.text.signal` | 外部消费者 |
| 5561 | PUB | P1 | `l0.*`、`l1.*`、`l2.*` | P2、P3、P4 |
| 5562 | PUB | P2 | `l4.*`、`l5.*` | P3、P4 |
| 5563 | PUB | P3 | `l3.*`、`l7.*`、`l8.*` | P1、P2、P4 |

端口 5564 不再分配。消息为多帧 ZeroMQ：topic 帧 + JSON payload 帧。

## 5. 订阅/发布

### P1

- 发布：`l0.event.envelope`、`l0`/`l1`/`l2` 状态与预测；
- 订阅：P3 的 `l7.event.phase`，作为 L0 慢层调制参数，不驱动相位；
- 不订阅 `l3.*`、`l4.*`、`l5.*`、`l6.*`、`l8.*`。

### P2

- 发布：`l4.*`、`l5.*`，包括 `l5.state.stream`、`l5.event.transition`、`l5.expression`；
- 订阅：P1 的 `l0.*`/`l1.*`/`l2.*`，P3 的 `l3.*`/`l7.*`/`l8.*`；
- 不订阅 `l6.*`。

### P3

- 发布：`l3.*`、`l7.*`、`l8.*`；
- 订阅：P1 的 `l0.*`/`l2.*`，P2 的 `l4.*`/`l5.*`；
- 不订阅 `l6.*`。

### P4

- 发布：`l6.out`、`l6.text.signal`；
- 订阅：P2 的 `l5.*`（用 `l5.state.stream` 触发 gate，符号通过 `stream.get_symbols()` 拉取）、
  `l2.*`、`l4.*`；P3 的 `l7.event.phase`；
- 不订阅 `l0.*`、`l1.*`、`l3.*`、`l8.*`。

## 6. 事件时序

- 无全局 tick，无 ack；
- L0 在相位变化时发布 `l0.event.envelope`；
- L7 的 `l7.event.phase` 是相位命名，不是命令，任何层不得把它当本层开关；
- 队列型 topic 满时丢最旧并记 overflow；覆盖型只保留最新；
- 消费方按事件自身时间戳判断陈旧度，不用轮询周期推断先后；
- 进程挂掉不导致相位丢失，P1 是相位唯一来源。

## 7. 变更纪律

端口或 topic 变更必须同时修改：

1. 本契约；
2. `src/common/bus.py`；
3. 对应 runtime 入口；
4. 相关测试。

只改一处视为未完成。
