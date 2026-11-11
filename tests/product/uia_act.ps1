param(
  [int]$TargetPid,
  [string]$Mode,          # dump | focus | invoke | cancel-dialog
  [string]$Name = '',
  [string]$OutFile = ''
)
Add-Type -AssemblyName UIAutomationClient
Add-Type -AssemblyName UIAutomationTypes
$root = [System.Windows.Automation.AutomationElement]::RootElement
if (($Mode -eq 'dialog-open' -or $Mode -eq 'dialog-type') -and $TargetPid -le 0) {
  # dialog-open/dialog-type的pid按reader标题解析（须在顶层门之前——ui_pid同路径）
  $wins0 = $root.FindAll([System.Windows.Automation.TreeScope]::Children, [System.Windows.Automation.Condition]::TrueCondition)
  foreach ($w0 in $wins0) {
    $n0 = $w0.Current.Name
    if ($n0 -like '*图书阅读器*' -or $n0 -like '*Book Reader*') {
      $TargetPid = $w0.Current.ProcessId
      break
    }
  }
}
if ($TargetPid -gt 0) {
  $cond = New-Object System.Windows.Automation.PropertyCondition([System.Windows.Automation.AutomationElement]::ProcessIdProperty, $TargetPid)
  $win = $root.FindFirst([System.Windows.Automation.TreeScope]::Children, $cond)
  if (-not $win) { Write-Output "NO WINDOW for pid $TargetPid"; exit 1 }
} else {
  # TargetPid=0：按Name匹配根子窗标题（gate早期还原——闭包pid解析未就绪场景）
  $win = $null
  $wins = $root.FindAll([System.Windows.Automation.TreeScope]::Children, [System.Windows.Automation.Condition]::TrueCondition)
  foreach ($w in $wins) { if ($w.Current.Name -like "*$Name*") { $win = $w; break } }
  if (-not $win) { Write-Output "NO WINDOW for title $Name"; exit 1 }
}

if ($Mode -eq 'dump') {
  $all = $win.FindAll([System.Windows.Automation.TreeScope]::Descendants, [System.Windows.Automation.Condition]::TrueCondition)
  $lines = @("WINDOW: $($win.Current.Name) COUNT: $($all.Count)")
  $i = 0
  foreach ($el in $all) {
    $c = $el.Current
    $lines += ('{0} {1} Name="{2}" Enabled={3}' -f $i, $c.ControlType.ProgrammaticName, ($c.Name -replace "`n", '\n'), $c.IsEnabled)
    $i++
    if ($i -ge 300) { $lines += '...TRUNCATED'; break }
  }
  if ($OutFile) { Set-Content -Path $OutFile -Value $lines -Encoding UTF8 }
  $lines | Select-Object -First 4
  exit 0
}

if ($Mode -eq 'cancel-dialog') {
  # Find the OS Open dialog (class #32770) owned by this process and click its Cancel button via Win32 (BM_CLICK)
  Add-Type @'
using System;
using System.Text;
using System.Runtime.InteropServices;
public class DlgClick {
  public delegate bool EnumWindowsProc(IntPtr hWnd, IntPtr lp);
  [DllImport("user32.dll")] public static extern bool EnumWindows(EnumWindowsProc cb, IntPtr lp);
  [DllImport("user32.dll")] public static extern int GetClassName(IntPtr hWnd, StringBuilder sb, int max);
  [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr hWnd, out uint pid);
  [DllImport("user32.dll")] public static extern bool IsWindowVisible(IntPtr hWnd);
  [DllImport("user32.dll")] public static extern IntPtr SendMessage(IntPtr hWnd, uint msg, IntPtr wp, IntPtr lp);
  [DllImport("user32.dll", CharSet=CharSet.Auto)] public static extern IntPtr FindWindowEx(IntPtr parent, IntPtr after, string cls, string title);
  [DllImport("user32.dll", CharSet=CharSet.Auto)] public static extern int GetWindowText(IntPtr hWnd, StringBuilder sb, int max);
}
'@
  $dlg = [IntPtr]::Zero
  $cb = [DlgClick+EnumWindowsProc]{
    param($h, $l)
    $p = 0
    [DlgClick]::GetWindowThreadProcessId($h, [ref]$p) | Out-Null
    if ([int]$p -eq $TargetPid -and [DlgClick]::IsWindowVisible($h)) {
      $sb = New-Object System.Text.StringBuilder 64
      [DlgClick]::GetClassName($h, $sb, 64) | Out-Null
      if ($sb.ToString() -eq '#32770') { $script:dlg = $h; return $false }
    }
    return $true
  }
  [DlgClick]::EnumWindows($cb, [IntPtr]::Zero) | Out-Null
  if ($dlg -eq [IntPtr]::Zero) { Write-Output 'NO DIALOG'; exit 2 }
  $cancel = [DlgClick]::FindWindowEx($dlg, [IntPtr]::Zero, 'Button', 'Cancel')
  if ($cancel -eq [IntPtr]::Zero) { $cancel = [DlgClick]::FindWindowEx($dlg, [IntPtr]::Zero, 'Button', '取消') }
  if ($cancel -eq [IntPtr]::Zero) { Write-Output 'NO CANCEL BUTTON'; exit 3 }
  [DlgClick]::SendMessage($cancel, 0x00F5, [IntPtr]::Zero, [IntPtr]::Zero) | Out-Null  # BM_CLICK
  Start-Sleep -Milliseconds 900
  Write-Output 'CANCEL CLICKED'
  exit 0
}

if ($Mode -eq 'dialog-type') {
  # round50终版：检测=Win32 EnumWindows（run89定谳：IFileDialog在场时UIA根
  # 子窗扫描不可见而Win32可见——picker-cancel腿BM_CLICK 3/3同款）；前台化=
  # AttachThreadInput经典绕前台锁（SetForegroundWindow后台拒绝、UIA SetFocus
  # 对该DirectUI对话框不可达）；输入=SendInput Unicode引号多路径+Enter。
  Add-Type @'
using System;
using System.Text;
using System.Runtime.InteropServices;
public class DlgType2 {
  public delegate bool EnumWindowsProc(IntPtr hWnd, IntPtr lp);
  [DllImport("user32.dll")] public static extern bool EnumWindows(EnumWindowsProc cb, IntPtr lp);
  [DllImport("user32.dll")] public static extern int GetClassName(IntPtr hWnd, StringBuilder sb, int max);
  [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr hWnd, out uint pid);
  [DllImport("user32.dll")] public static extern bool IsWindowVisible(IntPtr hWnd);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern bool SetFocus(IntPtr h);
  [DllImport("user32.dll")] public static extern uint GetCurrentThreadId();
  [DllImport("user32.dll")] public static extern bool AttachThreadInput(uint a, uint b, bool attach);
  [DllImport("user32.dll")]
  public static extern uint SendInput(uint n, INPUT[] inputs, int size);
  [StructLayout(LayoutKind.Sequential)]
  public struct INPUT { public uint type; public KEYBDINPUT ki; public long pad1; public long pad2; }
  [StructLayout(LayoutKind.Sequential)]
  public struct KEYBDINPUT { public ushort wVk; public ushort wScan; public uint dwFlags; public uint time; public IntPtr dwExtraInfo; }
  public const uint KEYEVENTF_UNICODE = 0x0004;
  public const uint KEYEVENTF_KEYUP = 0x0002;
  public static void TypeChar(char c) {
    var down = new INPUT(); down.type = 1; down.ki.wScan = c; down.ki.dwFlags = KEYEVENTF_UNICODE;
    var up = new INPUT(); up.type = 1; up.ki.wScan = c; up.ki.dwFlags = KEYEVENTF_UNICODE | KEYEVENTF_KEYUP;
    INPUT[] arr = { down, up };
    SendInput(2, arr, System.Runtime.InteropServices.Marshal.SizeOf(typeof(INPUT)));
  }
  public static void Key(ushort vk) {
    var down = new INPUT(); down.type = 1; down.ki.wVk = vk;
    var up = new INPUT(); up.type = 1; up.ki.wVk = vk; up.ki.dwFlags = KEYEVENTF_KEYUP;
    INPUT[] arr = { down, up };
    SendInput(2, arr, System.Runtime.InteropServices.Marshal.SizeOf(typeof(INPUT)));
  }
}
'@
  if ($TargetPid -le 0) {
    $rootT = [System.Windows.Automation.AutomationElement]::RootElement
    $winsT = $rootT.FindAll([System.Windows.Automation.TreeScope]::Children, [System.Windows.Automation.Condition]::TrueCondition)
    foreach ($wT in $winsT) {
      $nT = $wT.Current.Name
      if ($nT -like '*图书阅读器*' -or $nT -like '*Book Reader*') { $TargetPid = $wT.Current.ProcessId; break }
    }
  }
  $deadlineT = (Get-Date).AddSeconds(45)
  $dlgT = [IntPtr]::Zero
  while (($dlgT -eq [IntPtr]::Zero) -and ((Get-Date) -lt $deadlineT)) {
    $cbT = [DlgType2+EnumWindowsProc]{
      param($h, $l)
      $p = 0
      [DlgType2]::GetWindowThreadProcessId($h, [ref]$p) | Out-Null
      if ([int]$p -eq $TargetPid -and [DlgType2]::IsWindowVisible($h)) {
        $sb = New-Object System.Text.StringBuilder 64
        [DlgType2]::GetClassName($h, $sb, 64) | Out-Null
        if ($sb.ToString() -eq '#32770') { $script:dlgT = $h; return $false }
      }
      return $true
    }
    [DlgType2]::EnumWindows($cbT, [IntPtr]::Zero) | Out-Null
    if ($dlgT -eq [IntPtr]::Zero) { Start-Sleep -Milliseconds 500 }
  }
  if ($dlgT -eq [IntPtr]::Zero) { Write-Output 'NO DIALOG'; exit 2 }
  if ($env:PICKER_UIA_DUMP) {
    # 诊断转储（round51：文件名框定位——对话框全后代aid/ct/cls/name/VP）
    Add-Type -AssemblyName UIAutomationClient
    $dlgElD = [System.Windows.Automation.AutomationElement]::FromHandle($dlgT)
    if ($dlgElD -ne $null) {
      $kidsX = $dlgElD.FindAll([System.Windows.Automation.TreeScope]::Descendants, [System.Windows.Automation.Condition]::TrueCondition)
      $lines = New-Object System.Collections.Generic.List[string]
      $lines.Add('DESC=' + $kidsX.Count) | Out-Null
      foreach ($kX in $kidsX) {
        $cX = $kX.Current
        $hVP = $false
        try { [void]$kX.GetCurrentPattern([System.Windows.Automation.ValuePattern]::Pattern); $hVP = $true } catch {}
        $nmX = $cX.Name; if ($nmX.Length -gt 30) { $nmX = $nmX.Substring(0,30) }
        $lines.Add('ct=' + $cX.ControlType.ProgrammaticName + ' aid=[' + $cX.AutomationId + '] cls=' + $cX.ClassName + ' name=' + $nmX + ' VP=' + $hVP) | Out-Null
      }
      Set-Content -Path $env:PICKER_UIA_DUMP -Value $lines -Encoding UTF8
    }
  }
  # 前台化：AttachThreadInput绕前台锁
  $tidDlg = 0
  [DlgType2]::GetWindowThreadProcessId($dlgT, [ref]$tidDlg) | Out-Null
  $tidMine = [DlgType2]::GetCurrentThreadId()
  [DlgType2]::AttachThreadInput($tidMine, [uint32]$tidDlg, $true) | Out-Null
  [DlgType2]::SetForegroundWindow($dlgT) | Out-Null
  [DlgType2]::SetFocus($dlgT) | Out-Null
  [DlgType2]::AttachThreadInput($tidMine, [uint32]$tidDlg, $false) | Out-Null
  Start-Sleep -Milliseconds 600
  foreach ($ch in $Name.ToCharArray()) { [DlgType2]::TypeChar($ch) }
  Start-Sleep -Milliseconds 400
  [DlgType2]::Key(0x0D)  # VK_RETURN
  Start-Sleep -Milliseconds 1200
  Write-Output 'TYPED+ENTER'
  exit 0
}

if ($Mode -eq 'dialog-open') {
  # round48：OS打开对话框文件选择自动化——pid的#32770→ComboBox内文件名
  # Edit（run80教训：对话框搜索框也是Edit且Z序靠前，误设致Open空跑+宿主
  # 窗口消失）→WM_SETTEXT→WM_GETTEXT回读校验→打开按钮BM_CLICK→对话框
  # 在场复查（仍开=输入被拒，如实输出DIAG）。TargetPid=0时按reader标题
  # 解析窗口pid（ui_pid同路径：图书阅读器/Book Reader）。
  if ($TargetPid -le 0) {
    $root2 = [System.Windows.Automation.AutomationElement]::RootElement
    $wins2 = $root2.FindAll([System.Windows.Automation.TreeScope]::Children, [System.Windows.Automation.Condition]::TrueCondition)
    foreach ($w2 in $wins2) {
      $n2 = $w2.Current.Name
      if ($n2 -like '*图书阅读器*' -or $n2 -like '*Book Reader*') {
        $TargetPid = $w2.Current.ProcessId
        break
      }
    }
    if ($TargetPid -le 0) { Write-Output 'NO READER WINDOW'; exit 1 }
  }
  Add-Type @'
using System;
using System.Text;
using System.Runtime.InteropServices;
public class DlgOpen {
  public delegate bool EnumWindowsProc(IntPtr hWnd, IntPtr lp);
  [DllImport("user32.dll")] public static extern bool EnumWindows(EnumWindowsProc cb, IntPtr lp);
  [DllImport("user32.dll")] public static extern bool EnumChildWindows(IntPtr h, EnumWindowsProc cb, IntPtr lp);
  [DllImport("user32.dll")] public static extern IntPtr GetParent(IntPtr h);
  [DllImport("user32.dll")] public static extern int GetClassName(IntPtr hWnd, StringBuilder sb, int max);
  [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr hWnd, out uint pid);
  [DllImport("user32.dll")] public static extern bool IsWindowVisible(IntPtr hWnd);
  [DllImport("user32.dll")] public static extern IntPtr SendMessage(IntPtr hWnd, uint msg, IntPtr wp, IntPtr lp);
  [DllImport("user32.dll", CharSet=CharSet.Auto)] public static extern IntPtr SendMessageString(IntPtr hWnd, uint msg, IntPtr wp, string lp);
  [DllImport("user32.dll", CharSet=CharSet.Auto)] public static extern int GetWindowText(IntPtr hWnd, StringBuilder sb, int max);
}
'@
  $deadline = (Get-Date).AddSeconds(20)
  $dlg = [IntPtr]::Zero
  while (($dlg -eq [IntPtr]::Zero) -and ((Get-Date) -lt $deadline)) {
    $cb2 = [DlgOpen+EnumWindowsProc]{
      param($h, $l)
      $p = 0
      [DlgOpen]::GetWindowThreadProcessId($h, [ref]$p) | Out-Null
      if ([int]$p -eq $TargetPid -and [DlgOpen]::IsWindowVisible($h)) {
        $sb = New-Object System.Text.StringBuilder 64
        [DlgOpen]::GetClassName($h, $sb, 64) | Out-Null
        if ($sb.ToString() -eq '#32770') { $script:dlg = $h; return $false }
      }
      return $true
    }
    [DlgOpen]::EnumWindows($cb2, [IntPtr]::Zero) | Out-Null
    if ($dlg -eq [IntPtr]::Zero) { Start-Sleep -Milliseconds 400 }
  }
  if ($dlg -eq [IntPtr]::Zero) { Write-Output 'NO DIALOG'; exit 2 }
  # 候选Edit收集（ComboBox子优先；run81教训：对话框内多个ComboBox/Edit，
  # 首个未必是文件名框——逐一试设+回读匹配为准）
  $cands = New-Object System.Collections.Generic.List[IntPtr]
  $diag = New-Object System.Collections.Generic.List[string]
  $ecb = [DlgOpen+EnumWindowsProc]{
    param($h, $l)
    $p = 0
    [DlgOpen]::GetWindowThreadProcessId($h, [ref]$p) | Out-Null
    if ([int]$p -eq $TargetPid -and [DlgOpen]::IsWindowVisible($h)) {
      $sb = New-Object System.Text.StringBuilder 64
      [DlgOpen]::GetClassName($h, $sb, 64) | Out-Null
      $cls = $sb.ToString()
      $pt = [DlgOpen]::GetParent($h)
      $sbp = New-Object System.Text.StringBuilder 64
      if ($pt -ne [IntPtr]::Zero) { [DlgOpen]::GetClassName($pt, $sbp, 64) | Out-Null }
      $sbT = New-Object System.Text.StringBuilder 256
      [DlgOpen]::GetWindowText($h, $sbT, 256) | Out-Null
      $diag.Add(('{0}|parent={1}|text={2}' -f $cls, $sbp.ToString(),
                 $sbT.ToString().Substring(0, [Math]::Min(40, $sbT.Length)))) | Out-Null
      if ($cls -eq 'Edit') {
        if ($sbp.ToString() -eq 'ComboBox') { $cands.Insert(0, $h) }
        else { $cands.Add($h) }
      }
    }
    return $true
  }
  [DlgOpen]::EnumChildWindows($dlg, $ecb, [IntPtr]::Zero) | Out-Null
  if ($cands.Count -eq 0) {
    Write-Output ('NO FILENAME EDIT DIAG=' + (($diag | Select-Object -First 10) -join ';'))
    exit 3
  }
  $edit = [IntPtr]::Zero
  foreach ($cand in $cands) {
    [DlgOpen]::SendMessageString($cand, 0x000C, [IntPtr]::Zero, $Name) | Out-Null  # WM_SETTEXT
    Start-Sleep -Milliseconds 400
    $sbR = New-Object System.Text.StringBuilder 1024
    [DlgOpen]::SendMessage($cand, 0x000D, 1024, $sbR) | Out-Null  # WM_GETTEXT
    $rb = $sbR.ToString()
    if ($rb -eq $Name) { $edit = $cand; break }
    $diag.Add(('setfail|readback=' + $rb.Substring(0, [Math]::Min(40, $rb.Length)))) | Out-Null
  }
  if ($edit -eq [IntPtr]::Zero) {
    Write-Output ('SETTEXT ALL-FAILED DIAG=' + (($diag | Select-Object -Last 6) -join ';'))
    exit 5
  }
  $openBtn = [IntPtr]::Zero
  $bcb = [DlgOpen+EnumWindowsProc]{
    param($h, $l)
    $p = 0
    [DlgOpen]::GetWindowThreadProcessId($h, [ref]$p) | Out-Null
    if ([int]$p -eq $TargetPid -and [DlgOpen]::IsWindowVisible($h)) {
      $sb = New-Object System.Text.StringBuilder 64
      [DlgOpen]::GetWindowText($h, $sb, 64) | Out-Null
      $t = $sb.ToString()
      if (($t -like '*打开*') -or ($t -like '*Open*')) {
        $sb2 = New-Object System.Text.StringBuilder 64
        [DlgOpen]::GetClassName($h, $sb2, 64) | Out-Null
        if ($sb2.ToString() -eq 'Button') { $script:openBtn = $h; return $false }
      }
    }
    return $true
  }
  [DlgOpen]::EnumChildWindows($dlg, $bcb, [IntPtr]::Zero) | Out-Null
  if ($openBtn -eq [IntPtr]::Zero) { Write-Output 'NO OPEN BUTTON'; exit 4 }
  [DlgOpen]::SendMessage($openBtn, 0x00F5, [IntPtr]::Zero, [IntPtr]::Zero) | Out-Null  # BM_CLICK
  Start-Sleep -Milliseconds 1500
  $still = [IntPtr]::Zero
  $scb = [DlgOpen+EnumWindowsProc]{
    param($h, $l)
    $p = 0
    [DlgOpen]::GetWindowThreadProcessId($h, [ref]$p) | Out-Null
    if ([int]$p -eq $TargetPid -and $h -eq $script:dlg -and [DlgOpen]::IsWindowVisible($h)) {
      $script:still = $h; return $false
    }
    return $true
  }
  [DlgOpen]::EnumWindows($scb, [IntPtr]::Zero) | Out-Null
  if ($still -ne [IntPtr]::Zero) {
    Write-Output 'OPEN CLICKED BUT DIALOG STILL OPEN (input rejected?)'
    exit 6
  }
  Write-Output 'OPEN CLICKED'
  exit 0
}

$needsEl = @('click', 'sendclick', 'invoke', 'focus', 'rect', 'dump').Contains($Mode)
$el = $null
if ($needsEl) {
  # move/focusinfo/key/restore等模式无需目标元素——仅这些模式解析元素
  # （run59教训：move的Name=几何串，元素解析ELEMENT NOT FOUND会先行退出）
  $elCond = New-Object System.Windows.Automation.PropertyCondition([System.Windows.Automation.AutomationElement]::NameProperty, $Name)
  $el = $win.FindFirst([System.Windows.Automation.TreeScope]::Descendants, $elCond)
  if (-not $el) {
    $all = $win.FindAll([System.Windows.Automation.TreeScope]::Descendants, [System.Windows.Automation.Condition]::TrueCondition)
    foreach ($cand in $all) { if ($cand.Current.Name -like "*$Name*") { $el = $cand; break } }
  }
}
if ($needsEl -and -not $el) { Write-Output "ELEMENT NOT FOUND: $Name"; exit 2 }
if ($needsEl) {
  $c = $el.Current
  Write-Output ("TARGET: {0} Name='{1}' Enabled={2} HasKeyboardFocus={3}" -f $c.ControlType.ProgrammaticName, ($c.Name -replace "`n", '\n'), $c.IsEnabled, $c.HasKeyboardFocus)
}

if ($Mode -eq 'focus') {
  $el.SetFocus()
  Start-Sleep -Milliseconds 600
  Write-Output ("AFTER FOCUS HasKeyboardFocus={0}" -f $c.HasKeyboardFocus)
  exit 0
}

Add-Type @'
using System;
using System.Runtime.InteropServices;
public class Win32Input {
  [DllImport("user32.dll")] public static extern bool SetCursorPos(int x, int y);
  [DllImport("user32.dll")] public static extern void mouse_event(uint dwFlags, uint dx, uint dy, uint dwData, UIntPtr dwExtraInfo);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int cmd);
  [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
  [DllImport("user32.dll")] public static extern bool IsIconic(IntPtr h);
  [DllImport("user32.dll")] public static extern IntPtr SendMessage(IntPtr h, uint m, IntPtr w, IntPtr l);
  [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out RECT r);
  [StructLayout(LayoutKind.Sequential)] public struct RECT { public int L; public int T; public int R; public int B; }
}
'@

if ($Mode -eq 'move') {
  # 窗口几何：MoveWindow到-name编码的x,y,w,h（"x,y,w,h"传入Name参数）
  $hwnd = [IntPtr]$win.Current.NativeWindowHandle
  if ($hwnd -eq [IntPtr]::Zero) { Write-Output 'NO HWND'; exit 3 }
  $parts = $Name.Split(',')
  if ($parts.Count -lt 4) { Write-Output 'BAD GEOM'; exit 3 }
  Add-Type @'
using System;
using System.Runtime.InteropServices;
public class WinMove {
  [DllImport("user32.dll")] public static extern bool MoveWindow(IntPtr h, int x, int y, int w, int hh, bool repaint);
  [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out RECT r);
  [StructLayout(LayoutKind.Sequential)] public struct RECT { public int L; public int T; public int R; public int B; }
}
'@
  $x = [int]$parts[0]; $y = [int]$parts[1]; $w = [int]$parts[2]; $hh = [int]$parts[3]
  if ([Win32Input]::IsIconic($hwnd)) { [Win32Input]::ShowWindow($hwnd, 9) | Out-Null; Start-Sleep -Milliseconds 400 }
  [WinMove]::MoveWindow($hwnd, $x, $y, $w, $hh, $true) | Out-Null
  Start-Sleep -Milliseconds 900
  $wr = New-Object Win32Input+RECT
  [Win32Input]::GetWindowRect($hwnd, [ref]$wr) | Out-Null
  Write-Output ("MOVE OK rect=[{0},{1},{2},{3}]" -f $wr.L, $wr.T, $wr.R, $wr.B)
  exit 0
}

if ($Mode -eq 'focusinfo') {
  # 当前系统焦点元素（键盘焦点证据：TAB后FocusedElement应变化）
  Add-Type -AssemblyName UIAutomationClient
  $fe = [System.Windows.Automation.AutomationElement]::FocusedElement
  if (-not $fe) { Write-Output 'NO FOCUSED ELEMENT'; exit 0 }
  $c = $fe.Current
  Write-Output ("FOCUSED {0} Name='{1}' Pid={2}" -f $c.ControlType.ProgrammaticName, ($c.Name -replace "`n", '
'), $c.ProcessId)
  exit 0
}

if ($Mode -eq 'key') {
  # 真实键盘输入：SendInput VK序列（Name=逗分隔VK码，如"9,9"=TAB TAB）
  $hwnd = [IntPtr]$win.Current.NativeWindowHandle
  if ($hwnd -ne [IntPtr]::Zero) {
    if ([Win32Input]::IsIconic($hwnd)) { [Win32Input]::ShowWindow($hwnd, 9) | Out-Null; Start-Sleep -Milliseconds 400 }
    [Win32Input]::SetForegroundWindow($hwnd) | Out-Null
    Start-Sleep -Milliseconds 300
  }
  Add-Type @'
using System;
using System.Runtime.InteropServices;
public class KeySend {
  [StructLayout(LayoutKind.Sequential)] public struct INPUT { public uint type; public ushort vk; public ushort scan; public uint flags; public uint time; public IntPtr extra; public ushort pad1; public ushort pad2; }
  [DllImport("user32.dll")] public static extern uint SendInput(uint n, INPUT[] inputs, int size);
  public static void Tap(ushort vk) {
    INPUT[] inp = new INPUT[2];
    inp[0].type = 1; inp[0].vk = vk; inp[0].scan = 0; inp[0].flags = 0;
    inp[1].type = 1; inp[1].vk = vk; inp[1].scan = 0; inp[1].flags = 2;
    SendInput(2, inp, Marshal.SizeOf(typeof(INPUT)));
  }
}
'@
  $vks = $Name.Split(',')
  foreach ($v in $vks) {
    $vv = 0
    if ([uint16]::TryParse($v, [ref]$vv)) { [KeySend]::Tap($vv); Start-Sleep -Milliseconds 220 }
  }
  Write-Output ("KEY OK n={0}" -f $vks.Count)
  exit 0
}

if ($Mode -eq 'restore') {
  # 窗口还原（新工具：窗口最小化时MCP截图跳过——截图前先还原）
  $hwnd = [IntPtr]$win.Current.NativeWindowHandle
  if ($hwnd -eq [IntPtr]::Zero) { Write-Output 'NO HWND'; exit 3 }
  $wasIconic = [Win32Input]::IsIconic($hwnd)
  if ($wasIconic) { [Win32Input]::ShowWindow($hwnd, 9) | Out-Null; Start-Sleep -Milliseconds 600 }
  [Win32Input]::SetForegroundWindow($hwnd) | Out-Null
  Start-Sleep -Milliseconds 250
  Write-Output ("RESTORE OK iconic_before={0}" -f $wasIconic)
  exit 0
}

if ($Mode -eq 'click' -or $Mode -eq 'sendclick') {
  # 真实OS输入点击（卡行等无InvokePattern的元素——run28实证题名Text命中但
  # NO INVOKE/TOGGLE）：
  #   click     = 元素矩形中心 SetCursorPos+mouse_event（物理光标点击；
  #               run29实证窗口非前台时被激活吞没，故先还原/置前台并记录fg状态）
  #   sendclick = WM_LBUTTONDOWN/UP 直投窗口客户区坐标（窗口级真实输入，
  #               不依赖前台/光标；068 BM_CLICK同类先例）
  $r = $el.Current.BoundingRectangle
  if ($r.IsEmpty) { Write-Output 'EMPTY RECT'; exit 3 }
  $hwnd = [IntPtr]$win.Current.NativeWindowHandle
  if ($hwnd -eq [IntPtr]::Zero) { Write-Output 'NO HWND'; exit 3 }
  $wr = New-Object Win32Input+RECT
  [Win32Input]::GetWindowRect($hwnd, [ref]$wr) | Out-Null
  $fgBefore = ([Win32Input]::GetForegroundWindow() -eq $hwnd)
  if ([Win32Input]::IsIconic($hwnd)) { [Win32Input]::ShowWindow($hwnd, 9) | Out-Null; Start-Sleep -Milliseconds 400 }  # SW_RESTORE
  if ($Mode -eq 'click') {
    if (-not $fgBefore) { [Win32Input]::SetForegroundWindow($hwnd) | Out-Null; Start-Sleep -Milliseconds 250 }
    $x = [int](($r.Left + $r.Right) / 2.0)
    $y = [int](($r.Top + $r.Bottom) / 2.0)
    [Win32Input]::SetCursorPos($x, $y) | Out-Null
    Start-Sleep -Milliseconds 150
    [Win32Input]::mouse_event(0x0002, 0, 0, 0, [UIntPtr]::Zero)  # LEFTDOWN
    Start-Sleep -Milliseconds 70
    [Win32Input]::mouse_event(0x0004, 0, 0, 0, [UIntPtr]::Zero)  # LEFTUP
    Start-Sleep -Milliseconds 900
    $fgAfter = ([Win32Input]::GetForegroundWindow() -eq $hwnd)
    Write-Output ("CLICK OK at {0},{1} rect=[{2},{3},{4},{5}] winrect=[{6},{7},{8},{9}] fg={10}->{11}" -f $x, $y, [int]$r.Left, [int]$r.Top, [int]$r.Right, [int]$r.Bottom, $wr.L, $wr.T, $wr.R, $wr.B, $fgBefore, $fgAfter)
    exit 0
  }
  # sendclick
  $cx = [int](($r.Left + $r.Right) / 2.0) - $wr.L
  $cy = [int](($r.Top + $r.Bottom) / 2.0) - $wr.T
  $lp = [IntPtr]((($cy -shl 16) -bor ($cx -band 0xFFFF)))
  [Win32Input]::SendMessage($hwnd, 0x0200, [IntPtr]::Zero, $lp) | Out-Null  # WM_MOUSEMOVE
  Start-Sleep -Milliseconds 80
  [Win32Input]::SendMessage($hwnd, 0x0201, [IntPtr]1, $lp) | Out-Null       # WM_LBUTTONDOWN MK_LBUTTON
  Start-Sleep -Milliseconds 70
  [Win32Input]::SendMessage($hwnd, 0x0202, [IntPtr]::Zero, $lp) | Out-Null  # WM_LBUTTONUP
  Start-Sleep -Milliseconds 900
  Write-Output ("SENDCLICK OK client={0},{1} rect=[{2},{3},{4},{5}] winrect=[{6},{7},{8},{9}] fg_before={10}" -f $cx, $cy, [int]$r.Left, [int]$r.Top, [int]$r.Right, [int]$r.Bottom, $wr.L, $wr.T, $wr.R, $wr.B, $fgBefore)
  exit 0
}

if ($Mode -eq 'invoke') {
  $pat = $null
  if ($el.TryGetCurrentPattern([System.Windows.Automation.InvokePattern]::Pattern, [ref]$pat)) {
    $pat.Invoke()
    Start-Sleep -Milliseconds 900
    Write-Output 'INVOKE OK'
  } else {
    $tog = $null
    if ($el.TryGetCurrentPattern([System.Windows.Automation.TogglePattern]::Pattern, [ref]$tog)) {
      $tog.Toggle(); Start-Sleep -Milliseconds 900; Write-Output 'TOGGLE OK'
    } else { Write-Output 'NO INVOKE/TOGGLE PATTERN'; exit 3 }
  }
  exit 0
}
