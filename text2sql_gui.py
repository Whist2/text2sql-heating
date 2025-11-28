# -*- coding: utf-8 -*-
"""
Text-to-SQL System v5 - GUI Application (Optimized)
图形界面程序，支持实时显示生成的SQL

Features:
- 选择Excel题目文件
- 输入/修改 DeepSeek API Key
- 实时显示处理进度和生成的SQL
- 查看和导出结果
- 单题测试功能
"""

import os
import sys
import threading
import queue
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext
from datetime import datetime
import pandas as pd

# 确保能够导入本地模块
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

try:
    from text2sql_system_v5 import SQLGenerator, detect_limit, Config
    from training_examples import get_direct_template, STANDARD_TEMPLATES
except ImportError as e:
    print(f"导入错误: {e}")
    print("请确保 text2sql_system_v5.py 和 training_examples.py 在同一目录下")
    sys.exit(1)


class Text2SQLApp:
    """Text-to-SQL GUI Application with Real-time SQL Display"""

    def __init__(self, root):
        self.root = root
        self.root.title("Text-to-SQL 供热领域智能SQL生成系统 v5")
        self.root.geometry("1200x850")
        self.root.minsize(1000, 700)

        # 默认API Key
        self.default_api_key = "sk-f0db9639a6064adaa5d3a01e3144c890"

        # 数据存储
        self.input_file = None
        self.questions_df = None
        self.results = []
        self.is_processing = False
        self.current_processing_index = -1

        # 消息队列（用于线程间通信）
        self.message_queue = queue.Queue()

        # 创建界面
        self.create_widgets()
        self.create_menu()

        # 设置样式
        self.setup_styles()

        # 启动消息处理循环
        self.process_messages()

    def setup_styles(self):
        """设置界面样式"""
        style = ttk.Style()
        style.configure('Title.TLabel', font=('Microsoft YaHei', 14, 'bold'))
        style.configure('Header.TLabel', font=('Microsoft YaHei', 10, 'bold'))
        style.configure('Status.TLabel', font=('Microsoft YaHei', 9))
        style.configure('Success.TLabel', foreground='green')
        style.configure('Error.TLabel', foreground='red')
        style.configure('Processing.TLabel', foreground='blue', font=('Microsoft YaHei', 9, 'bold'))

    def create_menu(self):
        """创建菜单栏"""
        menubar = tk.Menu(self.root)
        self.root.config(menu=menubar)

        # 文件菜单
        file_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="文件", menu=file_menu)
        file_menu.add_command(label="打开题目文件...", command=self.browse_file, accelerator="Ctrl+O")
        file_menu.add_command(label="保存结果...", command=self.save_results, accelerator="Ctrl+S")
        file_menu.add_separator()
        file_menu.add_command(label="退出", command=self.root.quit, accelerator="Alt+F4")

        # 运行菜单
        run_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="运行", menu=run_menu)
        run_menu.add_command(label="开始处理", command=self.start_processing, accelerator="F5")
        run_menu.add_command(label="停止处理", command=self.stop_processing, accelerator="Esc")
        run_menu.add_separator()
        run_menu.add_command(label="处理选中题目", command=self.process_selected, accelerator="F6")
        run_menu.add_command(label="运行测试", command=self.run_tests, accelerator="F7")

        # 帮助菜单
        help_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="帮助", menu=help_menu)
        help_menu.add_command(label="使用说明", command=self.show_help)
        help_menu.add_command(label="关于", command=self.show_about)

        # 绑定快捷键
        self.root.bind('<Control-o>', lambda e: self.browse_file())
        self.root.bind('<Control-s>', lambda e: self.save_results())
        self.root.bind('<F5>', lambda e: self.start_processing())
        self.root.bind('<F6>', lambda e: self.process_selected())
        self.root.bind('<F7>', lambda e: self.run_tests())
        self.root.bind('<Escape>', lambda e: self.stop_processing())

    def create_widgets(self):
        """创建界面组件"""
        # 主容器
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)

        # ============ 顶部配置区域 ============
        config_frame = ttk.LabelFrame(main_frame, text="配置", padding="10")
        config_frame.pack(fill=tk.X, pady=(0, 10))

        # API Key 配置
        api_frame = ttk.Frame(config_frame)
        api_frame.pack(fill=tk.X, pady=(0, 5))

        ttk.Label(api_frame, text="DeepSeek API Key:", style='Header.TLabel').pack(side=tk.LEFT)

        self.api_key_var = tk.StringVar(value=self.default_api_key)
        self.api_key_entry = ttk.Entry(api_frame, textvariable=self.api_key_var, width=50, show="*")
        self.api_key_entry.pack(side=tk.LEFT, padx=(10, 5))

        self.show_key_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(api_frame, text="显示", variable=self.show_key_var,
                        command=self.toggle_key_visibility).pack(side=tk.LEFT)

        ttk.Button(api_frame, text="重置为默认", command=self.reset_api_key).pack(side=tk.LEFT, padx=5)

        # 文件选择
        file_frame = ttk.Frame(config_frame)
        file_frame.pack(fill=tk.X, pady=5)

        ttk.Label(file_frame, text="题目文件:", style='Header.TLabel').pack(side=tk.LEFT)

        self.file_path_var = tk.StringVar(value="未选择文件")
        self.file_label = ttk.Label(file_frame, textvariable=self.file_path_var, width=60)
        self.file_label.pack(side=tk.LEFT, padx=(10, 5))

        ttk.Button(file_frame, text="浏览...", command=self.browse_file).pack(side=tk.LEFT, padx=5)
        ttk.Button(file_frame, text="加载", command=self.load_file).pack(side=tk.LEFT, padx=5)

        # ============ 中部内容区域（使用PanedWindow实现可调整大小） ============
        content_paned = ttk.PanedWindow(main_frame, orient=tk.HORIZONTAL)
        content_paned.pack(fill=tk.BOTH, expand=True, pady=10)

        # 左侧：题目列表
        left_frame = ttk.LabelFrame(content_paned, text="题目列表", padding="5")
        content_paned.add(left_frame, weight=1)

        # 题目列表（带滚动条）
        list_frame = ttk.Frame(left_frame)
        list_frame.pack(fill=tk.BOTH, expand=True)

        # 创建Treeview替代Listbox，支持更丰富的显示
        columns = ('序号', '状态', '问题')
        self.questions_tree = ttk.Treeview(list_frame, columns=columns, show='headings',
                                           selectmode='browse')
        self.questions_tree.heading('序号', text='#')
        self.questions_tree.heading('状态', text='状态')
        self.questions_tree.heading('问题', text='问题')
        self.questions_tree.column('序号', width=40, minwidth=40)
        self.questions_tree.column('状态', width=60, minwidth=60)
        self.questions_tree.column('问题', width=300, minwidth=200)

        scrollbar_y = ttk.Scrollbar(list_frame, orient=tk.VERTICAL,
                                    command=self.questions_tree.yview)
        self.questions_tree.configure(yscrollcommand=scrollbar_y.set)

        self.questions_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar_y.pack(side=tk.RIGHT, fill=tk.Y)

        self.questions_tree.bind('<<TreeviewSelect>>', self.on_question_select)
        self.questions_tree.bind('<Double-1>', self.on_question_double_click)

        # 题目统计和操作按钮
        bottom_left = ttk.Frame(left_frame)
        bottom_left.pack(fill=tk.X, pady=(5, 0))

        self.question_count_var = tk.StringVar(value="共 0 题")
        ttk.Label(bottom_left, textvariable=self.question_count_var,
                  style='Status.TLabel').pack(side=tk.LEFT)

        ttk.Button(bottom_left, text="处理选中", command=self.process_selected,
                   width=10).pack(side=tk.RIGHT, padx=2)

        # 右侧：SQL显示区域
        right_frame = ttk.LabelFrame(content_paned, text="生成的SQL（实时显示）", padding="5")
        content_paned.add(right_frame, weight=2)

        # 当前处理状态
        status_frame = ttk.Frame(right_frame)
        status_frame.pack(fill=tk.X, pady=(0, 5))

        self.current_question_var = tk.StringVar(value="等待处理...")
        self.current_question_label = ttk.Label(status_frame, textvariable=self.current_question_var,
                                                style='Processing.TLabel', wraplength=500)
        self.current_question_label.pack(side=tk.LEFT, fill=tk.X, expand=True)

        self.current_limit_var = tk.StringVar(value="")
        ttk.Label(status_frame, textvariable=self.current_limit_var,
                  style='Header.TLabel').pack(side=tk.RIGHT)

        # SQL文本框（带语法高亮效果）
        self.sql_text = scrolledtext.ScrolledText(right_frame, font=('Consolas', 11),
                                                  wrap=tk.WORD, height=15)
        self.sql_text.pack(fill=tk.BOTH, expand=True)

        # 配置SQL关键词颜色
        self.sql_text.tag_configure('keyword', foreground='#0000FF', font=('Consolas', 11, 'bold'))
        self.sql_text.tag_configure('function', foreground='#FF00FF')
        self.sql_text.tag_configure('string', foreground='#008000')
        self.sql_text.tag_configure('number', foreground='#FF8C00')
        self.sql_text.tag_configure('comment', foreground='#808080', font=('Consolas', 11, 'italic'))

        # SQL操作按钮
        sql_btn_frame = ttk.Frame(right_frame)
        sql_btn_frame.pack(fill=tk.X, pady=(5, 0))

        ttk.Button(sql_btn_frame, text="📋 复制SQL", command=self.copy_sql).pack(side=tk.LEFT, padx=2)
        ttk.Button(sql_btn_frame, text="🔍 格式化", command=self.format_sql).pack(side=tk.LEFT, padx=2)
        ttk.Button(sql_btn_frame, text="🗑️ 清空", command=self.clear_sql).pack(side=tk.LEFT, padx=2)

        # ============ 进度和控制区域 ============
        control_frame = ttk.Frame(main_frame)
        control_frame.pack(fill=tk.X, pady=(10, 0))

        # 进度条
        progress_frame = ttk.Frame(control_frame)
        progress_frame.pack(fill=tk.X, pady=(0, 10))

        self.progress_var = tk.DoubleVar(value=0)
        self.progress_bar = ttk.Progressbar(progress_frame, variable=self.progress_var,
                                            maximum=100, mode='determinate', length=400)
        self.progress_bar.pack(fill=tk.X, side=tk.LEFT, expand=True, padx=(0, 10))

        self.progress_label = ttk.Label(progress_frame, text="0/0 (0%)", width=15)
        self.progress_label.pack(side=tk.RIGHT)

        # 按钮区域
        button_frame = ttk.Frame(control_frame)
        button_frame.pack(fill=tk.X)

        self.start_btn = ttk.Button(button_frame, text="▶ 开始处理 (F5)",
                                    command=self.start_processing, width=15)
        self.start_btn.pack(side=tk.LEFT, padx=5)

        self.stop_btn = ttk.Button(button_frame, text="■ 停止 (Esc)",
                                   command=self.stop_processing, width=12, state=tk.DISABLED)
        self.stop_btn.pack(side=tk.LEFT, padx=5)

        ttk.Button(button_frame, text="💾 保存结果",
                   command=self.save_results, width=12).pack(side=tk.LEFT, padx=5)

        ttk.Button(button_frame, text="🧪 运行测试",
                   command=self.run_tests, width=12).pack(side=tk.LEFT, padx=5)

        # 单题测试
        ttk.Separator(button_frame, orient=tk.VERTICAL).pack(side=tk.LEFT, fill=tk.Y, padx=10)

        ttk.Label(button_frame, text="单题测试:").pack(side=tk.LEFT)
        self.single_question_var = tk.StringVar()
        self.single_question_entry = ttk.Entry(button_frame, textvariable=self.single_question_var,
                                               width=40)
        self.single_question_entry.pack(side=tk.LEFT, padx=5)
        self.single_question_entry.bind('<Return>', lambda e: self.process_single_question())

        ttk.Button(button_frame, text="生成", command=self.process_single_question,
                   width=6).pack(side=tk.LEFT, padx=2)

        # 状态栏
        self.status_var = tk.StringVar(value="就绪 - 请加载题目文件")
        status_bar = ttk.Label(control_frame, textvariable=self.status_var,
                               relief=tk.SUNKEN, anchor=tk.W)
        status_bar.pack(fill=tk.X, pady=(10, 0))

        # ============ 日志区域 ============
        log_frame = ttk.LabelFrame(main_frame, text="处理日志", padding="5")
        log_frame.pack(fill=tk.X, pady=(10, 0))

        self.log_text = scrolledtext.ScrolledText(log_frame, font=('Consolas', 9),
                                                  height=5, wrap=tk.WORD)
        self.log_text.pack(fill=tk.X)

        # 配置日志颜色
        self.log_text.tag_configure('success', foreground='green')
        self.log_text.tag_configure('error', foreground='red')
        self.log_text.tag_configure('info', foreground='blue')
        self.log_text.tag_configure('warning', foreground='orange')

    def process_messages(self):
        """处理消息队列（在主线程中运行）"""
        try:
            while True:
                msg = self.message_queue.get_nowait()
                msg_type = msg.get('type')

                if msg_type == 'log':
                    self._log(msg['message'], msg.get('tag'))
                elif msg_type == 'sql':
                    self._update_sql_display(msg['sql'], msg.get('question', ''))
                elif msg_type == 'progress':
                    self._update_progress(msg['current'], msg['total'])
                elif msg_type == 'status':
                    self.status_var.set(msg['message'])
                elif msg_type == 'tree_update':
                    self._update_tree_item(msg['index'], msg['status'])
                elif msg_type == 'current_question':
                    self.current_question_var.set(msg['question'])
                    self.current_limit_var.set(msg.get('limit_info', ''))
                elif msg_type == 'complete':
                    self._on_processing_complete(msg.get('success_count', 0), msg.get('total', 0))

        except queue.Empty:
            pass

        # 继续处理消息
        self.root.after(50, self.process_messages)

    def _log(self, message, tag=None):
        """添加日志（内部方法，在主线程调用）"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        self.log_text.insert(tk.END, f"[{timestamp}] ", 'info')
        self.log_text.insert(tk.END, f"{message}\n", tag)
        self.log_text.see(tk.END)

    def log(self, message, tag=None):
        """添加日志（线程安全）"""
        self.message_queue.put({'type': 'log', 'message': message, 'tag': tag})

    def _update_sql_display(self, sql, question=''):
        """更新SQL显示（内部方法）"""
        self.sql_text.delete(1.0, tk.END)
        if sql:
            self.sql_text.insert(tk.END, sql)
            self.highlight_sql()

    def update_sql_display(self, sql, question=''):
        """更新SQL显示（线程安全）"""
        self.message_queue.put({'type': 'sql', 'sql': sql, 'question': question})

    def _update_progress(self, current, total):
        """更新进度（内部方法）"""
        if total > 0:
            progress = current / total * 100
            self.progress_var.set(progress)
            self.progress_label.configure(text=f"{current}/{total} ({progress:.0f}%)")

    def update_progress(self, current, total):
        """更新进度（线程安全）"""
        self.message_queue.put({'type': 'progress', 'current': current, 'total': total})

    def _update_tree_item(self, index, status):
        """更新树形列表项（内部方法）"""
        items = self.questions_tree.get_children()
        if index < len(items):
            item = items[index]
            values = list(self.questions_tree.item(item, 'values'))
            values[1] = status
            self.questions_tree.item(item, values=values)

            # 根据状态设置行颜色
            if status == '✓':
                self.questions_tree.item(item, tags=('success',))
            elif status == '✗':
                self.questions_tree.item(item, tags=('error',))
            elif status == '...':
                self.questions_tree.item(item, tags=('processing',))

        # 配置标签颜色
        self.questions_tree.tag_configure('success', foreground='green')
        self.questions_tree.tag_configure('error', foreground='red')
        self.questions_tree.tag_configure('processing', foreground='blue')

    def update_tree_item(self, index, status):
        """更新树形列表项（线程安全）"""
        self.message_queue.put({'type': 'tree_update', 'index': index, 'status': status})

    def highlight_sql(self):
        """SQL语法高亮"""
        sql_keywords = ['SELECT', 'FROM', 'WHERE', 'JOIN', 'LEFT', 'RIGHT', 'INNER', 'OUTER',
                        'ON', 'AND', 'OR', 'NOT', 'IN', 'AS', 'ORDER', 'BY', 'GROUP', 'HAVING',
                        'LIMIT', 'OFFSET', 'UNION', 'ALL', 'DISTINCT', 'WITH', 'DESC', 'ASC',
                        'BETWEEN', 'LIKE', 'IS', 'NULL', 'CASE', 'WHEN', 'THEN', 'ELSE', 'END',
                        'CREATE', 'TABLE', 'INSERT', 'UPDATE', 'DELETE', 'INTO', 'VALUES']

        sql_functions = ['SUM', 'AVG', 'COUNT', 'MAX', 'MIN', 'COALESCE', 'NULLIF',
                         'DATE_FORMAT', 'TIMESTAMPDIFF', 'ROW_NUMBER', 'OVER', 'PARTITION',
                         'ROUND', 'CAST', 'CONVERT', 'IFNULL', 'DATE', 'HOUR']

        content = self.sql_text.get(1.0, tk.END)

        # 高亮关键词
        for keyword in sql_keywords:
            self._highlight_pattern(r'\b' + keyword + r'\b', 'keyword')

        # 高亮函数
        for func in sql_functions:
            self._highlight_pattern(r'\b' + func + r'\b', 'function')

        # 高亮字符串
        self._highlight_pattern(r"'[^']*'", 'string')

        # 高亮数字
        self._highlight_pattern(r'\b\d+\.?\d*\b', 'number')

        # 高亮注释
        self._highlight_pattern(r'--.*$', 'comment')

    def _highlight_pattern(self, pattern, tag):
        """高亮匹配的模式"""
        import re
        content = self.sql_text.get(1.0, tk.END)
        for match in re.finditer(pattern, content, re.IGNORECASE | re.MULTILINE):
            start_idx = f"1.0+{match.start()}c"
            end_idx = f"1.0+{match.end()}c"
            self.sql_text.tag_add(tag, start_idx, end_idx)

    def toggle_key_visibility(self):
        """切换API Key显示/隐藏"""
        if self.show_key_var.get():
            self.api_key_entry.configure(show="")
        else:
            self.api_key_entry.configure(show="*")

    def reset_api_key(self):
        """重置API Key为默认值"""
        self.api_key_var.set(self.default_api_key)
        self.log("API Key 已重置为默认值", 'info')

    def browse_file(self):
        """浏览并选择文件"""
        filetypes = [
            ("Excel文件", "*.xlsx *.xls"),
            ("所有文件", "*.*")
        ]
        filepath = filedialog.askopenfilename(
            title="选择题目文件",
            filetypes=filetypes
        )
        if filepath:
            self.file_path_var.set(filepath)
            self.input_file = filepath
            self.load_file()

    def load_file(self):
        """加载文件"""
        if not self.input_file:
            messagebox.showwarning("警告", "请先选择文件")
            return

        try:
            self.questions_df = pd.read_excel(self.input_file)

            # 清空树形列表
            for item in self.questions_tree.get_children():
                self.questions_tree.delete(item)

            self.results = []

            for i, row in self.questions_df.iterrows():
                question = str(row.iloc[0])
                display_question = question[:60] + "..." if len(question) > 60 else question

                self.questions_tree.insert('', tk.END, values=(i + 1, '待处理', display_question))
                self.results.append({
                    '问题': question,
                    '模型生成的SQL': '',
                    '状态': '待处理'
                })

            count = len(self.questions_df)
            self.question_count_var.set(f"共 {count} 题")
            self.log(f"成功加载 {count} 道题目", 'success')
            self.status_var.set(f"已加载 {count} 道题目，等待处理")

            # 重置进度
            self.progress_var.set(0)
            self.progress_label.configure(text=f"0/{count} (0%)")

        except Exception as e:
            messagebox.showerror("错误", f"加载文件失败: {str(e)}")
            self.log(f"加载失败: {str(e)}", 'error')

    def on_question_select(self, event):
        """选中题目时显示对应的SQL"""
        selection = self.questions_tree.selection()
        if selection:
            item = selection[0]
            idx = self.questions_tree.index(item)
            if idx < len(self.results):
                question = self.results[idx]['问题']
                sql = self.results[idx].get('模型生成的SQL', '')

                self.current_question_var.set(f"Q{idx + 1}: {question[:80]}...")
                self.current_limit_var.set(f"LIMIT: {detect_limit(question)}")

                self.sql_text.delete(1.0, tk.END)
                if sql:
                    self.sql_text.insert(tk.END, sql)
                    self.highlight_sql()
                else:
                    self.sql_text.insert(tk.END, "-- 尚未生成SQL\n-- 双击题目或点击\"处理选中\"按钮生成")

    def on_question_double_click(self, event):
        """双击题目时处理该题"""
        self.process_selected()

    def copy_sql(self):
        """复制SQL到剪贴板"""
        sql = self.sql_text.get(1.0, tk.END).strip()
        if sql and not sql.startswith('--'):
            self.root.clipboard_clear()
            self.root.clipboard_append(sql)
            self.log("SQL已复制到剪贴板", 'success')
        else:
            self.log("没有可复制的SQL", 'warning')

    def format_sql(self):
        """格式化SQL"""
        sql = self.sql_text.get(1.0, tk.END).strip()
        if sql and not sql.startswith('--'):
            # 简单格式化：在关键词前换行
            keywords = ['SELECT', 'FROM', 'WHERE', 'JOIN', 'LEFT JOIN', 'RIGHT JOIN',
                        'INNER JOIN', 'ON', 'AND', 'OR', 'ORDER BY', 'GROUP BY',
                        'HAVING', 'LIMIT', 'UNION', 'WITH']

            formatted = sql
            for kw in keywords:
                formatted = formatted.replace(f' {kw} ', f'\n{kw} ')

            self.sql_text.delete(1.0, tk.END)
            self.sql_text.insert(tk.END, formatted)
            self.highlight_sql()
            self.log("SQL已格式化", 'info')

    def clear_sql(self):
        """清空SQL显示"""
        self.sql_text.delete(1.0, tk.END)
        self.current_question_var.set("等待处理...")
        self.current_limit_var.set("")

    def start_processing(self):
        """开始处理所有题目"""
        if not self.results:
            messagebox.showwarning("警告", "请先加载题目文件")
            return

        if self.is_processing:
            return

        api_key = self.api_key_var.get().strip()
        if not api_key:
            messagebox.showerror("错误", "请输入API Key")
            return

        self.is_processing = True
        self.start_btn.configure(state=tk.DISABLED)
        self.stop_btn.configure(state=tk.NORMAL)

        # 在新线程中处理
        thread = threading.Thread(target=self.process_questions, args=(api_key,))
        thread.daemon = True
        thread.start()

    def process_questions(self, api_key):
        """处理所有问题（在后台线程中运行）"""
        try:
            generator = SQLGenerator(api_key)
            total = len(self.results)
            success_count = 0

            for i, result in enumerate(self.results):
                if not self.is_processing:
                    self.log("处理已停止", 'warning')
                    break

                question = result['问题']
                limit_val = detect_limit(question)

                # 更新当前处理状态
                self.message_queue.put({
                    'type': 'current_question',
                    'question': f"正在处理 Q{i + 1}: {question[:60]}...",
                    'limit_info': f"LIMIT: {limit_val}"
                })

                # 更新树形列表状态为处理中
                self.update_tree_item(i, '...')

                self.log(f"处理 Q{i + 1}/{total}: {question[:40]}...")
                self.message_queue.put({'type': 'status', 'message': f"正在处理 {i + 1}/{total}..."})

                try:
                    sql, success, error = generator.generate(question)
                    self.results[i]['模型生成的SQL'] = sql
                    self.results[i]['状态'] = '成功' if success else f'失败: {error}'

                    # 实时更新SQL显示
                    self.update_sql_display(sql, question)

                    # 更新树形列表状态
                    if success:
                        success_count += 1
                        self.update_tree_item(i, '✓')
                        self.log(f"  ✓ Q{i + 1} 完成 (LIMIT {limit_val})", 'success')
                    else:
                        self.update_tree_item(i, '✗')
                        self.log(f"  ✗ Q{i + 1} 失败: {error}", 'error')

                except Exception as e:
                    self.results[i]['状态'] = f'错误: {str(e)}'
                    self.update_tree_item(i, '✗')
                    self.log(f"  ✗ Q{i + 1} 错误: {str(e)}", 'error')

                # 更新进度
                self.update_progress(i + 1, total)

            # 处理完成
            self.message_queue.put({
                'type': 'complete',
                'success_count': success_count,
                'total': total
            })

        except Exception as e:
            self.log(f"处理错误: {str(e)}", 'error')

        finally:
            self.is_processing = False
            self.root.after(0, self.reset_buttons)

    def _on_processing_complete(self, success_count, total):
        """处理完成回调"""
        self.log(f"处理完成: {success_count}/{total} 成功 ({100 * success_count / total:.1f}%)", 'success')
        self.status_var.set(f"处理完成: {success_count}/{total} 成功")
        self.current_question_var.set("处理完成")

        if success_count == total:
            messagebox.showinfo("完成", f"所有 {total} 道题目处理完成！")
        else:
            messagebox.showwarning("完成", f"处理完成\n成功: {success_count}\n失败: {total - success_count}")

    def process_selected(self):
        """处理选中的题目"""
        selection = self.questions_tree.selection()
        if not selection:
            messagebox.showwarning("警告", "请先选择一道题目")
            return

        item = selection[0]
        idx = self.questions_tree.index(item)

        api_key = self.api_key_var.get().strip()
        if not api_key:
            messagebox.showerror("错误", "请输入API Key")
            return

        # 在新线程中处理
        thread = threading.Thread(target=self._process_single, args=(idx, api_key))
        thread.daemon = True
        thread.start()

    def _process_single(self, idx, api_key):
        """处理单个题目"""
        try:
            generator = SQLGenerator(api_key)
            question = self.results[idx]['问题']
            limit_val = detect_limit(question)

            self.message_queue.put({
                'type': 'current_question',
                'question': f"正在处理 Q{idx + 1}: {question[:60]}...",
                'limit_info': f"LIMIT: {limit_val}"
            })

            self.update_tree_item(idx, '...')
            self.log(f"处理 Q{idx + 1}: {question[:40]}...", 'info')

            sql, success, error = generator.generate(question)
            self.results[idx]['模型生成的SQL'] = sql
            self.results[idx]['状态'] = '成功' if success else f'失败: {error}'

            # 实时更新SQL显示
            self.update_sql_display(sql, question)

            if success:
                self.update_tree_item(idx, '✓')
                self.log(f"  ✓ Q{idx + 1} 完成", 'success')
            else:
                self.update_tree_item(idx, '✗')
                self.log(f"  ✗ Q{idx + 1} 失败: {error}", 'error')

        except Exception as e:
            self.update_tree_item(idx, '✗')
            self.log(f"错误: {str(e)}", 'error')

    def process_single_question(self):
        """处理单个输入的问题"""
        question = self.single_question_var.get().strip()
        if not question:
            messagebox.showwarning("警告", "请输入问题")
            return

        api_key = self.api_key_var.get().strip()
        if not api_key:
            messagebox.showerror("错误", "请输入API Key")
            return

        # 在新线程中处理
        thread = threading.Thread(target=self._process_single_input, args=(question, api_key))
        thread.daemon = True
        thread.start()

    def _process_single_input(self, question, api_key):
        """处理单个输入的问题"""
        try:
            generator = SQLGenerator(api_key)
            limit_val = detect_limit(question)

            self.message_queue.put({
                'type': 'current_question',
                'question': f"单题测试: {question[:60]}...",
                'limit_info': f"LIMIT: {limit_val}"
            })

            self.log(f"单题测试: {question[:40]}...", 'info')

            sql, success, error = generator.generate(question)

            # 实时更新SQL显示
            self.update_sql_display(sql, question)

            if success:
                self.log(f"  ✓ 完成 (LIMIT {limit_val})", 'success')
            else:
                self.log(f"  ✗ 失败: {error}", 'error')

        except Exception as e:
            self.log(f"错误: {str(e)}", 'error')

    def reset_buttons(self):
        """重置按钮状态"""
        self.start_btn.configure(state=tk.NORMAL)
        self.stop_btn.configure(state=tk.DISABLED)

    def stop_processing(self):
        """停止处理"""
        self.is_processing = False
        self.log("正在停止处理...", 'warning')
        self.status_var.set("已停止")

    def save_results(self):
        """保存结果"""
        if not self.results:
            messagebox.showwarning("警告", "没有可保存的结果")
            return

        # 检查是否有生成的SQL
        has_sql = any(r.get('模型生成的SQL') for r in self.results)
        if not has_sql:
            messagebox.showwarning("警告", "尚未生成任何SQL，请先处理题目")
            return

        filepath = filedialog.asksaveasfilename(
            title="保存结果",
            defaultextension=".xlsx",
            filetypes=[("Excel文件", "*.xlsx"), ("所有文件", "*.*")],
            initialfile=f"result_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
        )

        if filepath:
            try:
                # 只保存问题和SQL两列
                df = pd.DataFrame([{
                    '问题': r['问题'],
                    '模型生成的SQL': r['模型生成的SQL']
                } for r in self.results])
                df.to_excel(filepath, index=False)
                self.log(f"结果已保存到: {filepath}", 'success')
                messagebox.showinfo("成功", f"结果已保存到:\n{filepath}")
            except Exception as e:
                messagebox.showerror("错误", f"保存失败: {str(e)}")

    def run_tests(self):
        """运行测试"""
        self.log("=" * 40, 'info')
        self.log("开始运行测试...", 'info')

        # LIMIT检测测试
        test_questions = [
            ("商河恒泰24-25供热季燃气用量", 1),
            ("2024-2025供暖季商河恒泰热源厂各月总燃气用量是多少？", 50),
            ("商河2024-2025采暖季热网热单耗是多少？", 1),
            ("24-25供热季居民换热站的热单耗最高的是哪几个站？", 5),
            ("2024-2025供暖季商河恒泰热源厂所有热泵的用气量分别是多少？", 50),
        ]

        all_pass = True
        self.log("LIMIT检测测试:", 'info')
        for q, expected in test_questions:
            result = detect_limit(q)
            status = "✓" if result == expected else "✗"
            tag = 'success' if result == expected else 'error'
            if result != expected:
                all_pass = False
            self.log(f"  {status} LIMIT {result} (期望 {expected}): {q[:30]}...", tag)

        # 模板匹配测试
        self.log("模板匹配测试:", 'info')
        template_tests = [
            ("商河恒泰24-25供热季燃气用量", "总燃气用量"),
            ("商河2024-2025采暖季热网热单耗是多少？", "热网热单耗"),
            ("2024-2025供暖季商河热网损失率是多少？", "网损率_整季"),
        ]

        for q, expected in template_tests:
            result = get_direct_template(q)
            status = "✓" if result == expected else "✗"
            tag = 'success' if result == expected else 'error'
            if result != expected:
                all_pass = False
            self.log(f"  {status} 模板 '{result}' (期望 '{expected}')", tag)

        self.log("=" * 40, 'info')
        if all_pass:
            self.log("所有测试通过! ✓", 'success')
            messagebox.showinfo("测试结果", "所有测试通过!")
        else:
            self.log("部分测试失败 ✗", 'error')
            messagebox.showwarning("测试结果", "部分测试失败，请查看日志")

    def show_help(self):
        """显示帮助信息"""
        help_text = """
Text-to-SQL 供热领域智能SQL生成系统 v5

使用说明:
1. 输入 DeepSeek API Key（默认已填写）
2. 点击"浏览"选择题目Excel文件
3. 点击"加载"加载题目
4. 点击"开始处理"开始生成SQL
5. 处理过程中SQL会实时显示
6. 处理完成后点击"保存结果"

快捷键:
- Ctrl+O: 打开文件
- Ctrl+S: 保存结果
- F5: 开始处理
- F6: 处理选中题目
- F7: 运行测试
- Esc: 停止处理
- 双击题目: 处理该题

功能特性:
- 实时显示生成的SQL
- SQL语法高亮
- 支持单题测试
- 支持复制和格式化SQL

注意事项:
- 确保网络连接正常
- 每道题处理时间约10-30秒
        """
        messagebox.showinfo("使用说明", help_text)

    def show_about(self):
        """显示关于信息"""
        about_text = """
Text-to-SQL 供热领域智能SQL生成系统

版本: v5.0 (GUI优化版)
基于: DeepSeek Reasoner 模型

主要特性:
• 实时SQL显示
• SQL语法高亮
• 支持25种供热领域查询
• 智能LIMIT值检测
• 标准模板匹配

开发用于供热领域Text-to-SQL算法竞赛
        """
        messagebox.showinfo("关于", about_text)


def main():
    """主函数"""
    root = tk.Tk()

    # 设置图标（如果有的话）
    try:
        root.iconbitmap('icon.ico')
    except:
        pass

    app = Text2SQLApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()