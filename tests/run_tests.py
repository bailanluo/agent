"""
测试运行脚本
提供便捷的测试执行方式
"""

import sys
import subprocess
from pathlib import Path


def run_unit_tests():
    """运行单元测试"""
    print("🧪 运行单元测试...")
    result = subprocess.run([
        sys.executable, "-m", "pytest", 
        "tests/unit/", 
        "-v", 
        "--tb=short",
        "--color=yes"
    ], capture_output=True, text=True)
    
    print(result.stdout)
    if result.stderr:
        print("错误输出:", result.stderr)
    
    return result.returncode == 0


def run_integration_tests():
    """运行集成测试"""
    print("🔗 运行集成测试...")
    result = subprocess.run([
        sys.executable, "-m", "pytest", 
        "tests/integration/", 
        "-v", 
        "--tb=short",
        "--color=yes"
    ], capture_output=True, text=True)
    
    print(result.stdout)
    if result.stderr:
        print("错误输出:", result.stderr)
    
    return result.returncode == 0


def run_all_tests():
    """运行所有测试"""
    print("🚀 运行所有测试...")
    result = subprocess.run([
        sys.executable, "-m", "pytest", 
        "tests/", 
        "-v", 
        "--tb=short",
        "--color=yes",
        "--cov=app",
        "--cov-report=html",
        "--cov-report=term"
    ], capture_output=True, text=True)
    
    print(result.stdout)
    if result.stderr:
        print("错误输出:", result.stderr)
    
    return result.returncode == 0


def run_specific_test(test_path):
    """运行特定测试"""
    print(f"🎯 运行特定测试: {test_path}")
    result = subprocess.run([
        sys.executable, "-m", "pytest", 
        test_path, 
        "-v", 
        "--tb=short",
        "--color=yes"
    ], capture_output=True, text=True)
    
    print(result.stdout)
    if result.stderr:
        print("错误输出:", result.stderr)
    
    return result.returncode == 0


def main():
    """主函数"""
    if len(sys.argv) < 2:
        print("用法: python tests/run_tests.py [unit|integration|all|specific <path>]")
        print("示例:")
        print("  python tests/run_tests.py unit")
        print("  python tests/run_tests.py integration")
        print("  python tests/run_tests.py all")
        print("  python tests/run_tests.py specific tests/unit/test_models.py")
        return
    
    command = sys.argv[1]
    
    if command == "unit":
        success = run_unit_tests()
    elif command == "integration":
        success = run_integration_tests()
    elif command == "all":
        success = run_all_tests()
    elif command == "specific":
        if len(sys.argv) < 3:
            print("错误: 请指定测试文件路径")
            return
        test_path = sys.argv[2]
        success = run_specific_test(test_path)
    else:
        print(f"错误: 未知命令 '{command}'")
        return
    
    if success:
        print("✅ 测试通过!")
    else:
        print("❌ 测试失败!")
        sys.exit(1)


if __name__ == "__main__":
    main()
