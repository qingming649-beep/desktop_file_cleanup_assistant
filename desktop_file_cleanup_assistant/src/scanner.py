import os
import hashlib
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Any


@dataclass
class FileInfo:
    path: str
    size: int
    modified_time: datetime
    extension: str
    hash: Optional[str] = None


@dataclass
class ScanResult:
    total_files: int = 0
    total_size: int = 0
    large_files: List[FileInfo] = field(default_factory=list)
    duplicate_files: Dict[str, List[FileInfo]] = field(default_factory=dict)
    old_files: List[FileInfo] = field(default_factory=list)
    temp_files: List[FileInfo] = field(default_factory=list)


TEMP_EXTENSIONS = {
    '.tmp', '.temp', '.log', '.bak', '.cache', '.crdownload',
    '.part', '.swp', '.swo', '.~', '.lnk',
    'thumbs.db', 'desktop.ini',
}


class Scanner:
    def __init__(
        self,
        large_file_threshold: int = 100 * 1024 * 1024,
        old_file_days: int = 365,
    ):
        self.large_file_threshold = large_file_threshold
        self.old_file_days = old_file_days
        self.temp_extensions = TEMP_EXTENSIONS

    def get_file_hash(self, file_path: str, chunk_size: int = 8192) -> str:
        hasher = hashlib.md5()
        try:
            with open(file_path, 'rb') as f:
                while chunk := f.read(chunk_size):
                    hasher.update(chunk)
            return hasher.hexdigest()
        except (IOError, PermissionError):
            return ""

    def get_file_info(self, file_path: str, calculate_hash: bool = False) -> Optional[FileInfo]:
        try:
            stat = os.stat(file_path)
            ext = os.path.splitext(file_path)[1].lower()
            mtime = datetime.fromtimestamp(stat.st_mtime)
            
            file_hash = None
            if calculate_hash:
                file_hash = self.get_file_hash(file_path)
            
            return FileInfo(
                path=file_path,
                size=stat.st_size,
                modified_time=mtime,
                extension=ext,
                hash=file_hash,
            )
        except (IOError, PermissionError, OSError):
            return None

    def is_temp_file(self, file_info: FileInfo) -> bool:
        if file_info.extension in self.temp_extensions:
            return True
        base_name = os.path.basename(file_info.path).lower()
        if base_name in self.temp_extensions:
            return True
        return False

    def is_old_file(self, file_info: FileInfo, now: datetime) -> bool:
        delta = now - file_info.modified_time
        return delta.days >= self.old_file_days

    def is_large_file(self, file_info: FileInfo) -> bool:
        return file_info.size >= self.large_file_threshold

    def scan_directory(self, directory: str) -> ScanResult:
        result = ScanResult()
        all_files: List[FileInfo] = []
        size_to_files: Dict[int, List[FileInfo]] = {}
        now = datetime.now()
        
        dir_path = Path(directory)
        if not dir_path.exists() or not dir_path.is_dir():
            return result
        
        for root, _, files in os.walk(directory):
            for filename in files:
                full_path = os.path.join(root, filename)
                
                file_info = self.get_file_info(full_path, calculate_hash=False)
                if not file_info:
                    continue
                
                result.total_files += 1
                result.total_size += file_info.size
                all_files.append(file_info)
                
                if file_info.size in size_to_files:
                    size_to_files[file_info.size].append(file_info)
                else:
                    size_to_files[file_info.size] = [file_info]
                
                if self.is_large_file(file_info):
                    result.large_files.append(file_info)
                
                if self.is_temp_file(file_info):
                    result.temp_files.append(file_info)
                
                if self.is_old_file(file_info, now):
                    result.old_files.append(file_info)
        
        result.large_files.sort(key=lambda x: x.size, reverse=True)
        result.old_files.sort(key=lambda x: x.modified_time)
        result.temp_files.sort(key=lambda x: x.size, reverse=True)
        
        for size, files in size_to_files.items():
            if len(files) < 2:
                continue
            
            hash_to_files: Dict[str, List[FileInfo]] = {}
            for file_info in files:
                file_info.hash = self.get_file_hash(file_info.path)
                if not file_info.hash:
                    continue
                
                if file_info.hash in hash_to_files:
                    hash_to_files[file_info.hash].append(file_info)
                else:
                    hash_to_files[file_info.hash] = [file_info]
            
            for file_hash, dup_files in hash_to_files.items():
                if len(dup_files) >= 2:
                    result.duplicate_files[file_hash] = dup_files
        
        return result


def format_size(size: int) -> str:
    for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
        if size < 1024.0:
            return f"{size:.2f} {unit}"
        size /= 1024.0
    return f"{size:.2f} PB"


def format_datetime(dt: datetime) -> str:
    return dt.strftime("%Y-%m-%d %H:%M:%S")
