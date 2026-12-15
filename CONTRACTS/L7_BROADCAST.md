# 契约：L7 相位广播

- P3 的 L7 在 5563 发布 `l7.event.phase`（相位命名）与 `l7.event.stage`。
- 相位来源是 L0 的包络；L7 只是解释和命名，不拥有相位。
- P1 订阅 `l7.event.phase` 作为 L0 慢层调制参数，不驱动相位。
- P2/P4 只把 `l7.event.phase` 作为参考，不当本层开关。
- 无广播 ack、无同步屏障。
