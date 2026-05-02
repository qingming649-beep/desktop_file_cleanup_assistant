# 桌面文件清理助手

一个安全的磁盘空间分析工具，扫描指定目录并生成清理建议报告。**完全处于预览模式，不会删除任何文件。**

---

## 目录
- [安全声明](#安全声明)
- [功能特性](#功能特性)
- [安装依赖](#安装依赖)
- [快速开始](#快速开始)
- [命令说明](#命令说明)
  - [scan 命令（扫描分析）](#scan-命令扫描分析)
  - [generate-test-data 命令（生成测试数据）](#generate-test-data-命令生成测试数据)
- [扫描逻辑详解](#扫描逻辑详解)
  - [大文件检测](#大文件检测)
  - [重复文件检测](#重复文件检测)
  - [旧文件检测](#旧文件检测)
  - [临时文件检测](#临时文件检测)
- [报告内容](#报告内容)
- [自动化验证](#自动化验证)
- [项目结构](#项目结构)

---

## 安全声明

⚠️ **重要安全提示**

**此工具不会删除任何文件！**

- 仅执行**只读操作**：读取文件元数据（大小、修改时间）、计算文件哈希
- 所有操作都是**预览和报告**模式
- 不会执行 `delete`、`remove`、`unlink` 等任何删除操作
- 测试脚本在验证完成后会清理临时测试目录（仅限测试创建的文件）
- 用户需要手动确认后，再决定是否删除文件

---

## 功能特性

| 功能 | 说明 |
|------|------|
| 🔍 **大文件扫描** | 识别超过阈值的文件，帮助释放磁盘空间 |
| 🔄 **重复文件扫描** | 基于内容哈希检测完全相同的文件 |
| 📅 **旧文件扫描** | 识别长期未修改的文件，可能已不再需要 |
| 🗑️ **临时文件扫描** | 识别常见的临时文件类型 |
| 📊 **可视化报告** | 使用 rich 库生成美观的终端报告 |
| ⚠️ **风险等级** | 为每个文件标注风险等级（低/中等/高/极高） |
| 🧪 **测试支持** | 提供测试数据生成和自动化验证脚本 |

---

## 安装依赖

```bash
pip install -r requirements.txt
```

依赖项：
- `click>=8.0.0` - 命令行界面框架
- `rich>=12.0.0` - 终端格式化输出

---

## 快速开始

### 1. 生成测试数据（可选）

```bash
python cli.py generate-test-data ./test_data
```

### 2. 扫描目录

```bash
# 基本扫描
python cli.py scan ./test_data

# 自定义阈值扫描
python cli.py scan ./test_data --large-threshold 50MB --old-days 180

# 只查看特定类别
python cli.py scan ./test_data --category large
python cli.py scan ./test_data --category duplicate
```

### 3. 运行自动化验证

```bash
python test_verification.py
```

---

## 命令说明

### scan 命令（扫描分析）

```bash
python cli.py scan DIRECTORY [OPTIONS]
```

**参数说明：**

| 参数 | 简写 | 类型 | 默认值 | 说明 |
|------|------|------|--------|------|
| `DIRECTORY` | - | 路径 | 必填 | 要扫描的目录路径（必须存在） |
| `--large-threshold` | `-l` | 字符串 | `100MB` | 大文件阈值，支持单位：B/KB/MB/GB |
| `--old-days` | `-o` | 整数 | `365` | 旧文件天数阈值，超过此天数未修改视为旧文件 |
| `--limit` | `-n` | 整数 | `20` | 每个类别显示的文件数量限制 |
| `--category` | `-c` | 选择 | `all` | 报告类别：`all`/`summary`/`large`/`duplicate`/`old`/`temp` |

**使用示例：**

```bash
# 使用默认设置扫描
python cli.py scan C:\Users\Desktop

# 自定义大文件阈值为 200MB，旧文件阈值为 90 天
python cli.py scan C:\Users\Desktop --large-threshold 200MB --old-days 90

# 只显示概览
python cli.py scan C:\Users\Desktop --category summary

# 显示更多文件
python cli.py scan C:\Users\Desktop --limit 50
```

### generate-test-data 命令（生成测试数据）

```bash
python cli.py generate-test-data OUTPUT_DIR [OPTIONS]
```

**参数说明：**

| 参数 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| `OUTPUT_DIR` | 路径 | 必填 | 测试数据输出目录 |
| `--large-count` | 整数 | `3` | 生成的大文件数量 |
| `--large-size` | 字符串 | `50MB` | 每个大文件的大小 |
| `--duplicate-groups` | 整数 | `2` | 重复文件组数 |
| `--duplicate-per-group` | 整数 | `3` | 每组重复文件数量 |
| `--old-files` | 整数 | `5` | 旧文件数量 |
| `--old-days` | 整数 | `400` | 旧文件修改时间的天数 |
| `--temp-files` | 整数 | `4` | 临时文件数量 |

**使用示例：**

```bash
# 默认设置
python cli.py generate-test-data ./test_data

# 自定义设置
python cli.py generate-test-data ./my_test \
    --large-count 5 \
    --large-size 10MB \
    --duplicate-groups 3 \
    --duplicate-per-group 4 \
    --old-files 10 \
    --old-days 500 \
    --temp-files 6
```

---

## 扫描逻辑详解

### 大文件检测

**文件位置：** `src/scanner.py:106-108`

```python
def is_large_file(self, file_info: FileInfo) -> bool:
    return file_info.size >= self.large_file_threshold
```

**判断逻辑：**
- 比较文件大小是否**大于等于**大文件阈值
- 阈值默认为 `100MB`，可通过 `--large-threshold` 参数自定义
- 支持的单位：`B`, `KB`, `MB`, `GB`（不区分大小写）

**风险等级：**
- 小于 1GB：**中等风险**
- 大于等于 1GB：**高风险**

---

### 重复文件检测

**文件位置：** `src/scanner.py:89-130`

**判断逻辑：**

```python
# 1. 第一步：按文件大小分组（快速筛选）
# 只有相同大小的文件才可能是重复文件
for size, files in size_to_files.items():
    if len(files) < 2:
        continue
    
    # 2. 第二步：计算 MD5 哈希（精确判断）
    hash_to_files: Dict[str, List[FileInfo]] = {}
    for file_info in files:
        file_info.hash = self.get_file_hash(file_info.path)
        
    # 3. 第三步：按哈希分组
    for file_hash, dup_files in hash_to_files.items():
        if len(dup_files) >= 2:
            result.duplicate_files[file_hash] = dup_files
```

**详细说明：**

| 步骤 | 方法 | 说明 |
|------|------|------|
| 1 | **按大小分组** | 快速排除不可能是重复的文件 |
| 2 | **计算 MD5 哈希** | `src/scanner.py:31-41`，分块读取避免内存溢出 |
| 3 | **按哈希分组** | 相同哈希的文件视为内容完全相同 |

**优势：**
- **效率高**：先按大小筛选，避免对所有文件计算哈希
- **准确性高**：MD5 哈希冲突概率极低，适合文件去重
- **内存友好**：分块（8KB）读取文件，大文件也不会内存溢出

**风险等级：**
- 所有重复文件：**低风险**（保留一份即可删除其他副本）

---

### 旧文件检测

**文件位置：** `src/scanner.py:103-105`

```python
def is_old_file(self, file_info: FileInfo, now: datetime) -> bool:
    delta = now - file_info.modified_time
    return delta.days >= self.old_file_days
```

**判断逻辑：**
- 计算当前时间与文件最后修改时间的差值
- 如果差值天数**大于等于**阈值，则标记为旧文件
- 阈值默认为 `365` 天，可通过 `--old-days` 参数自定义

**注意事项：**
- 使用的是文件的 `mtime`（修改时间），而非创建时间
- 某些系统操作会更新 mtime（如复制、移动），请结合文件名判断

**风险等级：**
- 所有旧文件：**中等风险**（需要仔细确认是否仍需要）

---

### 临时文件检测

**文件位置：** `src/scanner.py:25-30`

```python
TEMP_EXTENSIONS = {
    '.tmp', '.temp', '.log', '.bak', '.cache', '.crdownload',
    '.part', '.swp', '.swo', '.~', '.lnk',
    'thumbs.db', 'desktop.ini',
}
```

**判断逻辑：** `src/scanner.py:95-101`

```python
def is_temp_file(self, file_info: FileInfo) -> bool:
    # 检查扩展名
    if file_info.extension in self.temp_extensions:
        return True
    # 检查特定文件名（如 thumbs.db, desktop.ini）
    base_name = os.path.basename(file_info.path).lower()
    if base_name in self.temp_extensions:
        return True
    return False
```

**识别的临时文件类型：**

| 类型/扩展名 | 说明 | 风险 |
|-------------|------|------|
| `.tmp` | 通用临时文件 | 低风险 |
| `.temp` | 通用临时文件 | 低风险 |
| `.log` | 日志文件 | 低风险 |
| `.bak` | 备份文件 | 低风险 |
| `.cache` | 缓存文件 | 低风险 |
| `.crdownload` | Chrome 未完成下载 | 低风险 |
| `.part` | Firefox/迅雷未完成下载 | 低风险 |
| `.swp`, `.swo` | Vim 交换文件 | 低风险 |
| `thumbs.db` | Windows 缩略图缓存 | 低风险 |
| `desktop.ini` | Windows 文件夹配置 | 低风险 |

**风险等级：**
- 所有临时文件：**低风险**（通常可以安全删除）

---

## 报告内容

报告包含以下部分：

### 1. 扫描结果概览

```
╭─────────────────────────────────── 📊 扫描结果 ───────────────────────────────────╮
│                           扫描结果概览                                               │
│ ╭──────────┬──────────┬───────────╮                                                │
│ │ 类别     │ 文件数量 │  占用空间 │                                                │
│ ├──────────┼──────────┼───────────┤                                                │
│ │ 总文件数 │       12 │  20.28 MB │                                                │
│ │ 大文件   │        2 │  20.00 MB │                                                │
│ │ 重复文件 │        4 │ 279.52 KB │                                                │
│ │ 旧文件   │        3 │   1.67 KB │                                                │
│ │ 临时文件 │        3 │  709.00 B │                                                │
│ ╰──────────┴──────────┴───────────╯                                                │
╰──────────────────────────────────── 共扫描 12 个文件 ──────────────────────────────╯
```

### 2. 详细类别报告

每个文件类别显示：

| 列名 | 说明 |
|------|------|
| `#` | 序号 |
| `文件路径` | 完整的文件路径 |
| `大小` | 格式化的文件大小（B/KB/MB/GB/TB） |
| `修改时间` | 最后修改时间（YYYY-MM-DD HH:MM:SS） |
| `类型` | 仅临时文件显示扩展名 |
| `风险等级` | 低/中等/高/极高风险 |

**示例（大文件）：**
```
╭────────────────────────────────────────────────────── 📁 大文件 ───────────────────────────────────────────────────────╮
│ ╭─────┬───────────────────────────────────────────────────────────────┬──────────┬─────────────────────┬──────────╮ │
│ │   # │ 文件路径                                                      │     大小 │ 修改时间            │ 风险等级 │ │
│ ├─────┼───────────────────────────────────────────────────────────────┼──────────┼─────────────────────┼──────────┤ │
│ │   1 │ C:\Users\test\large_files\large_file_1.bin                  │ 10.00 MB │ 2026-05-02 13:57:17 │ 中等风险 │ │
│ │   2 │ C:\Users\test\large_files\large_file_2.bin                  │ 10.00 MB │ 2026-05-02 13:57:17 │ 中等风险 │ │
│ ╰─────┴───────────────────────────────────────────────────────────────┴──────────┴─────────────────────┴──────────╯ │
╰───── 大文件占用大量磁盘空间。删除前请确认这些文件是否仍需要。常见大文件包括：视频、安装包、压缩包、虚拟磁盘文件等。 ─────╯
```

### 3. 安全提示

```
╔════════════════════════════════════════════════════ 🛡️ 安全提示 ════════════════════════════════════════════════════╗
║ ⚠️  注意：此为预览模式，不会删除任何文件。                                                                          ║
║ 请仔细检查上述文件列表，确认无误后再考虑手动删除。                                                                  ║
╚═════════════════════════════════════════════════════════════════════════════════════════════════════════════════════╝
```

---

## 自动化验证

运行 `test_verification.py` 进行完整的功能验证：

```bash
python test_verification.py
```

### 验证项目

| 测试项 | 验证内容 |
|--------|----------|
| **大文件检测** | 5 个大文件（15MB）被正确识别，普通文件（5MB）不被误报 |
| **重复文件检测** | 3 组重复文件，每组 2-4 个，按内容哈希正确分组 |
| **旧文件检测** | 5 个旧文件（修改时间 400 天前）被正确识别，普通文件不被误报 |
| **临时文件检测** | 6 个临时文件（.tmp, .temp, .log, .bak, .cache, thumbs.db）被正确识别 |
| **普通文件保护** | 正常文件不会被误报为任何需要清理的类型 |
| **文件安全验证** | 扫描前后文件数量相同，所有文件都未被删除 |

### 测试数据结构

```
test_verify_xxxxxxxx/
├── large_files/
│   ├── large_1.bin (15MB) ← 大文件
│   ├── large_2.bin (15MB) ← 大文件
│   ├── large_3.bin (15MB) ← 大文件
│   ├── large_4.bin (15MB) ← 大文件
│   ├── large_5.bin (15MB) ← 大文件
│   └── normal_5mb.bin (5MB) ← 普通文件（不应被识别为大文件）
├── duplicates/
│   ├── group_1/
│   │   ├── file_a.txt ← 内容 "CONTENT_A"
│   │   └── file_b.txt ← 内容 "CONTENT_A" (重复)
│   └── group_2/
│       ├── copy1.txt ← 内容 "CONTENT_B_x1000"
│       ├── copy2.txt ← 内容 "CONTENT_B_x1000" (重复)
│       ├── copy3.txt ← 内容 "CONTENT_B_x1000" (重复)
│       └── copy4.txt ← 内容 "CONTENT_B_x1000" (重复)
├── old_files/
│   ├── old_1.txt (修改时间: 400天前) ← 旧文件
│   ├── old_2.txt (修改时间: 400天前) ← 旧文件
│   ├── old_3.txt (修改时间: 400天前) ← 旧文件
│   ├── old_4.txt (修改时间: 400天前) ← 旧文件
│   ├── old_5.txt (修改时间: 400天前) ← 旧文件
│   └── recent.txt (修改时间: 1天前) ← 普通文件（不应被识别为旧文件）
├── temp_files/
│   ├── cache_1.tmp ← 临时文件
│   ├── cache_2.temp ← 临时文件
│   ├── app.log ← 临时文件
│   ├── backup.bak ← 临时文件
│   ├── browser.cache ← 临时文件
│   └── thumbs.db ← 临时文件
└── normal/
    ├── document.txt ← 普通文件（无扩展名匹配）
    └── report.pdf ← 普通文件（.pdf 不是临时扩展名）
```

### 输出示例

```
========================================
  自动化验证测试开始
========================================

📁 创建测试目录: C:\Users\...\test_verify_abc123

[1/6] 测试大文件检测...
      ✅ 通过: 正确识别了 5 个大文件
      ✅ 通过: 普通文件未被误报为大文件

[2/6] 测试重复文件检测...
      ✅ 通过: 正确识别了 3 组重复文件
      ✅ 通过: 组 1 有 2 个重复文件 (正确)
      ✅ 通过: 组 2 有 4 个重复文件 (正确)
      ✅ 通过: 所有重复文件内容哈希一致

[3/6] 测试旧文件检测...
      ✅ 通过: 正确识别了 5 个旧文件
      ✅ 通过: 普通文件未被误报为旧文件

[4/6] 测试临时文件检测...
      ✅ 通过: 正确识别了 6 个临时文件
      ✅ 通过: .tmp 文件被正确识别
      ✅ 通过: .temp 文件被正确识别
      ✅ 通过: .log 文件被正确识别
      ✅ 通过: .bak 文件被正确识别
      ✅ 通过: .cache 文件被正确识别
      ✅ 通过: thumbs.db 被正确识别

[5/6] 测试普通文件不会误报...
      ✅ 通过: 普通文件不会被误报为大文件
      ✅ 通过: 普通文件不会被误报为旧文件
      ✅ 通过: 普通文件不会被误报为临时文件

[6/6] 验证文件安全（扫描后文件仍然存在）...
      ✅ 通过: 扫描前后文件数量相同 (21 个)
      ✅ 通过: 所有文件都未被删除或修改

========================================
  ✅ 所有测试通过！
========================================

📊 测试统计:
  - 总测试项: 6
  - 通过: 6
  - 失败: 0

🧹 已清理测试目录
```

---

## 项目结构

```
desktop_file_cleanup_assistant/
├── cli.py                  # 命令行入口
├── requirements.txt        # 依赖文件
├── README.md               # 本文档
├── test_verification.py    # 自动化验证脚本
├── src/
│   ├── __init__.py
│   ├── scanner.py          # 核心扫描逻辑
│   └── reporter.py         # 报告生成
└── test_data/              # 测试数据（可选）
    ├── duplicate_files/
    ├── large_files/
    ├── old_files/
    └── temp_files/
```

---

## 模块说明

### src/scanner.py

核心扫描模块，包含：

| 类/函数 | 说明 |
|---------|------|
| `FileInfo` | 文件信息数据类（路径、大小、修改时间、扩展名、哈希） |
| `ScanResult` | 扫描结果数据类 |
| `Scanner` | 扫描器类 |
| `format_size()` | 格式化文件大小 |
| `format_datetime()` | 格式化日期时间 |

**Scanner 类方法：**

| 方法 | 说明 |
|------|------|
| `get_file_hash()` | 计算文件 MD5 哈希（分块读取） |
| `get_file_info()` | 获取文件完整信息 |
| `is_temp_file()` | 判断是否为临时文件 |
| `is_old_file()` | 判断是否为旧文件 |
| `is_large_file()` | 判断是否为大文件 |
| `scan_directory()` | 扫描目录，返回 ScanResult |

### src/reporter.py

报告生成模块，包含：

| 类/函数 | 说明 |
|---------|------|
| `get_risk_description()` | 获取风险说明文本 |
| `get_risk_level()` | 确定文件风险等级 |
| `Reporter` | 报告生成器类 |

**Reporter 类方法：**

| 方法 | 说明 |
|------|------|
| `print_summary()` | 打印概览表格 |
| `print_large_files()` | 打印大文件列表 |
| `print_duplicate_files()` | 打印重复文件组 |
| `print_old_files()` | 打印旧文件列表 |
| `print_temp_files()` | 打印临时文件列表 |
| `print_full_report()` | 打印完整报告 |

---

## 许可证

仅供学习和个人使用。

---

**最后更新：** 2026-05-02
