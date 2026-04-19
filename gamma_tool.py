import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import numpy as np
from PIL import Image, ImageTk
import matplotlib
matplotlib.use('TkAgg')
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
from matplotlib import font_manager
import os
import platform


def set_chinese_font():
    system = platform.system()
    font_paths = {
        'Windows': [
            'C:/Windows/Fonts/msyh.ttc',
            'C:/Windows/Fonts/simhei.ttf',
            'C:/Windows/Fonts/simsun.ttc',
        ],
        'Darwin': [
            '/System/Library/Fonts/PingFang.ttc',
            '/System/Library/Fonts/STHeiti Light.ttc',
        ],
        'Linux': [
            '/usr/share/fonts/truetype/droid/DroidSansFallbackFull.ttf',
            '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc',
        ]
    }
    
    font_prop = None
    for font_path in font_paths.get(system, []):
        if os.path.exists(font_path):
            try:
                font_prop = font_manager.FontProperties(fname=font_path)
                break
            except:
                continue
    
    if font_prop:
        plt.rcParams['font.family'] = font_prop.get_name()
        plt.rcParams['axes.unicode_minus'] = False
        return font_prop
    else:
        plt.rcParams['font.sans-serif'] = ['SimHei', 'Microsoft YaHei', 'Arial Unicode MS']
        plt.rcParams['axes.unicode_minus'] = False
        return None


class GammaCurveTool:
    def __init__(self, root):
        self.root = root
        self.root.title("Gamma曲线调节工具")
        self.root.geometry("1200x800")
        self.root.minsize(1000, 700)
        
        self.font_prop = set_chinese_font()
        
        self.original_image = None
        self.current_image = None
        self.image_tk = None
        
        self.num_control_points = 2
        self.current_channel = 'R'
        
        self.MIN_POINT_SPACING = 10
        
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
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        self.root.rowconfigure(1, weight=0)
        
        self.main_frame = ttk.Frame(self.root, padding=10)
        self.main_frame.grid(row=0, column=0, sticky="nsew")
        
        self.main_frame.columnconfigure(0, weight=1)
        self.main_frame.columnconfigure(1, weight=1)
        self.main_frame.rowconfigure(0, weight=1)
        
        self.left_frame = ttk.Frame(self.main_frame, padding=5)
        self.left_frame.grid(row=0, column=0, sticky="nsew", padx=(0, 5))
        
        self.right_frame = ttk.Frame(self.main_frame, padding=5)
        self.right_frame.grid(row=0, column=1, sticky="nsew", padx=(5, 0))
        
        self.left_frame.columnconfigure(0, weight=1)
        self.left_frame.rowconfigure(1, weight=1)
        self.right_frame.columnconfigure(0, weight=1)
        self.right_frame.rowconfigure(0, weight=1)
        
        self.setup_curve_panel()
        self.setup_image_panel()
        self.setup_control_panel()
    
    def setup_curve_panel(self):
        self.channel_frame = ttk.LabelFrame(self.left_frame, text="通道选择", padding=10)
        self.channel_frame.grid(row=0, column=0, sticky="ew", pady=(0, 5))
        
        self.channel_var = tk.StringVar(value='R')
        ttk.Radiobutton(self.channel_frame, text="红色 (R)", variable=self.channel_var, 
                       value='R', command=self.switch_channel).pack(side=tk.LEFT, padx=10)
        ttk.Radiobutton(self.channel_frame, text="绿色 (G)", variable=self.channel_var, 
                       value='G', command=self.switch_channel).pack(side=tk.LEFT, padx=10)
        ttk.Radiobutton(self.channel_frame, text="蓝色 (B)", variable=self.channel_var, 
                       value='B', command=self.switch_channel).pack(side=tk.LEFT, padx=10)
        
        self.curve_frame = ttk.LabelFrame(self.left_frame, text="Gamma曲线", padding=10)
        self.curve_frame.grid(row=1, column=0, sticky="nsew")
        
        self.fig = Figure(figsize=(5, 5), dpi=100)
        self.ax = self.fig.add_subplot(111)
        self.canvas = FigureCanvasTkAgg(self.fig, master=self.curve_frame)
        self.canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
        
        self.canvas.mpl_connect('button_press_event', self.on_press)
        self.canvas.mpl_connect('button_release_event', self.on_release)
        self.canvas.mpl_connect('motion_notify_event', self.on_move)
        
        self.update_curve_plot()
    
    def setup_image_panel(self):
        self.image_frame = ttk.LabelFrame(self.right_frame, text="图像显示", padding=10)
        self.image_frame.grid(row=0, column=0, sticky="nsew")
        
        self.image_frame.columnconfigure(0, weight=1)
        self.image_frame.rowconfigure(0, weight=1)
        
        self.image_canvas = tk.Canvas(self.image_frame, bg='gray', width=400, height=400)
        self.image_canvas.grid(row=0, column=0, sticky="nsew")
        
        self.image_label = ttk.Label(self.image_frame, text="未加载图像", font=("Arial", 10))
        self.image_label.grid(row=1, column=0, pady=5)
    
    def setup_control_panel(self):
        self.control_frame = ttk.LabelFrame(self.root, text="控制面板", padding=10)
        self.control_frame.grid(row=1, column=0, sticky="ew", padx=10, pady=(0, 10))
        
        self.point_frame = ttk.Frame(self.control_frame)
        self.point_frame.pack(side=tk.LEFT, padx=20)
        
        ttk.Label(self.point_frame, text="中间控制点数量:", font=("Arial", 10)).pack(side=tk.LEFT)
        self.point_count_var = tk.IntVar(value=2)
        self.point_spin = ttk.Spinbox(self.point_frame, from_=0, to=20, width=5, 
                                        textvariable=self.point_count_var, font=("Arial", 10))
        self.point_spin.pack(side=tk.LEFT, padx=5)
        ttk.Button(self.point_frame, text="设置", command=self.set_control_points).pack(side=tk.LEFT, padx=10)
        
        self.btn_frame = ttk.Frame(self.control_frame)
        self.btn_frame.pack(side=tk.RIGHT, padx=20)
        
        ttk.Button(self.btn_frame, text="加载图像", command=self.load_image, width=10).pack(side=tk.LEFT, padx=5)
        ttk.Button(self.btn_frame, text="应用", command=self.apply_adjustment, width=10).pack(side=tk.LEFT, padx=5)
        ttk.Button(self.btn_frame, text="还原", command=self.reset_image, width=10).pack(side=tk.LEFT, padx=5)
        ttk.Button(self.btn_frame, text="保存", command=self.save_lut, width=10).pack(side=tk.LEFT, padx=5)
        ttk.Button(self.btn_frame, text="载入", command=self.load_lut, width=10).pack(side=tk.LEFT, padx=5)
    
    def set_control_points(self):
        try:
            num_points = self.point_count_var.get()
        except tk.TclError:
            messagebox.showerror("错误", "请输入有效的控制点数量")
            return
        
        if num_points < 0 or num_points > 20:
            messagebox.showerror("错误", "控制点数量必须在0到20之间")
            return
        
        max_possible = (255 - 0) // self.MIN_POINT_SPACING - 1
        if num_points > max_possible:
            messagebox.showerror("错误", f"控制点数量过多，最大为 {max_possible}")
            return
        
        if num_points != self.num_control_points:
            result = messagebox.askyesno(
                "确认更改",
                f"将控制点数量从 {self.num_control_points} 更改为 {num_points}。\n"
                f"这将重置所有曲线为线性。是否继续？"
            )
            if not result:
                self.point_count_var.set(self.num_control_points)
                return
        
        self.num_control_points = num_points
        
        for channel in ['R', 'G', 'B']:
            points = [(0, 0)]
            if num_points > 0:
                total_spacing = 255
                num_intervals = num_points + 1
                step = total_spacing / num_intervals
                for i in range(1, num_points + 1):
                    x = int(step * i)
                    points.append((x, x))
            points.append((255, 255))
            self.control_points[channel] = points
        
        self.update_lut()
        self.update_curve_plot()
        messagebox.showinfo("成功", f"控制点数量已设置为 {num_points}")
    
    def _validate_points(self, points):
        x_coords = [p[0] for p in points]
        for i in range(len(x_coords) - 1):
            if x_coords[i + 1] - x_coords[i] < self.MIN_POINT_SPACING:
                return False
        return True
    
    def linear_interpolation(self, points):
        if len(points) < 2:
            return np.array([]), np.array([])
        
        x = np.array([p[0] for p in points], dtype=float)
        y = np.array([p[1] for p in points], dtype=float)
        
        x_interp = np.arange(0, 256, dtype=float)
        y_interp = np.interp(x_interp, x, y)
        
        return x_interp, y_interp
    
    def cubic_interpolation(self, points):
        if len(points) < 2:
            return np.array([]), np.array([])
        
        if len(points) == 2:
            return self.linear_interpolation(points)
        
        x = np.array([p[0] for p in points], dtype=float)
        y = np.array([p[1] for p in points], dtype=float)
        
        x_interp = np.arange(0, 256, dtype=float)
        y_interp = np.zeros_like(x_interp)
        
        for i in range(len(x) - 1):
            x0, x1 = x[i], x[i + 1]
            y0, y1 = y[i], y[i + 1]
            
            if x1 == x0:
                continue
            
            m0 = 0.0
            m1 = 0.0
            
            if i > 0:
                x_prev, y_prev = x[i - 1], y[i - 1]
                dx_prev = x0 - x_prev
                if dx_prev > 0:
                    m0 = (y1 - y_prev) / (x1 - x_prev) * 0.5
            else:
                m0 = (y1 - y0) / (x1 - x0)
            
            if i < len(x) - 2:
                x_next, y_next = x[i + 2], y[i + 2]
                dx_next = x_next - x1
                if dx_next > 0:
                    m1 = (y_next - y0) / (x_next - x0) * 0.5
            else:
                m1 = (y1 - y0) / (x1 - x0)
            
            mask = (x_interp >= x0) & (x_interp <= x1)
            t = (x_interp[mask] - x0) / (x1 - x0)
            
            t2 = t * t
            t3 = t2 * t
            
            h00 = 2 * t3 - 3 * t2 + 1
            h10 = t3 - 2 * t2 + t
            h01 = -2 * t3 + 3 * t2
            h11 = t3 - t2
            
            y_interp[mask] = h00 * y0 + h10 * (x1 - x0) * m0 + h01 * y1 + h11 * (x1 - x0) * m1
        
        y_interp = np.clip(y_interp, 0, 255)
        
        return x_interp, y_interp
    
    def update_lut(self):
        for channel in ['R', 'G', 'B']:
            points = self.control_points[channel]
            if len(points) < 2:
                self.lut[channel] = np.arange(256, dtype=np.uint8)
                continue
            
            try:
                curve_x, curve_y = self.cubic_interpolation(points)
                if len(curve_x) > 0 and len(curve_y) > 0:
                    y_interp = np.clip(curve_y, 0, 255)
                    self.lut[channel] = y_interp.astype(np.uint8)
                else:
                    self.lut[channel] = np.arange(256, dtype=np.uint8)
            except Exception as e:
                print(f"Error updating LUT: {e}")
                self.lut[channel] = np.arange(256, dtype=np.uint8)
    
    def update_curve_plot(self):
        self.ax.clear()
        
        self.ax.set_xlim(-5, 260)
        self.ax.set_ylim(-5, 260)
        
        if self.font_prop:
            self.ax.set_xlabel('输入像素值', fontproperties=self.font_prop, fontsize=10)
            self.ax.set_ylabel('输出像素值', fontproperties=self.font_prop, fontsize=10)
            
            channel_names = {'R': '红色', 'G': '绿色', 'B': '蓝色'}
            self.ax.set_title(f'{channel_names[self.current_channel]}通道Gamma曲线', 
                             fontproperties=self.font_prop, fontsize=12)
        else:
            self.ax.set_xlabel('Input Pixel Value', fontsize=10)
            self.ax.set_ylabel('Output Pixel Value', fontsize=10)
            self.ax.set_title(f'{self.current_channel} Channel Gamma Curve', fontsize=12)
        
        if self.font_prop:
            self.ax.plot([0, 255], [0, 255], 'k--', alpha=0.3, label='线性曲线')
        else:
            self.ax.plot([0, 255], [0, 255], 'k--', alpha=0.3, label='Linear')
        
        colors = {'R': 'red', 'G': 'green', 'B': 'blue'}
        channel_names = {'R': '红色', 'G': '绿色', 'B': '蓝色'}
        
        for channel in ['R', 'G', 'B']:
            points = self.control_points[channel]
            if len(points) < 2:
                continue
            
            try:
                curve_x, curve_y = self.cubic_interpolation(points)
                
                if channel == self.current_channel:
                    self.ax.plot(curve_x, curve_y, colors[channel], linewidth=2, 
                                label=f'{channel_names[channel]}通道' if self.font_prop else f'{channel} Channel')
                    
                    x_coords = [p[0] for p in points]
                    y_coords = [p[1] for p in points]
                    self.ax.scatter(x_coords, y_coords, c=colors[channel], s=60, zorder=5, edgecolors='black')
                    
                    for i, (x, y) in enumerate(points):
                        self.ax.annotate(f'({x}, {y})', (x + 8, y + 8), fontsize=8)
                else:
                    self.ax.plot(curve_x, curve_y, colors[channel], linewidth=1, alpha=0.3)
            except Exception as e:
                print(f"Error plotting curve: {e}")
        
        if self.font_prop:
            self.ax.legend(loc='upper left', prop=self.font_prop, fontsize=9)
        else:
            self.ax.legend(loc='upper left', fontsize=9)
        
        self.ax.grid(True, alpha=0.3)
        
        self.canvas.draw()
    
    def switch_channel(self):
        self.current_channel = self.channel_var.get()
        self.update_curve_plot()
    
    def find_nearby_point(self, event):
        points = self.control_points[self.current_channel]
        threshold = 15
        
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
            min_x = points[idx - 1][0] + self.MIN_POINT_SPACING
            x = max(x, min_x)
        if idx < len(points) - 1:
            max_x = points[idx + 1][0] - self.MIN_POINT_SPACING
            x = min(x, max_x)
        
        points[idx] = (x, y)
        self.update_lut()
        self.update_curve_plot()
    
    def load_image(self):
        file_path = filedialog.askopenfilename(
            title="选择图像",
            filetypes=[("图像文件", "*.png *.jpg *.jpeg *.bmp *.gif *.tiff"), ("所有文件", "*.*")]
        )
        
        if file_path:
            try:
                self.original_image = Image.open(file_path).convert('RGB')
                self.current_image = self.original_image.copy()
                self.display_image(self.current_image)
                filename = file_path.split('/')[-1] if '/' in file_path else file_path.split('\\')[-1]
                self.image_label.config(text=f"已加载图像: {filename}")
            except Exception as e:
                messagebox.showerror("错误", f"加载图像失败: {e}")
    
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
            messagebox.showwarning("警告", "未加载图像！")
            return
        
        try:
            img_array = np.array(self.original_image)
            
            r = self.lut['R'][img_array[:, :, 0]]
            g = self.lut['G'][img_array[:, :, 1]]
            b = self.lut['B'][img_array[:, :, 2]]
            
            adjusted_array = np.stack([r, g, b], axis=2)
            self.current_image = Image.fromarray(adjusted_array.astype(np.uint8))
            
            self.display_image(self.current_image)
            self.image_label.config(text="已应用调整")
        except Exception as e:
            messagebox.showerror("错误", f"应用调整失败: {e}")
    
    def reset_image(self):
        if self.original_image is None:
            messagebox.showwarning("警告", "未加载图像！")
            return
        
        self.current_image = self.original_image.copy()
        self.display_image(self.current_image)
        self.image_label.config(text="已恢复原始图像")
    
    def save_lut(self):
        file_path = filedialog.asksaveasfilename(
            title="保存LUT",
            defaultextension=".txt",
            filetypes=[("文本文件", "*.txt"), ("所有文件", "*.*")]
        )
        
        if file_path:
            try:
                with open(file_path, 'w') as f:
                    f.write("R G B\n")
                    for i in range(256):
                        f.write(f"{self.lut['R'][i]} {self.lut['G'][i]} {self.lut['B'][i]}\n")
                
                messagebox.showinfo("成功", f"LUT已保存到: {file_path}")
            except Exception as e:
                messagebox.showerror("错误", f"保存LUT失败: {e}")
    
    def load_lut(self):
        file_path = filedialog.askopenfilename(
            title="载入LUT",
            filetypes=[("文本文件", "*.txt"), ("所有文件", "*.*")]
        )
        
        if file_path:
            try:
                lut_data = np.loadtxt(file_path, skiprows=1)
                
                if lut_data.shape != (256, 3):
                    messagebox.showerror("错误", "无效的LUT格式。期望256x3个值。")
                    return
                
                for i, channel in enumerate(['R', 'G', 'B']):
                    self.lut[channel] = np.clip(lut_data[:, i].astype(np.uint8), 0, 255)
                    
                    points = [(0, int(self.lut[channel][0]))]
                    num_middle = self.num_control_points
                    if num_middle > 0:
                        step = 255 / (num_middle + 1)
                        for j in range(1, num_middle + 1):
                            x = int(step * j)
                            y = int(self.lut[channel][x])
                            points.append((x, y))
                    points.append((255, int(self.lut[channel][255])))
                    self.control_points[channel] = points
                
                self.update_curve_plot()
                filename = file_path.split('/')[-1] if '/' in file_path else file_path.split('\\')[-1]
                self.image_label.config(text=f"已载入LUT: {filename}")
                messagebox.showinfo("成功", "LUT载入成功！")
                
            except Exception as e:
                messagebox.showerror("错误", f"载入LUT失败: {e}")


def main():
    root = tk.Tk()
    app = GammaCurveTool(root)
    root.mainloop()


if __name__ == "__main__":
    main()
