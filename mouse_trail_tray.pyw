"""
Mouse Trail Tray Application - Portable version
No installation required - runs from system tray
Right-click tray icon for options
"""

import tkinter as tk
import pyautogui
from collections import deque
import sys
import os
import threading
from PIL import Image, ImageDraw
import pystray

class MouseTrail:
    def __init__(self, on_exit_callback=None):
        self.on_exit_callback = on_exit_callback
        self.root = None
        self.canvas = None
        self.running = False
        self.enabled = True

        # Trail settings
        self.trail_length = 13
        self.trail_color = '#FF33AA'
        self.line_width = 7

        # Trail storage
        self.trail_points = deque(maxlen=self.trail_length)
        self.lines = []
        self.last_mouse_pos = None

        # Window handle
        self.hwnd = None
        self.tick_count = 0

    def create_window(self):
        """Create the overlay window"""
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

        # Make window click-through
        self.make_click_through()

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

        except Exception as e:
            pass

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

    def update_trail(self):
        """Update mouse trail display"""
        if not self.running:
            return

        try:
            self.tick_count += 1

            # Re-assert topmost position every 30 frames (~500ms)
            if self.tick_count % 30 == 0:
                self.refresh_topmost()

            if self.enabled:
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
            else:
                # Trail disabled - clear gradually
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
            pass

        # Schedule next update (~60 FPS)
        if self.running:
            self.root.after(16, self.update_trail)

    def start(self):
        """Start the mouse trail"""
        if not self.running:
            self.running = True
            self.create_window()
            self.update_trail()
            self.root.mainloop()

    def stop(self):
        """Stop the mouse trail"""
        self.running = False
        if self.root:
            try:
                # Schedule destruction on the tkinter thread
                self.root.after(0, self._destroy_window)
            except:
                # If after() fails, try direct destruction
                self._destroy_window()

    def _destroy_window(self):
        """Internal method to destroy the window"""
        try:
            if self.root:
                self.root.quit()
                self.root.destroy()
                self.root = None
        except:
            pass
        if self.on_exit_callback:
            self.on_exit_callback()

    def toggle_enabled(self):
        """Toggle trail on/off"""
        self.enabled = not self.enabled
        return self.enabled


class TrayApp:
    def __init__(self):
        self.trail = None
        self.trail_thread = None
        self.icon = None

        # Start trail automatically
        self.start_trail()

        # Create tray icon
        self.create_tray_icon()

    def create_icon_image(self):
        """Create a simple icon for the tray"""
        # Create a 64x64 image with a pink trail design
        img = Image.new('RGB', (64, 64), color='white')
        draw = ImageDraw.Draw(img)

        # Draw a simple curved trail
        draw.ellipse([10, 10, 20, 20], fill='#FF33AA')
        draw.ellipse([20, 15, 32, 27], fill='#FF33AA')
        draw.ellipse([30, 20, 45, 35], fill='#FF33AA')
        draw.ellipse([40, 25, 58, 43], fill='#FF33AA')

        return img

    def create_tray_icon(self):
        """Create system tray icon with menu"""
        icon_image = self.create_icon_image()

        menu = pystray.Menu(
            pystray.MenuItem(
                'Toggle Trail',
                self.toggle_trail,
                checked=lambda item: self.trail and self.trail.enabled
            ),
            pystray.MenuItem('Exit', self.exit_app)
        )

        self.icon = pystray.Icon(
            'mouse_trail',
            icon_image,
            'Mouse Trail',
            menu
        )

        self.icon.run()

    def start_trail(self):
        """Start the mouse trail in a separate thread"""
        if self.trail is None:
            self.trail = MouseTrail(on_exit_callback=self.on_trail_exit)
            # Use non-daemon thread so we can properly wait for it to finish
            self.trail_thread = threading.Thread(target=self.trail.start, daemon=False)
            self.trail_thread.start()

    def toggle_trail(self, icon, item):
        """Toggle trail on/off"""
        if self.trail:
            self.trail.toggle_enabled()

    def on_trail_exit(self):
        """Handle trail exit"""
        self.trail = None

    def exit_app(self, icon=None, item=None):
        """Exit the application"""
        # Stop the trail first
        if self.trail:
            self.trail.stop()
            # Wait for trail thread to finish (with timeout)
            if self.trail_thread and self.trail_thread.is_alive():
                self.trail_thread.join(timeout=1.0)

        # Stop the tray icon - icon.stop() should be called on the icon passed to the callback
        # The icon parameter is the actual running icon instance
        if icon:
            icon.stop()
        elif self.icon:
            self.icon.stop()


def main():
    """Entry point with error handling"""
    try:
        # Check for dependencies
        import pyautogui
        pyautogui.FAILSAFE = False  # Disable failsafe for smooth operation

        # Create and run tray app
        app = TrayApp()

    except ImportError as e:
        # Show error message using tkinter
        root = tk.Tk()
        root.withdraw()  # Hide the root window

        import tkinter.messagebox as messagebox
        error_msg = f"Required package not found: {e}\n\n"
        error_msg += "Please run: install_dependencies.bat\n\n"
        error_msg += "Or manually install:\n"
        error_msg += "pip install pyautogui pillow pystray"

        messagebox.showerror("Missing Dependency", error_msg)
        root.destroy()
        sys.exit(1)
    except Exception as e:
        # Show error message using tkinter
        root = tk.Tk()
        root.withdraw()  # Hide the root window

        import tkinter.messagebox as messagebox
        messagebox.showerror("Error", f"Unexpected error: {e}")
        root.destroy()
        sys.exit(1)


if __name__ == "__main__":
    main()
