# Decisions Log

使用格式：`Context -> Options -> Choice -> Rationale -> Impact`

## D-001
- Context: 认证方案选型
- Options:
  - Session + Redis
  - JWT + Refresh Token
- Choice: JWT + Refresh Token
- Rationale: 跨服务扩展更简单，网关验证成本低
- Impact: 需要 token rotate 和黑名单策略

## D-002
- Context: 模块边界
- Options:
  - auth 与 user 合并
  - auth 与 user 分离
- Choice: 分离
- Rationale: 降低耦合，便于团队并行开发
- Impact: 需要清晰 contract 和集成测试
