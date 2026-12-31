#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""给 set_clipboard_image 的 PowerShell 片段加「剪贴板被占用时重试」。

现象（2026-11-18 实测 logs/bridge.err.log）：
    could not put image on the clipboard: 使用"1"个参数调用"SetFileDropList"时发生异常:
    "所请求的剪贴板操作失败。"
微信/WeFlow/别的进程瞬时握着剪贴板时 OleSetClipboard 会失败一次，原来一次就放弃，
表现为「文字都到了，mp3 文件永远发不出去」。
"""
import io
import os
import shutil
import time

PATH = os.path.join("scripts", "wxui.py")

OLD = '''    if animated:
        ps = ("Add-Type -AssemblyName System.Windows.Forms; "
              "$files = New-Object System.Collections.Specialized.StringCollection; "
              "[void]$files.Add($env:WXUI_CLIP_PATH); "
              "[System.Windows.Forms.Clipboard]::SetFileDropList($files)")
    else:
        ps = ("Add-Type -AssemblyName System.Windows.Forms,System.Drawing; "
              "$img=[System.Drawing.Image]::FromFile($env:WXUI_CLIP_PATH); "
              "[System.Windows.Forms.Clipboard]::SetImage($img); $img.Dispose()")
'''

NEW = '''    # 2026-11-18：剪贴板被别的进程（WeFlow / 上一次粘贴 / 系统历史）瞬时占用时，
    # SetFileDropList / SetImage 会抛 "所请求的剪贴板操作失败"(CLIPBRD_E_CANT_OPEN)。
    # 原来一次失败就放弃 → 文字都到了、mp3 永远发不出去。这里在同一个 PowerShell 里
    # 重试 15 次 × 200ms，仍失败才向上报错。
    _retry = ("$ok=$false; for($i=0; $i -lt 15 -and -not $ok; $i++){ try { %s; $ok=$true } "
              "catch { Start-Sleep -Milliseconds 200 } }; if(-not $ok){ throw 'clipboard busy (15 tries)' }")
    if animated:
        ps = ("Add-Type -AssemblyName System.Windows.Forms; "
              "$files = New-Object System.Collections.Specialized.StringCollection; "
              "[void]$files.Add($env:WXUI_CLIP_PATH); " +
              (_retry % "[System.Windows.Forms.Clipboard]::SetFileDropList($files)"))
    else:
        ps = ("Add-Type -AssemblyName System.Windows.Forms,System.Drawing; "
              "$img=[System.Drawing.Image]::FromFile($env:WXUI_CLIP_PATH); " +
              (_retry % "[System.Windows.Forms.Clipboard]::SetImage($img)") +
              "; $img.Dispose()")
'''

def main():
    with io.open(PATH, encoding="utf-8") as fh:
        src = fh.read()
    if OLD not in src:
        raise SystemExit("anchor not found — 代码已变，先重新看 set_clipboard_image")
    if "_retry = " in src:
        raise SystemExit("already patched")
    stamp = time.strftime("%Y%m%d-%H%M%S")
    shutil.copy2(PATH, PATH + ".bak-clipretry-" + stamp)
    src = src.replace(OLD, NEW, 1)
    with io.open(PATH, "w", encoding="utf-8", newline="") as fh:
        fh.write(src)
    print("patched", PATH, "backup .bak-clipretry-" + stamp)


if __name__ == "__main__":
    main()
