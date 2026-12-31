# 句柄普查：NtQuerySystemInformation(SystemExtendedHandleInformation) 直读全局句柄表
# 不需要打开目标进程 ⇒ 不受完整性级别限制（handle64.exe 只能看到自己进程的一部分）。
# 默认只统计类型索引分布，不解析类型名 —— NtQueryObject 对同步管道等句柄会永久阻塞。
param(
  [int[]]$Pid_ = @(),
  [switch]$Top,
  [switch]$Names,
  [int]$TopN = 12
)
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

    public static Entry[] Query(out int status, out int used)
    {
        int len = 1 << 22;
        IntPtr buf = Marshal.AllocHGlobal(len);
        int needed = 0;
        status = NtQuerySystemInformation(64, buf, len, out needed);
        int guard = 0;
        while (status == unchecked((int)0xC0000004) && guard++ < 12)
        {
            Marshal.FreeHGlobal(buf);
            len = needed + 65536;
            buf = Marshal.AllocHGlobal(len);
            status = NtQuerySystemInformation(64, buf, len, out needed);
        }
        used = len;
        if (status != 0) { Marshal.FreeHGlobal(buf); return new Entry[0]; }
        // 64 位头部：ULONG_PTR NumberOfHandles; ULONG_PTR Reserved;  = 16 字节
        long count = Marshal.ReadInt64(buf);
        int hdr = 16;
        int sz = Marshal.SizeOf(typeof(Entry));
        Entry[] arr = new Entry[count];
        IntPtr p = (IntPtr)((long)buf + hdr);
        for (long i = 0; i < count; i++)
        {
            arr[i] = (Entry)Marshal.PtrToStructure((IntPtr)((long)p + i * sz), typeof(Entry));
        }
        Marshal.FreeHGlobal(buf);
        return arr;
    }
}
'@
}

if (-not ('TypeNames' -as [type])) {
  Add-Type -TypeDefinition @'
using System;
using System.Runtime.InteropServices;

public static class TypeNames
{
    [StructLayout(LayoutKind.Sequential)]
    public struct UNICODE_STRING
    {
        public ushort Length;
        public ushort MaximumLength;
        public IntPtr Buffer;
    }

    [DllImport("ntdll.dll")]
    public static extern int NtQueryObject(IntPtr h, int cls, IntPtr info, int len, out int ret);

    [DllImport("kernel32.dll")]
    public static extern IntPtr GetCurrentProcess();

    [DllImport("kernel32.dll")]
    public static extern bool DuplicateHandle(IntPtr src, IntPtr h, IntPtr dst, out IntPtr outH, uint access, bool inherit, uint opts);

    [DllImport("kernel32.dll")]
    public static extern bool CloseHandle(IntPtr h);

    public static string NameOf(IntPtr handle)
    {
        IntPtr dup;
        if (!DuplicateHandle(GetCurrentProcess(), handle, GetCurrentProcess(), out dup, 0, false, 2)) return null;
        try
        {
            int len = 2048;
            IntPtr buf = Marshal.AllocHGlobal(len);
            try
            {
                int ret;
                int st = NtQueryObject(dup, 2, buf, len, out ret);  // ObjectTypeInformation
                if (st != 0) return null;
                UNICODE_STRING us = (UNICODE_STRING)Marshal.PtrToStructure(buf, typeof(UNICODE_STRING));
                if (us.Buffer == IntPtr.Zero || us.Length == 0) return null;
                return Marshal.PtrToStringUni(us.Buffer, us.Length / 2);
            }
            finally { Marshal.FreeHGlobal(buf); }
        }
        finally { CloseHandle(dup); }
    }
}
'@
}

$status = 0; $used = 0
$all = [SysHandleTable]::Query([ref]$status, [ref]$used)
if ($status -ne 0) {
  "NtQuerySystemInformation failed status=0x{0:X8}" -f $status
  exit 1
}
"全局句柄条目: $($all.Count)  (buffer $([math]::Round($used/1MB,1)) MB)"

$typeMap = @{}
if ($Names) {
  $me = $PID
  $cand = @($all | Where-Object { $_.UniqueProcessId -eq $me })
  $wantIdx = $cand | Group-Object ObjectTypeIndex | Sort-Object Count -Descending |
             Select-Object -First 5 | ForEach-Object { [int]$_.Name }
  foreach ($ti in $wantIdx) {
    $e = $cand | Where-Object { [int]$_.ObjectTypeIndex -eq $ti } | Select-Object -First 1
    if (-not $e) { continue }
    $nm = $null
    try { $nm = [TypeNames]::NameOf($e.HandleValue) } catch { }
    if ($nm) { $typeMap[$ti] = $nm }
  }
  "已解析类型名: $($typeMap.Count) 种"; $typeMap.GetEnumerator() | Sort-Object Key | ForEach-Object { "  Type#{0} = {1}" -f $_.Key, $_.Value }
}

if ($Top -or $Pid_.Count -eq 0) {
  "===== 全局: 按 PID 聚合 Top $TopN ====="
  $all | Where-Object { $_.UniqueProcessId -ne [IntPtr]::Zero } |
    Group-Object UniqueProcessId |
    Sort-Object Count -Descending |
    Select-Object -First $TopN |
    ForEach-Object {
      $p = Get-Process -Id $_.Name -ErrorAction SilentlyContinue
      $nm = if ($p) { $p.ProcessName } else { '?' }
      "{0,-8} {1,-26} {2,7}" -f $_.Name, $nm, $_.Count
    }
}

foreach ($target in $Pid_) {
  $entries = @($all | Where-Object { $_.UniqueProcessId -eq $target })
  $proc = Get-Process -Id $target -ErrorAction SilentlyContinue
  $pname = if ($proc) { $proc.ProcessName } else { '?' }
  "`n===== PID $target ($pname) - $($entries.Count) entries ====="
  $entries | Group-Object ObjectTypeIndex | Sort-Object Count -Descending |
    Select-Object -First $TopN |
    ForEach-Object {
      $ti = [int]$_.Name
      $nm = if ($typeMap.ContainsKey($ti)) { $typeMap[$ti] } else { "Type#$ti" }
      "{0,-20} {1,7}   {2:N1}%" -f $nm, $_.Count, ($_.Count / $entries.Count * 100)
    }
}
