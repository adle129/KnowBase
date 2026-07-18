## 开发约束（请严格遵守）

### 禁止操作
- 不得删除任何已存在的文件，修改前必须备份
- 不得修改 docker-compose.yml 主文件（只能修改 dev 版本）
- 不得修改 REQUIREMENTS.md 和 ARCHITECTURE.md
- 不得在项目目录之外执行任何命令

### 必须遵守
- 所有新文件必须放在 ARCHITECTURE.md 规定的目录下
- 所有接口必须遵循统一响应格式 { code, message, data }
- 每个模块开发完必须运行 ./run_tests.sh 验证
- 测试不通过不能停止，继续修复直到全部通过

### 开发完成标准
- 功能代码完整
- 单元测试覆盖率 > 80%
- ./run_tests.sh 全部通过
- 无未处理的 TODO 注释