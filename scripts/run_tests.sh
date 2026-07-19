#!/bin/bash
# 一键运行所有测试
#
# 用法:
#   ./scripts/run_tests.sh           # 运行所有测试
#   ./scripts/run_tests.sh unit      # 仅运行单元测试
#   ./scripts/run_tests.sh api       # 仅运行 API 测试
#
# 退出码:
#   0 - 全部通过
#   1 - 存在失败

set -e

cd "$(dirname "$0")/.."

SCOPE=${1:-all}

echo "========================================="
echo "  KnowBase Test Runner"
echo "  Scope: $SCOPE"
echo "========================================="

# 进入 backend 目录
cd backend

# 检查依赖是否已安装
echo ""
echo "[1/3] Checking dependencies..."
MISSING=""

check_dep() {
    python -c "import $1" 2>/dev/null || MISSING="$MISSING $1"
}

check_dep fastapi
check_dep sqlalchemy
check_dep pytest
check_dep httpx
check_dep jose  # python-jose
check_dep passlib
check_dep celery
check_dep structlog
check_dep pydantic_settings

if [ -n "$MISSING" ]; then
    echo "  Missing packages:$MISSING"
    echo ""
    echo "  Dependencies must be installed before running tests."
    echo "  Run one of the following commands:"
    echo ""
    echo "    # If you have network access:"
    echo "    cd backend && pip install -e \".[dev]\""
    echo ""
    echo "    # If behind a proxy (configure your proxy first):"
    echo "    cd backend && pip install --proxy=http://proxy:port -e \".[dev]\""
    echo ""
    echo "    # If no network, install from local cache/wheelhouse:"
    echo "    cd backend && pip install --no-index --find-links=./wheelhouse -e \".[dev]\""
    exit 1
fi
echo "  Dependencies OK"

# 清除缓存
echo ""
echo "[2/3] Clearing test cache..."
find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
find . -type d -name ".pytest_cache" -exec rm -rf {} + 2>/dev/null || true
echo "  Cache cleared"

# 运行测试
echo ""
echo "[3/3] Running tests..."

FAILED=0

if [ "$SCOPE" = "all" ] || [ "$SCOPE" = "unit" ]; then
    echo ""
    echo "--- Unit Tests ---"
    pytest tests/unit/ -v --tb=short 2>&1 || FAILED=1
fi

if [ "$SCOPE" = "all" ] || [ "$SCOPE" = "api" ]; then
    echo ""
    echo "--- API Tests ---"
    pytest tests/api/ -v --tb=short 2>&1 || FAILED=1
fi

# 汇总
echo ""
echo "========================================="
if [ "$FAILED" -eq 0 ]; then
    echo "  ALL TESTS PASSED ✅"
    echo "========================================="
    exit 0
else
    echo "  SOME TESTS FAILED ❌"
    echo "========================================="
    exit 1
fi
