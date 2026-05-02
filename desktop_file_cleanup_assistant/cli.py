import os
import click
from rich.console import Console
from rich.panel import Panel

from src.scanner import Scanner, format_size
from src.reporter import Reporter


console = Console()


def parse_size(size_str: str) -> int:
    size_str = size_str.strip().upper()
    units = {'B': 1, 'KB': 1024, 'MB': 1024 * 1024, 'GB': 1024 * 1024 * 1024}
    
    for unit in ['GB', 'MB', 'KB', 'B']:
        if size_str.endswith(unit):
            try:
                value = float(size_str[:-len(unit)])
                return int(value * units[unit])
            except ValueError:
                pass
    
    try:
        return int(size_str)
    except ValueError:
        raise click.BadParameter(f"无法解析大小: {size_str}")


@click.group()
@click.version_option(version="1.0.0")
def cli():
    """桌面文件清理助手 - 扫描并分析磁盘空间使用情况"""
    pass


@cli.command()
@click.argument('directory', type=click.Path(exists=True, file_okay=False, dir_okay=True))
@click.option('--large-threshold', '-l', default='100MB', 
              help='大文件阈值 (如: 100MB, 1GB)')
@click.option('--old-days', '-o', default=365, type=int,
              help='长期未修改文件的天数阈值 (默认: 365天)')
@click.option('--limit', '-n', default=20, type=int,
              help='每个类别显示的文件数量限制 (默认: 20)')
@click.option('--category', '-c', type=click.Choice(['all', 'large', 'duplicate', 'old', 'temp', 'summary']), 
              default='all', help='指定要显示的报告类别')
def scan(directory, large_threshold, old_days, limit, category):
    """扫描指定目录并生成清理报告
    
    DIRECTORY: 要扫描的目录路径
    """
    try:
        large_threshold_bytes = parse_size(large_threshold)
    except click.BadParameter as e:
        console.print(f"[red]错误: {e}[/red]")
        return
    
    directory = os.path.abspath(directory)
    
    console.print(Panel(
        f"[bold]开始扫描目录:[/bold] [cyan]{directory}[/cyan]\n"
        f"[bold]大文件阈值:[/bold] {format_size(large_threshold_bytes)}\n"
        f"[bold]旧文件阈值:[/bold] {old_days} 天",
        title="[bold blue]🔍 文件清理助手[/bold blue]",
        expand=False,
    ))
    
    scanner = Scanner(
        large_file_threshold=large_threshold_bytes,
        old_file_days=old_days,
    )
    
    with console.status("[bold green]正在扫描文件...[/bold green]"):
        result = scanner.scan_directory(directory)
    
    console.print("")
    reporter = Reporter()
    
    if category == 'all':
        reporter.print_full_report(result, limit)
    elif category == 'summary':
        reporter.print_summary(result)
    elif category == 'large':
        reporter.print_large_files(result.large_files, limit)
    elif category == 'duplicate':
        reporter.print_duplicate_files(result.duplicate_files, limit)
    elif category == 'old':
        reporter.print_old_files(result.old_files, limit)
    elif category == 'temp':
        reporter.print_temp_files(result.temp_files, limit)


@cli.command()
@click.argument('output_dir', type=click.Path(file_okay=False, dir_okay=True))
@click.option('--large-count', default=3, type=int, help='生成的大文件数量 (默认: 3)')
@click.option('--large-size', default='50MB', help='每个大文件的大小 (默认: 50MB)')
@click.option('--duplicate-groups', default=2, type=int, help='重复文件组数 (默认: 2)')
@click.option('--duplicate-per-group', default=3, type=int, help='每组重复文件数量 (默认: 3)')
@click.option('--old-files', default=5, type=int, help='旧文件数量 (默认: 5)')
@click.option('--old-days', default=400, type=int, help='旧文件修改时间的天数 (默认: 400天)')
@click.option('--temp-files', default=4, type=int, help='临时文件数量 (默认: 4)')
def generate_test_data(output_dir, large_count, large_size, duplicate_groups, 
                        duplicate_per_group, old_files, old_days, temp_files):
    """生成测试目录，包含各种类型的测试文件
    
    OUTPUT_DIR: 测试文件输出目录
    """
    from pathlib import Path
    import random
    import string
    from datetime import datetime, timedelta
    import tempfile
    
    try:
        large_size_bytes = parse_size(large_size)
    except click.BadParameter as e:
        console.print(f"[red]错误: {e}[/red]")
        return
    
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)
    
    console.print(Panel(
        f"[bold]测试数据输出目录:[/bold] [cyan]{output_path.absolute()}[/cyan]\n"
        f"[bold]大文件:[/bold] {large_count} 个 x {large_size}\n"
        f"[bold]重复文件:[/bold] {duplicate_groups} 组 x {duplicate_per_group} 个\n"
        f"[bold]旧文件:[/bold] {old_files} 个 (修改时间: {old_days} 天前)\n"
        f"[bold]临时文件:[/bold] {temp_files} 个",
        title="[bold green]🧪 测试数据生成器[/bold green]",
        expand=False,
    ))
    
    def generate_random_content(size: int) -> bytes:
        chunks = []
        remaining = size
        while remaining > 0:
            chunk_size = min(remaining, 1024 * 1024)
            chunk = os.urandom(chunk_size)
            chunks.append(chunk)
            remaining -= chunk_size
        return b''.join(chunks)
    
    def set_file_modification_time(file_path: Path, days_ago: int):
        target_time = datetime.now() - timedelta(days=days_ago)
        timestamp = target_time.timestamp()
        os.utime(file_path, (timestamp, timestamp))
    
    console.print("\n[bold]📁 生成大文件...[/bold]")
    large_dir = output_path / "large_files"
    large_dir.mkdir(exist_ok=True)
    
    for i in range(large_count):
        file_path = large_dir / f"large_file_{i+1}.bin"
        console.print(f"  正在生成: {file_path.name} ({format_size(large_size_bytes)})")
        content = generate_random_content(large_size_bytes)
        file_path.write_bytes(content)
    
    console.print("\n[bold]🔄 生成重复文件...[/bold]")
    duplicate_dir = output_path / "duplicate_files"
    duplicate_dir.mkdir(exist_ok=True)
    
    for group in range(duplicate_groups):
        group_dir = duplicate_dir / f"group_{group+1}"
        group_dir.mkdir(exist_ok=True)
        
        original_content = generate_random_content(random.randint(1024 * 10, 1024 * 100))
        
        for copy in range(duplicate_per_group):
            file_path = group_dir / f"file_copy_{copy+1}.txt"
            console.print(f"  正在生成: {file_path.parent.name}/{file_path.name}")
            file_path.write_bytes(original_content)
    
    console.print("\n[bold]📅 生成旧文件...[/bold]")
    old_dir = output_path / "old_files"
    old_dir.mkdir(exist_ok=True)
    
    for i in range(old_files):
        file_path = old_dir / f"old_document_{i+1}.txt"
        content = f"这是一个旧文件 #{i+1}\n创建用于测试旧文件扫描功能。\n"
        content += ''.join(random.choices(string.ascii_letters + string.digits, k=500))
        
        console.print(f"  正在生成: {file_path.name} (修改时间: {old_days} 天前)")
        file_path.write_text(content, encoding='utf-8')
        set_file_modification_time(file_path, old_days)
    
    console.print("\n[bold]🗑️ 生成临时文件...[/bold]")
    temp_dir = output_path / "temp_files"
    temp_dir.mkdir(exist_ok=True)
    
    temp_extensions = ['.tmp', '.temp', '.log', '.bak', '.cache']
    for i in range(temp_files):
        ext = temp_extensions[i % len(temp_extensions)]
        file_path = temp_dir / f"temp_file_{i+1}{ext}"
        content = f"这是一个临时文件 #{i+1} ({ext})\n"
        content += ''.join(random.choices(string.ascii_letters + string.digits, k=200))
        
        console.print(f"  正在生成: {file_path.name}")
        file_path.write_text(content, encoding='utf-8')
    
    console.print("\n[bold green]✅ 测试数据生成完成！[/bold green]")
    console.print(f"\n测试目录: [cyan]{output_path.absolute()}[/cyan]")
    console.print("\n可以使用以下命令扫描测试目录:")
    console.print(f"  [dim]python cli.py scan [/dim][cyan]{output_path.absolute()}[/cyan]")


if __name__ == '__main__':
    cli()
