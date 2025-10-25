"""
Professional Mouse Trail Utility v1.0
A lightweight, non-intrusive visual aid for presentations and screen recordings.

Features:
- Multi-monitor support with automatic detection
- Click-through overlay (does not interfere with applications)
- Minimal resource usage
- Professional appearance suitable for work environments
- No network access or data collection

Usage: Run executable, press F12 to toggle on/off, ESC or Ctrl+Q to exit
"""

import tkinter as tk
from tkinter import messagebox
import sys
import os
from collections import deque

class ProfessionalMouseTrail:
    def __init__(self):
        self.version = "1.0"
        self.active = True
        self.root = None
        self.canvas = None
        
        # Professional trail settings
        self.trail_length = 20
        self.trail_color = '#0078D4'  # Professional blue (Microsoft blue)
        self.line_width = 4
        self.update_interval = 16  # ~60 FPS
        
        # Multi-monitor support
        self.screen_width = 0
        self.screen_height = 0
        self.monitor_bounds = []
        
        # Trail data
        self.trail_points = deque(maxlen=self.trail_length)
        self.trail_objects = []
        
        # Motion detection
        self.last_position = (0, 0)
        self.motion_threshold = 2  # Minimum pixel movement to trigger trail
        self.idle_frames = 0
        self.max_idle_frames = 30  # Frames before considering mouse "at rest"
        
        # Initialize
        self.setup_gui()
        self.detect_monitors()
        self.make_click_through()
        
    def detect_monitors(self):
        """Detect all monitors and calculate total desktop area"""
        try:
            # Try to get multi-monitor info
            import tkinter as tk
            temp_root = tk.Tk()
            temp_root.withdraw()
            
            # Get virtual screen dimensions (all monitors combined)
            self.screen_width = temp_root.winfo_vrootwidth()
            self.screen_height = temp_root.winfo_vrootheight()
            
            temp_root.destroy()
            
            print(f"✓ Detected screen area: {self.screen_width}×{self.screen_height}")
            
        except Exception as e:
            # Fallback to primary monitor
            print(f"Monitor detection warning: {e}")
            self.screen_width = self.root.winfo_screenwidth()
            self.screen_height = self.root.winfo_screenheight()
            
    def setup_gui(self):
        """Initialize the GUI overlay"""
        self.root = tk.Tk()
        self.root.title("Mouse Trail Utility")
        
        # Configure for overlay
        self.root.attributes('-fullscreen', True)
        self.root.attributes('-alpha', 0.85)
        self.root.attributes('-topmost', True)
        self.root.overrideredirect(True)
        
        # Transparent background
        self.root.configure(bg='black')
        self.root.attributes('-transparentcolor', 'black')
        
        # Create canvas covering all monitors
        self.canvas = tk.Canvas(
            self.root,
            bg='black',
            highlightthickness=0,
            # Use system metrics for multi-monitor
            width=self.root.winfo_vrootwidth(),
            height=self.root.winfo_vrootheight()
        )
        self.canvas.pack(fill='both', expand=True)
        
        # Position for multi-monitor (virtual desktop origin)
        self.root.geometry(f"+{self.root.winfo_vrootx()}+{self.root.winfo_vrooty()}")
        
        # Bind controls
        self.root.bind('<Key>', self.handle_keypress)
        self.root.bind('<Control-q>', lambda e: self.exit_application())
        self.root.focus_set()
        
        # Start the update loop
        self.update_trail()
        
    def handle_keypress(self, event):
        """Handle keyboard shortcuts"""
        if event.keysym == 'F12':
            self.toggle_trail()
        elif event.keysym == 'Escape':
            self.exit_application()
        elif event.state == 4 and event.keysym == 'q':  # Ctrl+Q
            self.exit_application()
            
    def toggle_trail(self):
        """Toggle trail visibility"""
        self.active = not self.active
        if not self.active:
            # Clear trail when disabled
            for obj in self.trail_objects:
                self.canvas.delete(obj)
            self.trail_objects.clear()
            self.trail_points.clear()
        print(f"Trail {'enabled' if self.active else 'disabled'}")
        
    def make_click_through(self):
        """Enable click-through behavior (Windows)"""
        try:
            import ctypes
            from ctypes import wintypes
            
            # Update display to get proper handle
            self.root.update()
            
            # Get window handle
            hwnd = self.root.winfo_id()
            if isinstance(hwnd, str):
                hwnd = int(hwnd, 16)
            
            # Convert Tk handle to Windows handle
            hwnd = ctypes.windll.user32.GetParent(hwnd)
            
            if hwnd:
                # Window style constants
                GWL_EXSTYLE = -20
                WS_EX_LAYERED = 0x00080000
                WS_EX_TRANSPARENT = 0x00000020
                WS_EX_TOOLWINDOW = 0x00000080
                WS_EX_NOACTIVATE = 0x08000000
                
                # Apply click-through style
                style = ctypes.windll.user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
                new_style = style | WS_EX_LAYERED | WS_EX_TRANSPARENT | WS_EX_TOOLWINDOW | WS_EX_NOACTIVATE
                
                result = ctypes.windll.user32.SetWindowLongW(hwnd, GWL_EXSTYLE, new_style)
                
                if result != 0:
                    print("✓ Professional overlay mode enabled")
                else:
                    print("⚠ Overlay mode partially enabled")
                    
        except Exception as e:
            print(f"⚠ Running in standard mode: {e}")
            
    def get_mouse_position(self):
        """Get mouse position across all monitors"""
        try:
            # Use Windows API for accurate multi-monitor positioning
            import ctypes
            from ctypes import wintypes
            
            class POINT(ctypes.Structure):
                _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]
            
            point = POINT()
            ctypes.windll.user32.GetCursorPos(ctypes.byref(point))
            return point.x, point.y
            
        except:
            # Fallback to pyautogui if available, tkinter otherwise
            try:
                import pyautogui
                return pyautogui.position()
            except:
                # Basic fallback - may not work well with multi-monitor
                return self.root.winfo_pointerx(), self.root.winfo_pointery()
                
    def update_trail(self):
        """Update the mouse trail display"""
        if not self.active:
            self.root.after(self.update_interval, self.update_trail)
            return
            
        try:
            # Get current mouse position
            x, y = self.get_mouse_position()
            
            # Calculate movement from last position
            last_x, last_y = self.last_position
            movement_distance = ((x - last_x) ** 2 + (y - last_y) ** 2) ** 0.5
            
            # Check if mouse is moving enough to show trail
            if movement_distance >= self.motion_threshold:
                # Mouse is moving - add to trail and reset idle counter
                self.trail_points.append((x, y))
                self.idle_frames = 0
                self.last_position = (x, y)
            else:
                # Mouse is stationary - increment idle counter
                self.idle_frames += 1
                
            # Clear trail if mouse has been idle too long
            if self.idle_frames >= self.max_idle_frames:
                self.trail_points.clear()
            
            # Clear old trail objects
            for obj in self.trail_objects:
                self.canvas.delete(obj)
            self.trail_objects.clear()
            
            # Draw new trail only if we have recent movement
            if len(self.trail_points) > 1 and self.idle_frames < self.max_idle_frames:
                self.draw_professional_trail()
                
        except Exception as e:
            print(f"Update error: {e}")
            
        # Schedule next update
        self.root.after(self.update_interval, self.update_trail)
        
    def draw_professional_trail(self):
        """Draw the professional-looking trail"""
        # Parse base color
        base_color = self.trail_color.lstrip('#')
        base_r = int(base_color[0:2], 16)
        base_g = int(base_color[2:4], 16)
        base_b = int(base_color[4:6], 16)
        
        points_count = len(self.trail_points)
        
        for i in range(points_count - 1):
            # Calculate fade (newer points are more opaque)
            progress = (i + 1) / points_count
            opacity = progress ** 0.7  # Slight curve for better visibility
            
            # Apply fade to color
            r = int(base_r * opacity)
            g = int(base_g * opacity)
            b = int(base_b * opacity)
            color = f'#{r:02x}{g:02x}{b:02x}'
            
            # Calculate width with professional taper
            width = max(1, int(self.line_width * (0.3 + 0.7 * opacity)))
            
            # Draw smooth line segment
            line = self.canvas.create_line(
                self.trail_points[i][0], self.trail_points[i][1],
                self.trail_points[i+1][0], self.trail_points[i+1][1],
                fill=color,
                width=width,
                smooth=True,
                capstyle='round',
                joinstyle='round'
            )
            self.trail_objects.append(line)
            
    def exit_application(self):
        """Clean exit"""
        print("Exiting Mouse Trail Utility...")
        try:
            self.root.quit()
            self.root.destroy()
        except:
            pass
        sys.exit(0)
        
    def run(self):
        """Start the application"""
        print(f"Professional Mouse Trail Utility v{self.version}")
        print("=" * 50)
        print("Controls:")
        print("  F12      - Toggle trail on/off")
        print("  ESC      - Exit application")
        print("  Ctrl+Q   - Exit application")
        
        try:
            self.root.mainloop()
        except KeyboardInterrupt:
            self.exit_application()

def main():
    """Application entry point with professional error handling"""
    try:
        app = ProfessionalMouseTrail()
        app.run()
    except ImportError as e:
        print(f"Missing system component: {e}")
        input("Press Enter to exit...")
        sys.exit(1)
    except Exception as e:
        print(f"Application error: {e}")
        input("Press Enter to exit...")
        sys.exit(1)

if __name__ == "__main__":
    main()