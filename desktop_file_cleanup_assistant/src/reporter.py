from typing import List
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich import box

from .scanner import ScanResult, FileInfo, format_size, format_datetime


RISK_LEVELS = {
    'low': '[green]低风险[/green]',
    'medium': '[yellow]中等风险[/yellow]',
    'high': '[red]高风险[/red]',
    'critical': '[bold red]极高风险[/bold red]',
}


def get_risk_description(category: str) -> str:
    descriptions = {
        'large': (
            "大文件占用大量磁盘空间。删除前请确认这些文件是否仍需要。"
            "常见大文件包括：视频、安装包、压缩包、虚拟磁盘文件等。"
        ),
        'duplicate': (
            "重复文件是完全相同的文件副本。保留一份即可，其他副本可以安全删除。"
            "重复文件通常由复制操作或下载多次产生。"
        ),
        'old': (
            "长期未修改的文件可能已不再需要。请仔细确认这些文件的用途。"
            "旧文件可能是：旧项目备份、过期文档、旧版本安装包等。"
        ),
        'temp': (
            "临时文件通常可以安全删除。这些是应用程序创建的临时数据。"
            "但请注意：某些应用程序运行时可能仍在使用这些文件。"
        ),
    }
    return descriptions.get(category, '')


def get_risk_level(category: str, file_info: FileInfo) -> str:
    if category == 'temp':
        return 'low'
    elif category == 'duplicate':
        return 'low'
    elif category == 'old':
        return 'medium'
    elif category == 'large':
        if file_info.size > 1 * 1024 * 1024 * 1024:
            return 'high'
        return 'medium'
    return 'medium'


class Reporter:
    def __init__(self):
        self.console = Console()

    def print_summary(self, result: ScanResult):
        total_duplicates = sum(len(files) for files in result.duplicate_files.values())
        
        table = Table(title="扫描结果概览", box=box.ROUNDED)
        table.add_column("类别", style="cyan")
        table.add_column("文件数量", justify="right")
        table.add_column("占用空间", justify="right")
        
        table.add_row("总文件数", str(result.total_files), format_size(result.total_size))
        table.add_row("大文件", str(len(result.large_files)), format_size(sum(f.size for f in result.large_files)))
        table.add_row("重复文件", str(total_duplicates), format_size(sum(f.size for files in result.duplicate_files.values() for f in files)))
        table.add_row("旧文件", str(len(result.old_files)), format_size(sum(f.size for f in result.old_files)))
        table.add_row("临时文件", str(len(result.temp_files)), format_size(sum(f.size for f in result.temp_files)))
        
        self.console.print(Panel(table, title="[bold blue]📊 扫描结果[/bold blue]", subtitle=f"共扫描 {result.total_files} 个文件"))

    def print_large_files(self, files: List[FileInfo], limit: int = 20):
        if not files:
            self.console.print(Panel("[green]✓ 未发现大文件[/green]", title="[bold magenta]📁 大文件[/bold magenta]"))
            return
        
        table = Table(box=box.ROUNDED)
        table.add_column("#", justify="right", style="dim", width=3)
        table.add_column("文件路径", style="cyan")
        table.add_column("大小", justify="right", style="yellow")
        table.add_column("修改时间", style="dim")
        table.add_column("风险等级", style="bold")
        
        for i, file_info in enumerate(files[:limit], 1):
            risk = get_risk_level('large', file_info)
            table.add_row(
                str(i),
                file_info.path,
                format_size(file_info.size),
                format_datetime(file_info.modified_time),
                RISK_LEVELS[risk],
            )
        
        desc = get_risk_description('large')
        self.console.print(Panel(table, title="[bold magenta]📁 大文件[/bold magenta]", subtitle=desc))
        
        if len(files) > limit:
            self.console.print(f"[dim]... 还有 {len(files) - limit} 个大文件未显示[/dim]")

    def print_duplicate_files(self, duplicates: dict, limit: int = 10):
        if not duplicates:
            self.console.print(Panel("[green]✓ 未发现重复文件[/green]", title="[bold orange]🔄 重复文件[/bold orange]"))
            return
        
        count = 0
        for file_hash, files in list(duplicates.items())[:limit]:
            table = Table(box=box.ROUNDED, title=f"哈希值: {file_hash[:16]}...")
            table.add_column("#", justify="right", style="dim", width=3)
            table.add_column("文件路径", style="cyan")
            table.add_column("大小", justify="right", style="yellow")
            table.add_column("修改时间", style="dim")
            table.add_column("风险等级", style="bold")
            
            for i, file_info in enumerate(files, 1):
                risk = get_risk_level('duplicate', file_info)
                table.add_row(
                    str(i),
                    file_info.path,
                    format_size(file_info.size),
                    format_datetime(file_info.modified_time),
                    RISK_LEVELS[risk],
                )
            
            self.console.print(Panel(table, title=f"[bold orange]🔄 重复文件组 {count + 1} ({len(files)} 个文件)[/bold orange]"))
            count += 1
        
        desc = get_risk_description('duplicate')
        self.console.print(f"[dim]{desc}[/dim]")
        
        if len(duplicates) > limit:
            self.console.print(f"[dim]... 还有 {len(duplicates) - limit} 组重复文件未显示[/dim]")

    def print_old_files(self, files: List[FileInfo], limit: int = 20):
        if not files:
            self.console.print(Panel("[green]✓ 未发现长期未修改文件[/green]", title="[bold yellow]📅 长期未修改文件[/bold yellow]"))
            return
        
        table = Table(box=box.ROUNDED)
        table.add_column("#", justify="right", style="dim", width=3)
        table.add_column("文件路径", style="cyan")
        table.add_column("大小", justify="right", style="yellow")
        table.add_column("修改时间", style="dim")
        table.add_column("风险等级", style="bold")
        
        for i, file_info in enumerate(files[:limit], 1):
            risk = get_risk_level('old', file_info)
            table.add_row(
                str(i),
                file_info.path,
                format_size(file_info.size),
                format_datetime(file_info.modified_time),
                RISK_LEVELS[risk],
            )
        
        desc = get_risk_description('old')
        self.console.print(Panel(table, title="[bold yellow]📅 长期未修改文件[/bold yellow]", subtitle=desc))
        
        if len(files) > limit:
            self.console.print(f"[dim]... 还有 {len(files) - limit} 个旧文件未显示[/dim]")

    def print_temp_files(self, files: List[FileInfo], limit: int = 20):
        if not files:
            self.console.print(Panel("[green]✓ 未发现临时文件[/green]", title="[bold cyan]🗑️ 临时文件[/bold cyan]"))
            return
        
        table = Table(box=box.ROUNDED)
        table.add_column("#", justify="right", style="dim", width=3)
        table.add_column("文件路径", style="cyan")
        table.add_column("大小", justify="right", style="yellow")
        table.add_column("类型", style="dim")
        table.add_column("风险等级", style="bold")
        
        for i, file_info in enumerate(files[:limit], 1):
            risk = get_risk_level('temp', file_info)
            ext = file_info.extension if file_info.extension else "(无扩展名)"
            table.add_row(
                str(i),
                file_info.path,
                format_size(file_info.size),
                ext,
                RISK_LEVELS[risk],
            )
        
        desc = get_risk_description('temp')
        self.console.print(Panel(table, title="[bold cyan]🗑️ 临时文件[/bold cyan]", subtitle=desc))
        
        if len(files) > limit:
            self.console.print(f"[dim]... 还有 {len(files) - limit} 个临时文件未显示[/dim]")

    def print_full_report(self, result: ScanResult, limit: int = 20):
        self.print_summary(result)
        self.console.print("")
        self.print_large_files(result.large_files, limit)
        self.console.print("")
        self.print_duplicate_files(result.duplicate_files, limit // 2)
        self.console.print("")
        self.print_old_files(result.old_files, limit)
        self.console.print("")
        self.print_temp_files(result.temp_files, limit)
        
        self.console.print("")
        self.console.print(Panel(
            "[bold yellow]⚠️  注意：此为预览模式，不会删除任何文件。[/bold yellow]\n"
            "[dim]请仔细检查上述文件列表，确认无误后再考虑手动删除。[/dim]",
            title="[bold red]🛡️ 安全提示[/bold red]",
            box=box.DOUBLE,
        ))
