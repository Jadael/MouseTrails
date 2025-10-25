"""
Mouse Trail Script - Click-through overlay for screen capture
Requires: pip install pyautogui
Press ESC to exit (focus window first with Alt+Tab if needed)
"""

import tkinter as tk
import pyautogui
from collections import deque
import sys
import os

class MouseTrail:
    def __init__(self):
        self.root = tk.Tk()

        # Get virtual screen dimensions (all monitors)
        screen_width = self.root.winfo_screenwidth()
        screen_height = self.root.winfo_screenheight()

        # For multi-monitor, get the full virtual screen
        self.offset_x = 0
        self.offset_y = 0
        try:
            import ctypes
            # Get virtual screen bounds
            SM_XVIRTUALSCREEN = 76
            SM_YVIRTUALSCREEN = 77
            SM_CXVIRTUALSCREEN = 78
            SM_CYVIRTUALSCREEN = 79

            self.offset_x = ctypes.windll.user32.GetSystemMetrics(SM_XVIRTUALSCREEN)
            self.offset_y = ctypes.windll.user32.GetSystemMetrics(SM_YVIRTUALSCREEN)
            screen_width = ctypes.windll.user32.GetSystemMetrics(SM_CXVIRTUALSCREEN)
            screen_height = ctypes.windll.user32.GetSystemMetrics(SM_CYVIRTUALSCREEN)

            self.root.geometry(f'{screen_width}x{screen_height}+{self.offset_x}+{self.offset_y}')
        except:
            # Fallback to single screen
            self.root.attributes('-fullscreen', True)

        # Configure window for click-through
        self.root.attributes('-alpha', 0.8)
        self.root.attributes('-topmost', True)
        self.root.overrideredirect(True)

        # Set transparent background
        self.root.configure(bg='black')
        self.root.attributes('-transparentcolor', 'black')

        # Create canvas
        self.canvas = tk.Canvas(
            self.root,
            bg='black',
            highlightthickness=0,
            width=screen_width,
            height=screen_height
        )
        self.canvas.pack()
        
        # Trail settings
        self.trail_length = 13
        self.trail_color = '#FF33AA'
        self.line_width = 7
        
        # Trail storage
        self.trail_points = deque(maxlen=self.trail_length)
        self.lines = []
        self.last_mouse_pos = None

        # Bind escape key
        self.root.bind('<Key>', self.on_key)
        self.root.focus_set()

        # Make window click-through
        self.make_click_through()

        # Counter for periodic topmost refresh
        self.tick_count = 0

        # Start trail update
        self.update_trail()
        
    def make_click_through(self):
        """Make window click-through on Windows"""
        try:
            import ctypes
            from ctypes import wintypes

            # Get window handle
            hwnd = ctypes.windll.user32.FindWindowW(None, self.root.wm_title())
            if not hwnd:
                # Alternative method to get handle
                self.root.update()
                hwnd = self.root.winfo_id()
                if isinstance(hwnd, str):
                    hwnd = int(hwnd, 16)
                # Get the actual Windows handle
                hwnd = ctypes.windll.user32.GetParent(hwnd)

            if hwnd:
                self.hwnd = hwnd  # Store for later use
                # Get current window style
                GWL_EXSTYLE = -20
                WS_EX_LAYERED = 0x00080000
                WS_EX_TRANSPARENT = 0x00000020
                WS_EX_TOOLWINDOW = 0x00000080  # Hide from taskbar

                # Set extended window style for click-through
                style = ctypes.windll.user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
                new_style = style | WS_EX_LAYERED | WS_EX_TRANSPARENT | WS_EX_TOOLWINDOW

                result = ctypes.windll.user32.SetWindowLongW(hwnd, GWL_EXSTYLE, new_style)

                if result == 0:
                    print("Warning: Could not set click-through style")
                else:
                    print("✓ Click-through enabled")

        except ImportError:
            print("Warning: ctypes not available - click-through disabled")
            self.hwnd = None
        except Exception as e:
            print(f"Warning: Could not enable click-through: {e}")
            self.hwnd = None

    def refresh_topmost(self):
        """Re-assert topmost window position"""
        if hasattr(self, 'hwnd') and self.hwnd:
            try:
                import ctypes
                HWND_TOPMOST = -1
                SWP_NOMOVE = 0x0002
                SWP_NOSIZE = 0x0001
                SWP_NOACTIVATE = 0x0010
                SWP_SHOWWINDOW = 0x0040

                flags = SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE | SWP_SHOWWINDOW
                ctypes.windll.user32.SetWindowPos(self.hwnd, HWND_TOPMOST, 0, 0, 0, 0, flags)
            except:
                pass
    
    def on_key(self, event):
        """Handle key presses"""
        if event.keysym == 'Escape':
            print("Exiting mouse trail...")
            self.root.quit()
    
    def update_trail(self):
        """Update mouse trail display"""
        try:
            self.tick_count += 1

            # Re-assert topmost position every 30 frames (~500ms)
            if self.tick_count % 30 == 0:
                self.refresh_topmost()

            # Get mouse position
            x, y = pyautogui.position()
            current_pos = (x, y)

            # Only add to trail if mouse has moved
            if self.last_mouse_pos is None or current_pos != self.last_mouse_pos:
                self.trail_points.append(current_pos)
                self.last_mouse_pos = current_pos
            else:
                # Mouse is stationary - clear the trail gradually
                if len(self.trail_points) > 0:
                    self.trail_points.popleft()

            # Clear previous trail
            for line in self.lines:
                self.canvas.delete(line)
            self.lines.clear()

            # Draw new trail
            if len(self.trail_points) > 1:
                # Parse base color
                base_color = self.trail_color.lstrip('#')
                base_r = int(base_color[0:2], 16)
                base_g = int(base_color[2:4], 16) 
                base_b = int(base_color[4:6], 16)
                
                # Draw trail segments
                for i in range(len(self.trail_points) - 1):
                    # Calculate opacity (newer = more opaque)
                    opacity = (i + 1) / len(self.trail_points)
                    
                    # Apply opacity to color
                    r = int(base_r * opacity)
                    g = int(base_g * opacity)  
                    b = int(base_b * opacity)
                    color = f'#{r:02x}{g:02x}{b:02x}'
                    
                    # Calculate width with taper
                    width = max(1, int(self.line_width * opacity))
                    
                    # Create line segment (adjust for canvas offset)
                    x1 = self.trail_points[i][0] - self.offset_x
                    y1 = self.trail_points[i][1] - self.offset_y
                    x2 = self.trail_points[i+1][0] - self.offset_x
                    y2 = self.trail_points[i+1][1] - self.offset_y

                    line = self.canvas.create_line(
                        x1, y1, x2, y2,
                        fill=color,
                        width=width,
                        smooth=True,
                        capstyle='round',
                        joinstyle='round'
                    )
                    self.lines.append(line)
                    
        except Exception as e:
            print(f"Trail update error: {e}")
        
        # Schedule next update (~60 FPS)
        self.root.after(16, self.update_trail)
    
    def run(self):
        """Start the mouse trail"""
        print("Mouse Trail running...")
        print("• Trail is click-through and won't interfere with other apps")
        print("• Press ESC to exit (you may need to Alt+Tab to focus first)")
        print("• Close terminal window to force quit if needed")
        
        try:
            self.root.mainloop()
        except KeyboardInterrupt:
            print("\nExiting...")
        except Exception as e:
            print(f"Error: {e}")

def main():
    """Entry point with error handling"""
    try:
        # Check for pyautogui
        import pyautogui
        pyautogui.FAILSAFE = False  # Disable failsafe for smooth operation
        
        # Create and run trail
        trail = MouseTrail()
        trail.run()
        
    except ImportError as e:
        print(f"Missing dependency: {e}")
        print("Install with: pip install pyautogui")
        sys.exit(1)
    except Exception as e:
        print(f"Unexpected error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()