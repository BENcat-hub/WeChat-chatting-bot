@echo off
chcp 65001 >nul
title 修复微信/桌面目录完整性（需要管理员）
rem 2026-11-17：桌面「翻唱A-B试听」和 %APPDATA%\Tencent\xwechat 被标成 High 完整性，
rem 普通权限进程（包括点歌后端、bridge 的 wxui 自动化、以及我们自己起的 Weixin.exe）一碰就
rem 报「拒绝访问 (0x5)」。这个脚本把两处降回 Medium，然后顺手把微信拉起来。

net session >nul 2>&1
if errorlevel 1 (
    echo 需要管理员权限，正在提权……
    powershell -NoProfile -Command "Start-Process -FilePath '%~f0' -Verb RunAs"
    exit /b
)

echo [1/3] 桌面翻唱目录 → Medium
icacls "%USERPROFILE%\Desktop\翻唱A-B试听" /setintegritylevel (OI)(CI)M

echo [2/3] 微信数据目录 → Medium
icacls "%APPDATA%\Tencent\xwechat" /setintegritylevel (OI)(CI)M
icacls "%APPDATA%\Tencent\xwechat\crashinfo" /setintegritylevel (OI)(CI)M

echo [3/3] 启动微信
if exist "%ProgramFiles%\Tencent\Weixin\Weixin.exe" (
    start "" "%ProgramFiles%\Tencent\Weixin\Weixin.exe"
) else (
    echo 没找到 Weixin.exe，请手动打开微信
)

echo.
echo 完成。微信起来后，bridge 的重发队列会自动把积压的消息补发出去。
pause
