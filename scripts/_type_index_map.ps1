# 差分法确定 Windows 对象类型索引 → 名字
# 原理：先枚举自己进程的句柄做基线，主动创建已知类型对象，再枚举一次，
#       新增句柄的 ObjectTypeIndex 就是该类型的索引。零风险（不碰别人的句柄）。
$ErrorActionPreference = 'Stop'

if (-not ('SysHandleTable' -as [type])) {
  Add-Type -TypeDefinition @'
using System;
using System.Runtime.InteropServices;
public static class SysHandleTable
{
    [StructLayout(LayoutKind.Sequential)]
    public struct Entry
    {
        public IntPtr Object;
        public IntPtr UniqueProcessId;
        public IntPtr HandleValue;
        public uint GrantedAccess;
        public ushort CreatorBackTraceIndex;
        public ushort ObjectTypeIndex;
        public uint HandleAttributes;
        public uint Reserved;
    }
    [DllImport("ntdll.dll")]
    static extern int NtQuerySystemInformation(int cls, IntPtr buf, int len, out int ret);
    public static Entry[] Query()
    {
        int len = 1 << 22;
        IntPtr buf = Marshal.AllocHGlobal(len);
        int needed = 0;
        int st = NtQuerySystemInformation(64, buf, len, out needed);
        int guard = 0;
        while (st == unchecked((int)0xC0000004) && guard++ < 12)
        {
            Marshal.FreeHGlobal(buf);
            len = needed + 65536;
            buf = Marshal.AllocHGlobal(len);
            st = NtQuerySystemInformation(64, buf, len, out needed);
        }
        if (st != 0) { Marshal.FreeHGlobal(buf); return new Entry[0]; }
        long count = Marshal.ReadInt64(buf);
        int sz = Marshal.SizeOf(typeof(Entry));
        Entry[] arr = new Entry[count];
        IntPtr p = (IntPtr)((long)buf + 16);
        for (long i = 0; i < count; i++)
            arr[i] = (Entry)Marshal.PtrToStructure((IntPtr)((long)p + i * sz), typeof(Entry));
        Marshal.FreeHGlobal(buf);
        return arr;
    }
}
'@
}

function Get-MyHandles {
  $me = $PID
  @([SysHandleTable]::Query() | Where-Object { $_.UniqueProcessId -eq $me })
}

"采集基线…"
$before = Get-MyHandles
$baseSet = @{}
foreach ($h in $before) { $baseSet[[string]$h.HandleValue] = $true }
"基线句柄数: $($before.Count)"

"创建已知类型对象…"
$kept = @()
$mk = {
  param($label, $obj)
  $kept += ,@($label, $obj)
}

$ev   = New-Object System.Threading.EventWaitHandle($false, [System.Threading.EventResetMode]::ManualReset, "probe_ev_$PID")
$mu   = New-Object System.Threading.Mutex($false, "probe_mu_$PID")
$se   = New-Object System.Threading.Semaphore(0, 10, "probe_se_$PID")
$tmpf = "$env:TEMP\probe_mmf_$PID.bin"; [System.IO.File]::WriteAllBytes($tmpf, (New-Object byte[] 4096))
$mmf  = [System.IO.MemoryMappedFiles.MemoryMappedFile]::CreateFromFile($tmpf)
$fs   = [System.IO.File]::Open($tmpf, 'Open', 'ReadWrite', 'ReadWrite')
$key  = [Microsoft.Win32.Registry]::CurrentUser.OpenSubKey('Software')
$ts   = [System.Threading.Thread]::new([System.Threading.ThreadStart]{ $x = 1 })
$ts.IsBackground = $true
$ts.Start()
$ts.Join()
$tmr  = New-Object System.Threading.Timer([System.Threading.TimerCallback]{ $y = 1 }, $null, 2000, 2000)
$proc = [System.Diagnostics.Process]::GetCurrentProcess()

Start-Sleep -Milliseconds 400
"采集创建后…"
$after = Get-MyHandles
$newOnes = @($after | Where-Object { -not $baseSet.ContainsKey([string]$_.HandleValue) })
"新增句柄数: $($newOnes.Count)"
$newOnes | Group-Object ObjectTypeIndex | Sort-Object Count -Descending |
  ForEach-Object { "  Type#{0,-4} x{1}" -f $_.Name, $_.Count }

"`n=== 逐项确认（按创建顺序，取新增里未标记的第一个匹配） ==="
# 每个对象的 typeIndex：靠“同一 typeIndex 只出现一次”的对象反推
$byType = @{}
foreach ($g in ($newOnes | Group-Object ObjectTypeIndex)) { $byType[[int]$g.Name] = $g.Count }

# 已知：Event / Mutant / Semaphore / Section / File / Key / Thread / Timer / Process 都会各至少 1 个
# 直接打印每种新增类型索引，配合下面人工判定
$byType.GetEnumerator() | Sort-Object Key | ForEach-Object { "  Type#{0} -> {1} 个" -f $_.Key, $_.Value }

"`n=== 我进程当前各类型索引的句柄数（供交叉参考） ==="
$after | Group-Object ObjectTypeIndex | Sort-Object Count -Descending | Select-Object -First 20 |
  ForEach-Object { "  Type#{0,-4} x{1}" -f $_.Name, $_.Count }

# 清理
$ev.Close(); $mu.Close(); $se.Close(); $mmf.Dispose(); $fs.Close(); $key.Close(); $tmr.Dispose()
try { $proc.Close() } catch {}
Remove-Item $tmpf -ErrorAction SilentlyContinue
"探测对象已释放"
