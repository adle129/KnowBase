#!/bin/bash
# 文件名：dev-module.sh

MODULE=$1  # 模块名称作为参数传入

# 1. 建分支
git checkout -b feat/$MODULE

# 2. 启动 Claude Code 开发该模块
claude --dangerously-skip-permissions "
请开发【$MODULE】模块，要求：

1. 阅读 REQUIREMENTS.md 了解需求
2. 阅读 ARCHITECTURE.md 了解架构约定
3. 严格按照已定义的目录结构放置文件
4. 开发完成后编写单元测试和 API 测试
5. 运行 ./run_tests.sh 确认测试通过
6. 测试全部通过后停止，等待我的下一步指令
"

# 3. 开发完成后查看改动
git diff --stat
