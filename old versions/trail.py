"""
Mouse Trail Script - Shows in screen capture
Requires: pip install pyautogui
Press ESC to exit
"""

import tkinter as tk
import pyautogui
from collections import deque
import time

class MouseTrail:
    def __init__(self):
        self.root = tk.Tk()
        
        # Make window transparent and always on top
        self.root.attributes('-fullscreen', True)
        self.root.attributes('-alpha', 0.7)  # Slight transparency
        self.root.attributes('-topmost', True)
        self.root.attributes('-transparentcolor', 'black')
        
        # Remove window decorations
        self.root.overrideredirect(True)
        
        # Create canvas for drawing
        self.canvas = tk.Canvas(
            self.root,
            bg='black',
            highlightthickness=0,
            width=self.root.winfo_screenwidth(),
            height=self.root.winfo_screenheight()
        )
        self.canvas.pack()
        
        # Trail configuration
        self.trail_length = 24
        self.trail_color = '#FF33AA'
        self.line_width = 6
        self.fade_steps = 12
        
        # Store trail points
        self.trail_points = deque(maxlen=self.trail_length)
        self.lines = []
        
        # Bind ESC to exit
        self.root.bind('<Escape>', lambda e: self.root.quit())
        
        # Make window click-through (Windows specific)
        try:
            import ctypes
            from ctypes import wintypes
            
            hwnd = ctypes.windll.user32.GetParent(self.root.winfo_id())
            style = ctypes.windll.user32.GetWindowLongW(hwnd, -20)  # GWL_EXSTYLE
            ctypes.windll.user32.SetWindowLongW(hwnd, -20, style | 0x80000 | 0x20)  # WS_EX_LAYERED | WS_EX_TRANSPARENT
        except:
            pass  # If not on Windows, skip
        
        # Start updating
        self.update_trail()
        
    def update_trail(self):
        try:
            # Get current mouse position
            x, y = pyautogui.position()
            
            # Add to trail
            self.trail_points.append((x, y))
            
            # Clear old lines
            for line in self.lines:
                self.canvas.delete(line)
            self.lines.clear()
            
            # Draw trail
            if len(self.trail_points) > 1:
                # Parse the base color
                base_color = self.trail_color.lstrip('#')
                base_r = int(base_color[0:2], 16)
                base_g = int(base_color[2:4], 16)
                base_b = int(base_color[4:6], 16)
                
                for i in range(len(self.trail_points) - 1):
                    # Calculate fade (older = more transparent)
                    opacity = (i + 1) / len(self.trail_points)
                    
                    # Calculate color with fade
                    r = int(base_r * opacity)
                    g = int(base_g * opacity)
                    b = int(base_b * opacity)
                    color = f'#{r:02x}{g:02x}{b:02x}'
                    
                    # Calculate line width with taper
                    width = max(1, int(self.line_width * opacity))
                    
                    # Draw line segment
                    line = self.canvas.create_line(
                        self.trail_points[i][0], self.trail_points[i][1],
                        self.trail_points[i+1][0], self.trail_points[i+1][1],
                        fill=color,
                        width=width,
                        smooth=True,
                        capstyle='round'
                    )
                    self.lines.append(line)
            
        except Exception as e:
            print(f"Error: {e}")
        
        # Schedule next update (60 FPS)
        self.root.after(16, self.update_trail)
    
    def run(self):
        self.root.mainloop()

if __name__ == "__main__":
    print("Mouse Trail Active - Press ESC to exit")
    trail = MouseTrail()
    trail.run()