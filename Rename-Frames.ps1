<#
.SYNOPSIS
    将当前目录下所有 .png 文件按名称顺序重命名为连续的数字编号（如 0001.png, 0002.png...）
.DESCRIPTION
    适用于从视频中导出的帧图片，在删除若干帧后，重新整理编号以便 FFmpeg 能够按顺序读取。
.NOTES
    文件名必须不包含路径分隔符等特殊字符。脚本会先输出预览，确认无误后正式重命名。
#>

# 设置要处理的文件夹路径（默认当前目录，可修改）
$targetDir = "."
if ($args.Count -gt 0) { $targetDir = $args[0] }

# 进入目标文件夹
Push-Location $targetDir -ErrorAction Stop

Write-Host "正在处理目录: $(Get-Location)" -ForegroundColor Cyan

# 获取所有 .png 文件，按名称排序（自然顺序）
$files = Get-ChildItem -Filter "*.png" | Sort-Object Name

if ($files.Count -eq 0) {
    Write-Host "未找到任何 .png 文件，请确认目录正确。" -ForegroundColor Red
    Pop-Location
    exit 1
}

Write-Host "找到 $($files.Count) 个 PNG 文件。" -ForegroundColor Green

# 预览重命名计划
Write-Host "`n预览重命名（前10条）：" -ForegroundColor Yellow
$preview = $files | Select-Object -First 10 | ForEach-Object -Begin { $i = 1 } -Process {
    $newName = "{0:D4}.png" -f $i
    [PSCustomObject]@{ 原文件名 = $_.Name; 新文件名 = $newName }
    $i++
}
$preview | Format-Table -AutoSize

if ($files.Count -gt 10) {
    Write-Host "... 还有 $($files.Count - 10) 个文件未显示" -ForegroundColor DarkYellow
}

# 要求用户确认
$confirm = Read-Host "`n是否确认执行重命名？(y/n)"
if ($confirm -ne 'y') {
    Write-Host "操作已取消。" -ForegroundColor Red
    Pop-Location
    exit 0
}

# 执行重命名
$i = 1
$errors = @()
foreach ($file in $files) {
    $newName = "{0:D4}.png" -f $i
    try {
        Rename-Item -Path $file.FullName -NewName $newName -ErrorAction Stop
        Write-Host "重命名: $($file.Name) -> $newName" -ForegroundColor Gray
    } catch {
        $errors += "重命名 $($file.Name) 失败: $_"
        Write-Host "重命名 $($file.Name) 失败" -ForegroundColor Red
    }
    $i++
}

Pop-Location

if ($errors.Count -eq 0) {
    Write-Host "`n✓ 全部重命名成功！共 $($files.Count) 个文件。" -ForegroundColor Green
} else {
    Write-Host "`n✗ 发生以下错误：" -ForegroundColor Red
    $errors | ForEach-Object { Write-Host $_ }
}