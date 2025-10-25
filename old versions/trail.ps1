# Mouse Trail Script for Windows PowerShell
# Creates a line trail that shows in screen recordings
# Press CTRL+C in the console to stop

Add-Type -AssemblyName System.Drawing
Add-Type -AssemblyName System.Windows.Forms

# Calculate virtual screen bounds (all monitors)
$left = [System.Windows.Forms.SystemInformation]::VirtualScreen.Left
$top = [System.Windows.Forms.SystemInformation]::VirtualScreen.Top
$width = [System.Windows.Forms.SystemInformation]::VirtualScreen.Width
$height = [System.Windows.Forms.SystemInformation]::VirtualScreen.Height

# Create transparent overlay form
$form = New-Object System.Windows.Forms.Form
$form.Text = "Mouse Trail"
$form.FormBorderStyle = [System.Windows.Forms.FormBorderStyle]::None
$form.StartPosition = [System.Windows.Forms.FormStartPosition]::Manual
$form.Location = New-Object System.Drawing.Point($left, $top)
$form.Size = New-Object System.Drawing.Size($width, $height)
$form.TopMost = $true
$form.TransparencyKey = [System.Drawing.Color]::Black
$form.BackColor = [System.Drawing.Color]::Black
$form.ShowInTaskbar = $false
$form.AllowTransparency = $true
$form.Opacity = 0.8

# Make click-through (Windows only)
Add-Type @"
    using System;
    using System.Runtime.InteropServices;
    public class Win32 {
        [DllImport("user32.dll")]
        public static extern int SetWindowLong(IntPtr hWnd, int nIndex, int dwNewLong);
        [DllImport("user32.dll")]
        public static extern int GetWindowLong(IntPtr hWnd, int nIndex);
        [DllImport("user32.dll")]
        public static extern bool SetWindowPos(IntPtr hWnd, IntPtr hWndInsertAfter, int X, int Y, int cx, int cy, uint uFlags);

        public static readonly IntPtr HWND_TOPMOST = new IntPtr(-1);
        public const uint SWP_NOMOVE = 0x0002;
        public const uint SWP_NOSIZE = 0x0001;
        public const uint SWP_NOACTIVATE = 0x0010;
        public const uint SWP_SHOWWINDOW = 0x0040;
    }
"@
$handle = $form.Handle
$exStyle = [Win32]::GetWindowLong($handle, -20)  # GWL_EXSTYLE
[Win32]::SetWindowLong($handle, -20, $exStyle -bor 0x80000 -bor 0x20)  # WS_EX_LAYERED | WS_EX_TRANSPARENT

# Trail settings
$trailLength = 20
$trailPoints = New-Object 'System.Collections.Generic.Queue[System.Drawing.Point]'
$pen = New-Object System.Drawing.Pen([System.Drawing.Color]::Cyan, 2)
$lastMousePos = [System.Drawing.Point]::Empty

# Graphics buffer
$graphics = $form.CreateGraphics()
$graphics.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::AntiAlias

# Timer for updates
$timer = New-Object System.Windows.Forms.Timer
$timer.Interval = 15  # ~60 FPS

# Counter for periodic topmost refresh
$script:tickCount = 0

$timer.Add_Tick({
    $script:tickCount++

    # Re-assert topmost position every 30 frames (~500ms) to prevent other apps from covering
    if ($script:tickCount % 30 -eq 0) {
        $flags = [Win32]::SWP_NOMOVE -bor [Win32]::SWP_NOSIZE -bor [Win32]::SWP_NOACTIVATE -bor [Win32]::SWP_SHOWWINDOW
        [Win32]::SetWindowPos($handle, [Win32]::HWND_TOPMOST, 0, 0, 0, 0, $flags) | Out-Null
    }

    # Get current mouse position
    $mousePos = [System.Windows.Forms.Cursor]::Position

    # Only add to trail if mouse has moved
    if ($lastMousePos -eq [System.Drawing.Point]::Empty -or $mousePos -ne $lastMousePos) {
        $trailPoints.Enqueue($mousePos)
        if ($trailPoints.Count -gt $trailLength) {
            [void]$trailPoints.Dequeue()
        }
        $lastMousePos = $mousePos
    } else {
        # Mouse is stationary - clear the trail gradually
        if ($trailPoints.Count -gt 0) {
            [void]$trailPoints.Dequeue()
        }
    }

    # Clear and redraw
    $form.Invalidate()
    $form.Update()
    
    if ($trailPoints.Count -gt 1) {
        $points = $trailPoints.ToArray()
        
        # Draw trail segments
        for ($i = 0; $i -lt $points.Length - 1; $i++) {
            # Fade effect - older segments are thinner/lighter
            $opacity = ($i + 1) / $points.Length
            $width = [Math]::Max(1, [int](3 * $opacity))
            
            $segmentPen = New-Object System.Drawing.Pen(
                [System.Drawing.Color]::FromArgb(
                    [int](255 * $opacity),
                    0, 255, 200
                ), 
                $width
            )
            
            $graphics.DrawLine(
                $segmentPen,
                $points[$i],
                $points[$i + 1]
            )
            
            $segmentPen.Dispose()
        }
    }
})

# Show form and start timer
$form.Show()
$timer.Start()

# Keep running until interrupted
Write-Host "Mouse Trail Active - Press CTRL+C to stop" -ForegroundColor Cyan
[System.Windows.Forms.Application]::Run($form)

# Cleanup
$timer.Stop()
$pen.Dispose()
$graphics.Dispose()
$form.Dispose()