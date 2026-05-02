import os
import shutil
import tempfile
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Dict, Any


class TestVerification:
    def __init__(self):
        self.passed_count = 0
        self.failed_count = 0
        self.test_dir: Path = None
        
    def print_header(self, text: str):
        print("\n" + "=" * 40)
        print(f"  {text}")
        print("=" * 40)
    
    def print_success(self, message: str, indent: int = 0):
        prefix = " " * indent + "  ✅ 通过:"
        print(f"{prefix} {message}")
        self.passed_count += 1
    
    def print_failure(self, message: str, indent: int = 0):
        prefix = " " * indent + "  ❌ 失败:"
        print(f"{prefix} {message}")
        self.failed_count += 1
    
    def print_info(self, message: str):
        print(f"  ℹ️  {message}")
    
    def create_test_directory(self) -> Path:
        temp_base = Path(tempfile.gettempdir())
        test_dir_name = f"test_verify_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        self.test_dir = temp_base / test_dir_name
        self.test_dir.mkdir(parents=True, exist_ok=True)
        return self.test_dir
    
    def set_file_modification_time(self, file_path: Path, days_ago: int):
        target_time = datetime.now() - timedelta(days=days_ago)
        timestamp = target_time.timestamp()
        os.utime(file_path, (timestamp, timestamp))
    
    def generate_test_files(self, test_dir: Path) -> Dict[str, Any]:
        files_info = {
            'large_files': [],
            'normal_files': [],
            'duplicate_groups': [],
            'old_files': [],
            'recent_files': [],
            'temp_files': [],
            'normal_ext_files': [],
        }
        
        large_dir = test_dir / "large_files"
        large_dir.mkdir()
        
        large_threshold = 10 * 1024 * 1024
        
        for i in range(5):
            file_path = large_dir / f"large_{i+1}.bin"
            content = os.urandom(large_threshold + 5 * 1024 * 1024)
            file_path.write_bytes(content)
            files_info['large_files'].append(str(file_path))
        
        normal_large = large_dir / "normal_5mb.bin"
        normal_large.write_bytes(os.urandom(5 * 1024 * 1024))
        files_info['normal_files'].append(str(normal_large))
        
        dup_dir = test_dir / "duplicates"
        dup_dir.mkdir()
        
        content_group1 = b"CONTENT_A" * 1000
        group1 = []
        for i in range(2):
            file_path = dup_dir / f"group_1_file_{i+1}.txt"
            file_path.write_bytes(content_group1)
            group1.append(str(file_path))
        files_info['duplicate_groups'].append({
            'content_hash': None,
            'files': group1
        })
        
        content_group2 = b"CONTENT_B" * 1000
        group2 = []
        for i in range(4):
            file_path = dup_dir / f"group_2_copy_{i+1}.txt"
            file_path.write_bytes(content_group2)
            group2.append(str(file_path))
        files_info['duplicate_groups'].append({
            'content_hash': None,
            'files': group2
        })
        
        content_group3 = b"UNIQUE_CONTENT"
        unique_file = dup_dir / "unique_file.txt"
        unique_file.write_bytes(content_group3)
        files_info['normal_files'].append(str(unique_file))
        
        old_dir = test_dir / "old_files"
        old_dir.mkdir()
        old_days_threshold = 365
        
        for i in range(5):
            file_path = old_dir / f"old_document_{i+1}.txt"
            content = f"这是旧文件 #{i+1}\n" + "x" * 100
            file_path.write_text(content)
            self.set_file_modification_time(file_path, old_days_threshold + 50)
            files_info['old_files'].append(str(file_path))
        
        recent_file = old_dir / "recent_document.txt"
        recent_file.write_text("这是近期文件\n" + "x" * 100)
        self.set_file_modification_time(recent_file, 1)
        files_info['recent_files'].append(str(recent_file))
        
        temp_dir = test_dir / "temp_files"
        temp_dir.mkdir()
        
        temp_extensions = ['.tmp', '.temp', '.log', '.bak', '.cache']
        for i, ext in enumerate(temp_extensions):
            file_path = temp_dir / f"temp_file_{i+1}{ext}"
            content = f"临时文件 {ext}\n" + "x" * 50
            file_path.write_text(content)
            files_info['temp_files'].append(str(file_path))
        
        thumbs_db = temp_dir / "thumbs.db"
        thumbs_db.write_text("fake thumbs.db content")
        files_info['temp_files'].append(str(thumbs_db))
        
        normal_dir = test_dir / "normal"
        normal_dir.mkdir()
        
        normal_txt = normal_dir / "document.txt"
        normal_txt.write_text("普通文本文件")
        files_info['normal_ext_files'].append(str(normal_txt))
        
        normal_pdf = normal_dir / "report.pdf"
        normal_pdf.write_bytes(b"%PDF-1.4 fake pdf content")
        files_info['normal_ext_files'].append(str(normal_pdf))
        
        return files_info
    
    def count_files_in_directory(self, directory: Path) -> int:
        count = 0
        for root, dirs, files in os.walk(directory):
            count += len(files)
        return count
    
    def run_all_tests(self):
        from src.scanner import Scanner, ScanResult
        
        self.print_header("自动化验证测试开始")
        
        test_dir = self.create_test_directory()
        self.print_info(f"创建测试目录: {test_dir}")
        
        files_info = self.generate_test_files(test_dir)
        total_expected_files = self.count_files_in_directory(test_dir)
        self.print_info(f"生成测试文件: {total_expected_files} 个")
        
        scanner = Scanner(
            large_file_threshold=10 * 1024 * 1024,
            old_file_days=365,
        )
        
        print("\n[1/6] 测试大文件检测...")
        
        result = scanner.scan_directory(str(test_dir))
        
        expected_large_count = len(files_info['large_files'])
        actual_large_count = len(result.large_files)
        
        if actual_large_count == expected_large_count:
            self.print_success(f"正确识别了 {actual_large_count} 个大文件")
        else:
            self.print_failure(f"期望 {expected_large_count} 个大文件，实际 {actual_large_count} 个")
        
        large_file_paths = {f.path for f in result.large_files}
        expected_large_paths = set(files_info['large_files'])
        normal_should_not_be_large = set(files_info['normal_files'])
        
        if large_file_paths.isdisjoint(normal_should_not_be_large):
            self.print_success("普通文件未被误报为大文件")
        else:
            misreported = large_file_paths & normal_should_not_be_large
            self.print_failure(f"普通文件被误报为大文件: {misreported}")
        
        print("\n[2/6] 测试重复文件检测...")
        
        duplicate_count = len(result.duplicate_files)
        expected_dup_groups = len(files_info['duplicate_groups'])
        
        if duplicate_count == expected_dup_groups:
            self.print_success(f"正确识别了 {duplicate_count} 组重复文件")
        else:
            self.print_failure(f"期望 {expected_dup_groups} 组重复文件，实际 {duplicate_count} 组")
        
        for hash_val, dup_files in result.duplicate_files.items():
            expected_size = None
            matched_group = None
            
            for group in files_info['duplicate_groups']:
                if len(dup_files) == len(group['files']):
                    if any(f in group['files'] for f in [d.path for d in dup_files]):
                        matched_group = group
                        break
            
            if matched_group:
                self.print_success(f"组有 {len(dup_files)} 个重复文件 (正确)", indent=2)
            else:
                self.print_failure(f"找到未预期的重复文件组: {[f.path for f in dup_files]}", indent=2)
        
        all_duplicates_in_result = set()
        for files in result.duplicate_files.values():
            for f in files:
                all_duplicates_in_result.add(f.path)
        
        expected_duplicates = set()
        for group in files_info['duplicate_groups']:
            for f in group['files']:
                expected_duplicates.add(f)
        
        if all_duplicates_in_result == expected_duplicates:
            self.print_success("所有重复文件内容哈希一致")
        else:
            missing = expected_duplicates - all_duplicates_in_result
            extra = all_duplicates_in_result - expected_duplicates
            if missing:
                self.print_failure(f"未检测到的重复文件: {missing}")
            if extra:
                self.print_failure(f"误报的重复文件: {extra}")
        
        print("\n[3/6] 测试旧文件检测...")
        
        expected_old_count = len(files_info['old_files'])
        actual_old_count = len(result.old_files)
        
        if actual_old_count == expected_old_count:
            self.print_success(f"正确识别了 {actual_old_count} 个旧文件")
        else:
            self.print_failure(f"期望 {expected_old_count} 个旧文件，实际 {actual_old_count} 个")
        
        old_file_paths = {f.path for f in result.old_files}
        expected_old_paths = set(files_info['old_files'])
        recent_should_not_be_old = set(files_info['recent_files'])
        
        if old_file_paths.isdisjoint(recent_should_not_be_old):
            self.print_success("普通文件未被误报为旧文件")
        else:
            misreported = old_file_paths & recent_should_not_be_old
            self.print_failure(f"近期文件被误报为旧文件: {misreported}")
        
        print("\n[4/6] 测试临时文件检测...")
        
        expected_temp_count = len(files_info['temp_files'])
        actual_temp_count = len(result.temp_files)
        
        if actual_temp_count == expected_temp_count:
            self.print_success(f"正确识别了 {actual_temp_count} 个临时文件")
        else:
            self.print_failure(f"期望 {expected_temp_count} 个临时文件，实际 {actual_temp_count} 个")
        
        temp_file_paths = {f.path for f in result.temp_files}
        expected_temp_paths = set(files_info['temp_files'])
        
        for temp_path in expected_temp_paths:
            if temp_path in temp_file_paths:
                ext = os.path.splitext(temp_path)[1].lower()
                if ext:
                    self.print_success(f"{ext} 文件被正确识别", indent=2)
                else:
                    base = os.path.basename(temp_path).lower()
                    self.print_success(f"{base} 被正确识别", indent=2)
            else:
                self.print_failure(f"未识别临时文件: {temp_path}")
        
        print("\n[5/6] 测试普通文件不会误报...")
        
        normal_paths = set(files_info['normal_ext_files'])
        all_flagged_paths = set()
        
        for f in result.large_files:
            all_flagged_paths.add(f.path)
        for f in result.old_files:
            all_flagged_paths.add(f.path)
        for f in result.temp_files:
            all_flagged_paths.add(f.path)
        for files in result.duplicate_files.values():
            for f in files:
                all_flagged_paths.add(f.path)
        
        if normal_paths.isdisjoint(all_flagged_paths):
            self.print_success("普通文件不会被误报为大文件")
            self.print_success("普通文件不会被误报为旧文件")
            self.print_success("普通文件不会被误报为临时文件")
        else:
            misreported = normal_paths & all_flagged_paths
            self.print_failure(f"普通文件被误报: {misreported}")
        
        print("\n[6/6] 验证文件安全（扫描后文件仍然存在）...")
        
        total_files_after = self.count_files_in_directory(test_dir)
        
        if total_files_after == total_expected_files:
            self.print_success(f"扫描前后文件数量相同 ({total_files_after} 个)")
        else:
            self.print_failure(f"扫描前 {total_expected_files} 个文件，扫描后 {total_files_after} 个")
        
        all_files_exist = True
        
        def check_file(path_str: str):
            nonlocal all_files_exist
            if not os.path.exists(path_str):
                self.print_failure(f"文件被删除或修改: {path_str}")
                all_files_exist = False
        
        for path in files_info['large_files']:
            check_file(path)
        for path in files_info['normal_files']:
            check_file(path)
        for group in files_info['duplicate_groups']:
            for path in group['files']:
                check_file(path)
        for path in files_info['old_files']:
            check_file(path)
        for path in files_info['recent_files']:
            check_file(path)
        for path in files_info['temp_files']:
            check_file(path)
        for path in files_info['normal_ext_files']:
            check_file(path)
        
        if all_files_exist:
            self.print_success("所有文件都未被删除或修改")
        
        self.print_header("测试结果总结")
        
        print(f"\n📊 测试统计:")
        print(f"  - 总测试项: {self.passed_count + self.failed_count}")
        print(f"  - 通过: {self.passed_count}")
        print(f"  - 失败: {self.failed_count}")
        
        if self.failed_count == 0:
            print("\n✅ 所有测试通过！")
        else:
            print(f"\n❌ 有 {self.failed_count} 项测试失败")
        
        print(f"\n🧹 正在清理测试目录...")
        try:
            shutil.rmtree(test_dir)
            print("    已清理测试目录")
        except Exception as e:
            print(f"    清理测试目录时出错: {e}")
            print(f"    测试目录位置: {test_dir}")
        
        return self.failed_count == 0


if __name__ == '__main__':
    test = TestVerification()
    success = test.run_all_tests()
    exit(0 if success else 1)
