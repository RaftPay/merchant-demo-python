#!/usr/bin/env bash
set -euo pipefail

# --- 颜色 ---
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

ok()   { echo -e "${GREEN}✔ $1${NC}"; }
warn() { echo -e "${YELLOW}⚠ $1${NC}"; }
fail() { echo -e "${RED}✘ $1${NC}"; exit 1; }

echo "=============================="
echo " RaftPay Python Demo - Bootstrap"
echo "=============================="
echo

# --- 1. 检查 Python ---
PYTHON=""
for cmd in python3 python; do
    if command -v "$cmd" &>/dev/null; then
        VER=$("$cmd" -c 'import sys; print(sys.version_info[0])')
        if [ "$VER" = "3" ]; then
            PYTHON="$cmd"
            break
        fi
    fi
done

if [ -z "$PYTHON" ]; then
    fail "未检测到 Python 3，请先安装：brew install python3"
fi

PY_VER=$("$PYTHON" -c 'import sys; print("%d.%d" % (sys.version_info[0], sys.version_info[1]))')
PY_MINOR=$("$PYTHON" -c 'import sys; print(sys.version_info[1])')

if [ "$PY_MINOR" -lt 6 ]; then
    fail "Python 版本过低 ($PY_VER)，需要 3.6+"
fi

ok "Python $PY_VER"

# --- 2. 检查/安装 pycryptodome ---
if "$PYTHON" -c "import Crypto" &>/dev/null; then
    ok "pycryptodome 已安装"
else
    warn "pycryptodome 未安装，正在安装..."
    "$PYTHON" -m pip install pycryptodome
    if "$PYTHON" -c "import Crypto" &>/dev/null; then
        ok "pycryptodome 安装成功"
    else
        fail "pycryptodome 安装失败，请手动执行: $PYTHON -m pip install pycryptodome"
    fi
fi

# --- 3. 生成 config.py ---
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
CONFIG_FILE="$SCRIPT_DIR/config.py"
EXAMPLE_FILE="$SCRIPT_DIR/config_example.py"

if [ -f "$CONFIG_FILE" ]; then
    warn "config.py 已存在，跳过生成"
else
    if [ ! -f "$EXAMPLE_FILE" ]; then
        fail "找不到 config_example.py"
    fi
    cp "$EXAMPLE_FILE" "$CONFIG_FILE"
    ok "已从模板生成 config.py，请编辑填入真实凭证"
fi

echo
echo -e "${GREEN}环境就绪！${NC}"
echo "  1. 编辑 config.py 填入商户凭证"
echo "  2. 运行示例：$PYTHON $SCRIPT_DIR/example.py"
