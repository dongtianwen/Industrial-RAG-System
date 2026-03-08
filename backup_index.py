#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""RAG 索引自动备份脚本"""
import os
import shutil
from datetime import datetime
from pathlib import Path

# ============ 配置 ============
INDEX_DIR = r"d:\RAG\faiss_index"
BACKUP_BASE_DIR = r"d:\RAG\backups"
MAX_BACKUPS = 10  # 保留最近 10 个备份


def create_backup():
    """创建索引备份"""
    # 检查索引是否存在
    if not os.path.exists(INDEX_DIR):
        print(f"[ERROR] Index directory not found: {INDEX_DIR}")
        return False

    # 创建备份目录
    os.makedirs(BACKUP_BASE_DIR, exist_ok=True)

    # 生成备份名称（带时间戳）
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_name = f"index_backup_{timestamp}"
    backup_path = os.path.join(BACKUP_BASE_DIR, backup_name)

    try:
        print(f"[Creating backup...]")
        print(f"  Source: {INDEX_DIR}")
        print(f"  Target: {backup_path}")

        # 复制整个索引目录
        shutil.copytree(INDEX_DIR, backup_path)

        # 计算大小
        total_size = sum(
            os.path.getsize(os.path.join(dirpath, filename))
            for dirpath, _, filenames in os.walk(backup_path)
            for filename in filenames
        ) / (1024 * 1024)

        print(f"[OK] Backup created successfully!")
        print(f"  Size: {total_size:.1f} MB")

        # 清理旧备份
        cleanup_old_backups()

        return True

    except Exception as e:
        print(f"[ERROR] Backup failed: {e}")
        return False


def cleanup_old_backups():
    """清理旧备份，保留最近的 MAX_BACKUPS 个"""
    backups = []

    for item in Path(BACKUP_BASE_DIR).iterdir():
        if item.is_dir() and item.name.startswith("index_backup_"):
            # 提取时间戳
            try:
                timestamp_str = item.name.replace("index_backup_", "")
                timestamp = datetime.strptime(timestamp_str, "%Y%m%d_%H%M%S")
                backups.append((timestamp, item))
            except:
                pass

    # 按时间排序（最新的在前）
    backups.sort(reverse=True, key=lambda x: x[0])

    # 删除超过 MAX_BACKUPS 的旧备份
    if len(backups) > MAX_BACKUPS:
        for _, old_backup in backups[MAX_BACKUPS:]:
            try:
                shutil.rmtree(old_backup)
                print(f"[Deleted old backup: {old_backup.name}]")
            except Exception as e:
                print(f"[Warning] Could not delete {old_backup.name}: {e}")


def list_backups():
    """列出所有备份"""
    backup_base = Path(BACKUP_BASE_DIR)

    if not backup_base.exists():
        print("[No backups found]")
        return

    backups = []
    for item in backup_base.iterdir():
        if item.is_dir() and item.name.startswith("index_backup_"):
            try:
                timestamp_str = item.name.replace("index_backup_", "")
                timestamp = datetime.strptime(timestamp_str, "%Y%m%d_%H%M%S")

                # 计算大小
                total_size = sum(
                    os.path.getsize(os.path.join(dirpath, filename))
                    for dirpath, _, filenames in os.walk(item)
                    for filename in filenames
                ) / (1024 * 1024)

                backups.append((timestamp, item, total_size))
            except:
                pass

    if not backups:
        print("[No backups found]")
        return

    # 按时间排序
    backups.sort(reverse=True, key=lambda x: x[0])

    print(f"\n[Found {len(backups)} backup(s)]")
    print("=" * 70)

    for timestamp, path, size in backups:
        print(f"  - {path.name}")
        print(f"    Time: {timestamp.strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"    Size: {size:.1f} MB")
        print()


def restore_from_backup(backup_name=None):
    """从备份恢复索引"""
    backup_base = Path(BACKUP_BASE_DIR)

    if not backup_base.exists():
        print("[ERROR] No backups found")
        return False

    # 如果没有指定备份，使用最新的
    if backup_name is None:
        backups = []
        for item in backup_base.iterdir():
            if item.is_dir() and item.name.startswith("index_backup_"):
                try:
                    timestamp_str = item.name.replace("index_backup_", "")
                    timestamp = datetime.strptime(timestamp_str, "%Y%m%d_%H%M%S")
                    backups.append((timestamp, item))
                except:
                    pass

        if not backups:
            print("[ERROR] No backups found")
            return False

        # 使用最新的备份
        backups.sort(reverse=True, key=lambda x: x[0])
        backup_path = backups[0][1]
        print(f"[Using latest backup: {backup_path.name}]")
    else:
        backup_path = backup_base / backup_name
        if not backup_path.exists():
            print(f"[ERROR] Backup not found: {backup_name}")
            return False

    # 检查目标索引是否存在
    if os.path.exists(INDEX_DIR):
        print(f"[WARNING] Target index already exists: {INDEX_DIR}")
        response = input("Overwrite? (yes/no): ").strip().lower()
        if response != 'yes':
            print("[Cancelled]")
            return False

        # 备份当前索引
        current_backup = f"{INDEX_DIR}_before_restore_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        print(f"[Backing up current index to: {current_backup}]")
        try:
            shutil.copytree(INDEX_DIR, current_backup)
        except Exception as e:
            print(f"[ERROR] Backup failed: {e}")
            return False

    try:
        # 删除旧索引（如果存在）
        if os.path.exists(INDEX_DIR):
            shutil.rmtree(INDEX_DIR)

        # 复制备份
        shutil.copytree(backup_path, INDEX_DIR)

        print(f"[OK] Index restored successfully!")
        return True

    except Exception as e:
        print(f"[ERROR] Restore failed: {e}")
        return False


def main():
    import sys

    print("=" * 70)
    print("RAG Index Backup Tool".center(70))
    print("=" * 70)

    if len(sys.argv) > 1:
        command = sys.argv[1].lower()

        if command == "create":
            create_backup()

        elif command == "list":
            list_backups()

        elif command == "restore":
            if len(sys.argv) > 2:
                restore_from_backup(sys.argv[2])
            else:
                restore_from_backup()

        else:
            print(f"\nUsage:")
            print(f"  python backup_index.py create    - Create a new backup")
            print(f"  python backup_index.py list      - List all backups")
            print(f"  python backup_index.py restore   - Restore from latest backup")
            print(f"  python backup_index.py restore <name> - Restore from specific backup")
    else:
        # 默认：创建备份
        create_backup()

    print("\n" + "=" * 70)


if __name__ == "__main__":
    main()
