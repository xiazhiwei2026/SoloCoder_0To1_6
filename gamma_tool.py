import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import numpy as np
from PIL import Image, ImageTk
import matplotlib
matplotlib.use('TkAgg')
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
import math


def comb(n, k):
    if k < 0 or k > n:
        return 0
    if k == 0 or k == n:
        return 1
    k = min(k, n - k)
    result = 1
    for i in range(k):
        result = result * (n - i) // (i + 1)
    return result


class GammaCurveTool:
    def __init__(self, root):
        self.root = root
        self.root.title("Gamma Curve Adjustment Tool")
        self.root.geometry("1200x800")
        
        self.original_image = None
        self.current_image = None
        self.image_tk = None
        
        self.num_control_points = 2
        self.current_channel = 'R'
        
        self.control_points = {
            'R': [(0, 0), (85, 85), (170, 170), (255, 255)],
            'G': [(0, 0), (85, 85), (170, 170), (255, 255)],
            'B': [(0, 0), (85, 85), (170, 170), (255, 255)]
        }
        
        self.lut = {
            'R': np.arange(256, dtype=np.uint8),
            'G': np.arange(256, dtype=np.uint8),
            'B': np.arange(256, dtype=np.uint8)
        }
        
        self.dragging = False
        self.selected_point = None
        
        self.setup_ui()
        self.update_lut()
    
    def setup_ui(self):
        self.main_frame = ttk.Frame(self.root, padding=10)
        self.main_frame.pack(fill=tk.BOTH, expand=True)
        
        self.left_frame = ttk.Frame(self.main_frame)
        self.left_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 10))
        
        self.right_frame = ttk.Frame(self.main_frame)
        self.right_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)
        
        self.setup_curve_panel()
        self.setup_image_panel()
        self.setup_control_panel()
    
    def setup_curve_panel(self):
        self.curve_frame = ttk.LabelFrame(self.left_frame, text="Gamma Curve", padding=10)
        self.curve_frame.pack(fill=tk.BOTH, expand=True)
        
        self.channel_frame = ttk.Frame(self.curve_frame)
        self.channel_frame.pack(fill=tk.X, pady=(0, 10))
        
        self.channel_var = tk.StringVar(value='R')
        ttk.Radiobutton(self.channel_frame, text="Red (R)", variable=self.channel_var, 
                       value='R', command=self.switch_channel).pack(side=tk.LEFT, padx=5)
        ttk.Radiobutton(self.channel_frame, text="Green (G)", variable=self.channel_var, 
                       value='G', command=self.switch_channel).pack(side=tk.LEFT, padx=5)
        ttk.Radiobutton(self.channel_frame, text="Blue (B)", variable=self.channel_var, 
                       value='B', command=self.switch_channel).pack(side=tk.LEFT, padx=5)
        
        self.fig = Figure(figsize=(6, 6), dpi=100)
        self.ax = self.fig.add_subplot(111)
        self.canvas = FigureCanvasTkAgg(self.fig, master=self.curve_frame)
        self.canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
        
        self.canvas.mpl_connect('button_press_event', self.on_press)
        self.canvas.mpl_connect('button_release_event', self.on_release)
        self.canvas.mpl_connect('motion_notify_event', self.on_move)
        
        self.update_curve_plot()
    
    def setup_image_panel(self):
        self.image_frame = ttk.LabelFrame(self.right_frame, text="Image Display", padding=10)
        self.image_frame.pack(fill=tk.BOTH, expand=True)
        
        self.image_canvas = tk.Canvas(self.image_frame, bg='gray', width=400, height=400)
        self.image_canvas.pack(fill=tk.BOTH, expand=True)
        
        self.image_label = ttk.Label(self.image_frame, text="No image loaded")
        self.image_label.pack(pady=5)
    
    def setup_control_panel(self):
        self.control_frame = ttk.Frame(self.root, padding=10)
        self.control_frame.pack(fill=tk.X, side=tk.BOTTOM)
        
        self.point_frame = ttk.Frame(self.control_frame)
        self.point_frame.pack(side=tk.LEFT, padx=5)
        
        ttk.Label(self.point_frame, text="Middle Control Points:").pack(side=tk.LEFT)
        self.point_count_var = tk.IntVar(value=2)
        self.point_spin = ttk.Spinbox(self.point_frame, from_=0, to=20, width=5, 
                                        textvariable=self.point_count_var)
        self.point_spin.pack(side=tk.LEFT, padx=5)
        ttk.Button(self.point_frame, text="Set", command=self.set_control_points).pack(side=tk.LEFT, padx=5)
        
        self.btn_frame = ttk.Frame(self.control_frame)
        self.btn_frame.pack(side=tk.RIGHT, padx=5)
        
        ttk.Button(self.btn_frame, text="Load Image", command=self.load_image).pack(side=tk.LEFT, padx=5)
        ttk.Button(self.btn_frame, text="Apply", command=self.apply_adjustment).pack(side=tk.LEFT, padx=5)
        ttk.Button(self.btn_frame, text="Reset", command=self.reset_image).pack(side=tk.LEFT, padx=5)
        ttk.Button(self.btn_frame, text="Save LUT", command=self.save_lut).pack(side=tk.LEFT, padx=5)
        ttk.Button(self.btn_frame, text="Load LUT", command=self.load_lut).pack(side=tk.LEFT, padx=5)
    
    def set_control_points(self):
        try:
            num_points = self.point_count_var.get()
        except tk.TclError:
            messagebox.showerror("Error", "Please enter a valid number of control points")
            return
        
        if num_points < 0 or num_points > 20:
            messagebox.showerror("Error", "Number of control points must be between 0 and 20")
            return
        
        if num_points != self.num_control_points:
            result = messagebox.askyesno(
                "Confirm Change",
                f"Changing control points from {self.num_control_points} to {num_points}.\n"
                f"This will reset all curves to linear. Continue?"
            )
            if not result:
                self.point_count_var.set(self.num_control_points)
                return
        
        self.num_control_points = num_points
        
        for channel in ['R', 'G', 'B']:
            points = [(0, 0)]
            if num_points > 0:
                step = 255 / (num_points + 1)
                for i in range(1, num_points + 1):
                    val = int(step * i)
                    points.append((val, val))
            points.append((255, 255))
            self.control_points[channel] = points
        
        self.update_lut()
        self.update_curve_plot()
        messagebox.showinfo("Success", f"Control points set to {num_points}")
    
    def bezier_curve(self, points):
        if len(points) < 2:
            return np.array([]), np.array([])
        
        x = np.array([p[0] for p in points])
        y = np.array([p[1] for p in points])
        
        n = len(points) - 1
        t = np.linspace(0, 1, 256)
        
        curve_x = np.zeros_like(t)
        curve_y = np.zeros_like(t)
        
        for i in range(n + 1):
            bernstein = comb(n, i) * (t ** i) * ((1 - t) ** (n - i))
            curve_x += x[i] * bernstein
            curve_y += y[i] * bernstein
        
        return curve_x, curve_y
    
    def update_lut(self):
        for channel in ['R', 'G', 'B']:
            points = self.control_points[channel]
            if len(points) < 2:
                self.lut[channel] = np.arange(256, dtype=np.uint8)
                continue
            
            try:
                curve_x, curve_y = self.bezier_curve(points)
                if len(curve_x) > 0 and len(curve_y) > 0:
                    x_sorted, indices = np.unique(curve_x, return_index=True)
                    y_sorted = curve_y[indices]
                    
                    if len(x_sorted) >= 2:
                        x_interp = np.arange(256)
                        y_interp = np.interp(x_interp, x_sorted, y_sorted)
                        y_interp = np.clip(y_interp, 0, 255)
                        self.lut[channel] = y_interp.astype(np.uint8)
                    else:
                        self.lut[channel] = np.arange(256, dtype=np.uint8)
                else:
                    self.lut[channel] = np.arange(256, dtype=np.uint8)
            except Exception as e:
                print(f"Error updating LUT: {e}")
                self.lut[channel] = np.arange(256, dtype=np.uint8)
    
    def update_curve_plot(self):
        self.ax.clear()
        
        self.ax.set_xlim(-5, 260)
        self.ax.set_ylim(-5, 260)
        self.ax.set_xlabel('Input Pixel Value')
        self.ax.set_ylabel('Output Pixel Value')
        self.ax.set_title(f'{self.current_channel} Channel Gamma Curve')
        
        self.ax.plot([0, 255], [0, 255], 'k--', alpha=0.3, label='Linear')
        
        colors = {'R': 'red', 'G': 'green', 'B': 'blue'}
        for channel in ['R', 'G', 'B']:
            points = self.control_points[channel]
            if len(points) < 2:
                continue
            
            try:
                curve_x, curve_y = self.bezier_curve(points)
                if channel == self.current_channel:
                    self.ax.plot(curve_x, curve_y, colors[channel], linewidth=2, label=f'{channel} Channel')
                    
                    x_coords = [p[0] for p in points]
                    y_coords = [p[1] for p in points]
                    self.ax.scatter(x_coords, y_coords, c=colors[channel], s=50, zorder=5)
                    
                    for i, (x, y) in enumerate(points):
                        if i == 0 or i == len(points) - 1:
                            self.ax.annotate(f'({x}, {y})', (x + 8, y + 8), fontsize=8)
                        else:
                            self.ax.annotate(f'({x}, {y})', (x + 8, y + 8), fontsize=8)
                else:
                    self.ax.plot(curve_x, curve_y, colors[channel], linewidth=1, alpha=0.3)
            except Exception as e:
                print(f"Error plotting curve: {e}")
        
        self.ax.legend(loc='upper left')
        self.ax.grid(True, alpha=0.3)
        
        self.canvas.draw()
    
    def switch_channel(self):
        self.current_channel = self.channel_var.get()
        self.update_curve_plot()
    
    def find_nearby_point(self, event):
        points = self.control_points[self.current_channel]
        threshold = 10
        
        for i, (x, y) in enumerate(points):
            if i == 0 or i == len(points) - 1:
                continue
            
            display_coords = self.ax.transData.transform((x, y))
            dist = np.sqrt((event.x - display_coords[0])**2 + (event.y - display_coords[1])**2)
            
            if dist < threshold:
                return i
        
        return None
    
    def on_press(self, event):
        if event.inaxes != self.ax:
            return
        
        self.selected_point = self.find_nearby_point(event)
        if self.selected_point is not None:
            self.dragging = True
    
    def on_release(self, event):
        self.dragging = False
        self.selected_point = None
        self.update_lut()
        self.update_curve_plot()
    
    def on_move(self, event):
        if not self.dragging or self.selected_point is None or event.inaxes != self.ax:
            return
        
        x, y = event.xdata, event.ydata
        x = int(np.clip(round(x), 0, 255))
        y = int(np.clip(round(y), 0, 255))
        
        points = self.control_points[self.current_channel]
        idx = self.selected_point
        
        if idx > 0:
            x = max(x, points[idx - 1][0] + 1)
        if idx < len(points) - 1:
            x = min(x, points[idx + 1][0] - 1)
        
        points[idx] = (x, y)
        self.update_lut()
        self.update_curve_plot()
    
    def load_image(self):
        file_path = filedialog.askopenfilename(
            title="Select Image",
            filetypes=[("Image Files", "*.png *.jpg *.jpeg *.bmp *.gif *.tiff"), ("All Files", "*.*")]
        )
        
        if file_path:
            try:
                self.original_image = Image.open(file_path).convert('RGB')
                self.current_image = self.original_image.copy()
                self.display_image(self.current_image)
                self.image_label.config(text=f"Image loaded: {file_path.split('/')[-1]}")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to load image: {e}")
    
    def display_image(self, image):
        if image is None:
            return
        
        canvas_width = self.image_canvas.winfo_width()
        canvas_height = self.image_canvas.winfo_height()
        
        if canvas_width < 10 or canvas_height < 10:
            canvas_width, canvas_height = 400, 400
        
        img_width, img_height = image.size
        ratio = min(canvas_width / img_width, canvas_height / img_height)
        new_width = int(img_width * ratio)
        new_height = int(img_height * ratio)
        
        try:
            resized_image = image.resize((new_width, new_height), Image.Resampling.LANCZOS)
        except AttributeError:
            resized_image = image.resize((new_width, new_height), Image.LANCZOS)
        
        self.image_tk = ImageTk.PhotoImage(resized_image)
        
        self.image_canvas.delete('all')
        self.image_canvas.create_image(
            canvas_width // 2, canvas_height // 2,
            anchor=tk.CENTER, image=self.image_tk
        )
    
    def apply_adjustment(self):
        if self.original_image is None:
            messagebox.showwarning("Warning", "No image loaded!")
            return
        
        try:
            img_array = np.array(self.original_image)
            
            r = self.lut['R'][img_array[:, :, 0]]
            g = self.lut['G'][img_array[:, :, 1]]
            b = self.lut['B'][img_array[:, :, 2]]
            
            adjusted_array = np.stack([r, g, b], axis=2)
            self.current_image = Image.fromarray(adjusted_array.astype(np.uint8))
            
            self.display_image(self.current_image)
            self.image_label.config(text="Adjustment applied")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to apply adjustment: {e}")
    
    def reset_image(self):
        if self.original_image is None:
            messagebox.showwarning("Warning", "No image loaded!")
            return
        
        self.current_image = self.original_image.copy()
        self.display_image(self.current_image)
        self.image_label.config(text="Image reset to original")
    
    def save_lut(self):
        file_path = filedialog.asksaveasfilename(
            title="Save LUT",
            defaultextension=".txt",
            filetypes=[("Text Files", "*.txt"), ("All Files", "*.*")]
        )
        
        if file_path:
            try:
                with open(file_path, 'w') as f:
                    f.write("R G B\n")
                    for i in range(256):
                        f.write(f"{self.lut['R'][i]} {self.lut['G'][i]} {self.lut['B'][i]}\n")
                
                messagebox.showinfo("Success", f"LUT saved to: {file_path}")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to save LUT: {e}")
    
    def load_lut(self):
        file_path = filedialog.askopenfilename(
            title="Load LUT",
            filetypes=[("Text Files", "*.txt"), ("All Files", "*.*")]
        )
        
        if file_path:
            try:
                lut_data = np.loadtxt(file_path, skiprows=1)
                
                if lut_data.shape != (256, 3):
                    messagebox.showerror("Error", "Invalid LUT format. Expected 256x3 values.")
                    return
                
                for i, channel in enumerate(['R', 'G', 'B']):
                    self.lut[channel] = np.clip(lut_data[:, i].astype(np.uint8), 0, 255)
                    
                    points = [(0, self.lut[channel][0])]
                    num_middle = self.num_control_points
                    if num_middle > 0:
                        step = 255 / (num_middle + 1)
                        for j in range(1, num_middle + 1):
                            x = int(step * j)
                            y = int(self.lut[channel][x])
                            points.append((x, y))
                    points.append((255, self.lut[channel][255]))
                    self.control_points[channel] = points
                
                self.update_curve_plot()
                self.image_label.config(text=f"LUT loaded: {file_path.split('/')[-1]}")
                messagebox.showinfo("Success", "LUT loaded successfully!")
                
            except Exception as e:
                messagebox.showerror("Error", f"Failed to load LUT: {e}")


def main():
    root = tk.Tk()
    app = GammaCurveTool(root)
    root.mainloop()


if __name__ == "__main__":
    main()
