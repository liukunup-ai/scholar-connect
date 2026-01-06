#!/bin/bash
# 论文收藏功能测试执行脚本

set -e

echo "================================================"
echo "   论文收藏功能测试脚本"
echo "================================================"
echo ""

# 切换到后端目录
cd "$(dirname "$0")/backend"

# 颜色定义
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# 显示菜单
show_menu() {
    echo "请选择测试选项:"
    echo ""
    echo "  1) 运行所有收藏功能测试"
    echo "  2) 运行标签管理测试"
    echo "  3) 运行论文收藏测试"
    echo "  4) 运行安全性测试"
    echo "  5) 运行特定测试"
    echo "  6) 显示测试覆盖率"
    echo "  7) 详细模式运行"
    echo "  0) 退出"
    echo ""
}

# 运行所有测试
run_all_tests() {
    echo -e "${GREEN}运行所有收藏功能测试...${NC}"
    python -m pytest tests/api/routes/test_collection.py -v
}

# 运行标签管理测试
run_tag_tests() {
    echo -e "${GREEN}运行标签管理测试...${NC}"
    python -m pytest tests/api/routes/test_collection.py \
        -k "collection_tag" -v
}

# 运行论文收藏测试
run_collection_tests() {
    echo -e "${GREEN}运行论文收藏测试...${NC}"
    python -m pytest tests/api/routes/test_collection.py \
        -k "paper_collection" -v
}

# 运行安全性测试
run_security_tests() {
    echo -e "${GREEN}运行安全性测试...${NC}"
    python -m pytest tests/api/routes/test_collection.py \
        -k "user_isolation" -v
}

# 运行特定测试
run_specific_test() {
    echo ""
    echo "可用的测试函数:"
    echo ""
    echo "  标签管理:"
    echo "    - test_create_collection_tag"
    echo "    - test_create_collection_tag_with_parent"
    echo "    - test_create_collection_tag_invalid_parent"
    echo "    - test_read_collection_tags"
    echo "    - test_read_collection_tag"
    echo "    - test_update_collection_tag"
    echo "    - test_update_collection_tag_self_parent"
    echo "    - test_delete_collection_tag"
    echo "    - test_delete_collection_tag_with_children"
    echo ""
    echo "  论文收藏:"
    echo "    - test_create_paper_collection"
    echo "    - test_create_paper_collection_duplicate"
    echo "    - test_create_paper_collection_invalid_paper"
    echo "    - test_create_paper_collection_invalid_tag"
    echo "    - test_read_paper_collections"
    echo "    - test_read_paper_collections_by_tag"
    echo "    - test_read_paper_collection"
    echo "    - test_update_paper_collection"
    echo "    - test_delete_paper_collection"
    echo "    - test_read_paper_collections_by_paper"
    echo ""
    echo "  安全性:"
    echo "    - test_user_isolation"
    echo ""
    read -p "输入测试函数名: " test_name
    
    if [ -n "$test_name" ]; then
        echo -e "${GREEN}运行测试: $test_name${NC}"
        python -m pytest "tests/api/routes/test_collection.py::$test_name" -v
    else
        echo -e "${RED}未输入测试名称${NC}"
    fi
}

# 显示覆盖率
show_coverage() {
    echo -e "${GREEN}生成测试覆盖率报告...${NC}"
    if command -v pytest-cov &> /dev/null; then
        python -m pytest tests/api/routes/test_collection.py \
            --cov=app.api.routes.collection \
            --cov-report=term-missing \
            --cov-report=html
        echo ""
        echo -e "${GREEN}HTML 报告已生成: htmlcov/index.html${NC}"
    else
        echo -e "${YELLOW}pytest-cov 未安装${NC}"
        echo "安装命令: pip install pytest-cov"
    fi
}

# 详细模式运行
run_verbose() {
    echo -e "${GREEN}详细模式运行所有测试...${NC}"
    python -m pytest tests/api/routes/test_collection.py -vv --tb=short
}

# 主循环
main() {
    while true; do
        show_menu
        read -p "请选择 [0-7]: " choice
        echo ""
        
        case $choice in
            1)
                run_all_tests
                ;;
            2)
                run_tag_tests
                ;;
            3)
                run_collection_tests
                ;;
            4)
                run_security_tests
                ;;
            5)
                run_specific_test
                ;;
            6)
                show_coverage
                ;;
            7)
                run_verbose
                ;;
            0)
                echo -e "${GREEN}退出测试脚本${NC}"
                exit 0
                ;;
            *)
                echo -e "${RED}无效选择，请重试${NC}"
                ;;
        esac
        
        echo ""
        echo "================================================"
        read -p "按回车键继续..."
        clear
    done
}

# 运行主程序
main
