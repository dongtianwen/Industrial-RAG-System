#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""RAG 系统统一启动器 - 带模式选择菜单"""
import os
import sys

# Windows 控制台 UTF-8 编码设置
if sys.platform == 'win32':
    import codecs
    sys.stdout = codecs.getwriter('utf-8')(sys.stdout.buffer, 'strict')
    sys.stderr = codecs.getwriter('utf-8')(sys.stderr.buffer, 'strict')

# 确保在正确目录
script_dir = os.path.dirname(os.path.abspath(__file__))
os.chdir(script_dir)

def clear_screen():
    """清屏"""
    os.system('cls' if os.name == 'nt' else 'clear')

def print_header():
    """打印标题"""
    print("=" * 70)
    print("工业设备维修 AI 助手 - RAG 系统".center(60))
    print("=" * 70)
    print()

def print_system_info():
    """显示系统信息"""
    print("📊 系统状态:")
    print(f"   工作目录: {os.getcwd()}")

    # 检查文件
    files_to_check = [
        ("rag_pipeline_retrieval_only.py", "纯检索版本"),
        ("rag_pipeline_final.py", "完整 RAG 版本"),
        ("faiss_index/index.faiss", "向量索引"),
        ("faiss_index/chunks.pkl", "文档块")
    ]

    all_good = True
    for filename, desc in files_to_check:
        if os.path.exists(filename):
            print(f"   ✅ {desc}: 已就绪")
        else:
            print(f"   ❌ {desc}: 缺失")
            all_good = False

    print()
    return all_good

def print_menu():
    """显示菜单"""
    print("=" * 70)
    print("请选择运行模式:".center(60))
    print("=" * 70)
    print()
    print("  [1] 纯检索模式 (推荐 - 超快)")
    print("      ⚡ 响应时间: ~88ms")
    print("      📚 直接显示相关文档片段")
    print("      💡 适合快速查询和资料查找")
    print()
    print("  [2] 完整 RAG 模式 (含 LLM)")
    print("      ⏱️  响应时间: 1-3 分钟 (首次运行需预热)")
    print("      🤖 AI 生成完整答案")
    print("      💡 适合需要详细解答的场景")
    print()
    print("  [3] 查看系统信息")
    print()
    print("  [0] 退出")
    print()
    print("=" * 70)

def show_system_info():
    """显示详细系统信息"""
    clear_screen()
    print_header()
    print("=" * 70)
    print("系统详细信息".center(60))
    print("=" * 70)
    print()

    # FAISS 索引信息
    if os.path.exists("faiss_index/index.faiss"):
        import faiss
        index = faiss.read_index("faiss_index/index.faiss")
        print(f"📁 FAISS 索引:")
        print(f"   - 向量数量: {index.ntotal:,}")
        print(f"   - 向量维度: {index.d}")

        # 文件大小
        index_size = os.path.getsize("faiss_index/index.faiss") / (1024 * 1024)
        print(f"   - 索引大小: {index_size:.1f} MB")

        if os.path.exists("faiss_index/chunks.pkl"):
            chunks_size = os.path.getsize("faiss_index/chunks.pkl") / (1024 * 1024)
            print(f"   - 文档块: {chunks_size:.1f} MB")
        print()

    # Ollama 模型信息
    print("🤖 Ollama LLM 模型:")
    try:
        import subprocess
        result = subprocess.run(
            ['ollama', 'list'],
            capture_output=True,
            text=True,
            encoding='utf-8',
            errors='ignore'
        )
        if result.returncode == 0:
            lines = result.stdout.strip().split('\n')
            if len(lines) > 1:
                for line in lines[1:]:  # 跳过标题行
                    if line.strip():
                        print(f"   - {line.strip()}")
            else:
                print("   ⚠️  未找到已安装的模型")
        else:
            print("   ⚠️  Ollama 服务未运行")
    except Exception as e:
        print(f"   ⚠️  无法获取模型信息: {e}")
    print()

    # Python 环境信息
    print("🐍 Python 环境:")
    print(f"   - Python 版本: {sys.version.split()[0]}")
    print(f"   - 执行路径: {sys.executable}")
    print()

    input("\n按回车键返回主菜单...")

def run_retrieval_only():
    """运行纯检索版本"""
    clear_screen()
    print_header()
    print("🚀 启动纯检索模式...")
    print()
    print("提示: 输入 'stats' 查看缓存统计，输入 'exit' 退出")
    print("-" * 70)
    print()

    try:
        import rag_pipeline_retrieval_only
        rag_pipeline_retrieval_only.main()
    except KeyboardInterrupt:
        print("\n\n👋 程序已退出")
    except Exception as e:
        print(f"\n❌ 发生错误: {e}")
        import traceback
        traceback.print_exc()
        input("\n按回车键返回主菜单...")

def run_full_rag():
    """运行完整 RAG 版本"""
    clear_screen()
    print_header()
    print("🚀 启动完整 RAG 模式...")
    print()
    print("⚠️  注意:")
    print("   - 首次查询需要 1-3 分钟（模型预热）")
    print("   - 后续查询会快一些")
    print("   - 请耐心等待，不要中断程序")
    print("-" * 70)
    print()

    try:
        import rag_pipeline_final
        rag_pipeline_final.main()
    except KeyboardInterrupt:
        print("\n\n👋 程序已退出")
    except Exception as e:
        print(f"\n❌ 发生错误: {e}")
        import traceback
        traceback.print_exc()
        input("\n按回车键返回主菜单...")

def main():
    """主函数"""
    while True:
        clear_screen()
        print_header()

        # 检查系统状态
        if not print_system_info():
            print("❌ 系统文件不完整，无法运行")
            print("\n请确保以下文件存在:")
            print("  - rag_pipeline_retrieval_only.py")
            print("  - rag_pipeline_final.py")
            print("  - faiss_index/index.faiss")
            print("  - faiss_index/chunks.pkl")
            input("\n按回车键退出...")
            sys.exit(1)

        print_menu()

        try:
            choice = input("请选择模式 [0-3]: ").strip()

            if choice == '1':
                run_retrieval_only()
            elif choice == '2':
                run_full_rag()
            elif choice == '3':
                show_system_info()
            elif choice == '0':
                clear_screen()
                print("\n👋 再见！")
                sys.exit(0)
            else:
                print("\n❌ 无效选择，请输入 0-3 之间的数字")
                input("按回车键继续...")

        except KeyboardInterrupt:
            clear_screen()
            print("\n\n👋 再见！")
            sys.exit(0)
        except Exception as e:
            print(f"\n❌ 发生错误: {e}")
            input("按回车键继续...")

if __name__ == "__main__":
    main()
