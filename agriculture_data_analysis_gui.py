import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import sqlite3
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
from datetime import datetime
import os
import numpy as np

plt.rcParams['font.sans-serif'] = ['SimHei', 'Microsoft YaHei', 'Arial Unicode MS']
plt.rcParams['axes.unicode_minus'] = False

class AgricultureDatabase:
    def __init__(self, db_file='agriculture_data.db'):
        self.db_file = db_file
        self.init_database()
    
    def get_connection(self):
        return sqlite3.connect(self.db_file)
    
    def init_database(self):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS agriculture_data (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                product_name TEXT NOT NULL,
                entry_date TEXT NOT NULL,
                production REAL NOT NULL,
                price REAL NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(product_name, entry_date, production, price)
            )
        ''')
        conn.commit()
        conn.close()
    
    def insert_data(self, product_name, entry_date, production, price):
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute('''
                INSERT OR IGNORE INTO agriculture_data (product_name, entry_date, production, price)
                VALUES (?, ?, ?, ?)
            ''', (product_name, entry_date, production, price))
            conn.commit()
            inserted = cursor.rowcount > 0
            conn.close()
            return inserted, "数据录入成功" if inserted else "数据已存在"
        except Exception as e:
            return False, f"录入失败: {str(e)}"
    
    def batch_insert(self, data_list):
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            success_count = 0
            duplicate_count = 0
            for item in data_list:
                cursor.execute('''
                    INSERT OR IGNORE INTO agriculture_data (product_name, entry_date, production, price)
                    VALUES (?, ?, ?, ?)
                ''', (item['product_name'], item['entry_date'], item['production'], item['price']))
                if cursor.rowcount > 0:
                    success_count += 1
                else:
                    duplicate_count += 1
            conn.commit()
            conn.close()
            return True, f"批量录入完成: 成功{success_count}条, 重复{duplicate_count}条"
        except Exception as e:
            return False, f"批量录入失败: {str(e)}"
    
    def get_all_data(self):
        conn = self.get_connection()
        df = pd.read_sql_query('''
            SELECT id, product_name as 农产品名称, entry_date as 录入日期,
                   production as 产量, price as 价格
            FROM agriculture_data ORDER BY entry_date DESC, id DESC
        ''', conn)
        conn.close()
        return df
    
    def get_data_by_id(self, data_id):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM agriculture_data WHERE id = ?', (data_id,))
        row = cursor.fetchone()
        conn.close()
        if row:
            return {
                'id': row[0],
                'product_name': row[1],
                'entry_date': row[2],
                'production': row[3],
                'price': row[4]
            }
        return None
    
    def update_data(self, data_id, product_name, entry_date, production, price):
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute('''
                UPDATE agriculture_data 
                SET product_name=?, entry_date=?, production=?, price=?
                WHERE id=?
            ''', (product_name, entry_date, production, price, data_id))
            conn.commit()
            updated = cursor.rowcount > 0
            conn.close()
            return updated, "更新成功" if updated else "更新失败"
        except Exception as e:
            return False, f"更新失败: {str(e)}"
    
    def delete_data(self, data_id):
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute('DELETE FROM agriculture_data WHERE id = ?', (data_id,))
            conn.commit()
            deleted = cursor.rowcount > 0
            conn.close()
            return deleted, "删除成功" if deleted else "删除失败"
        except Exception as e:
            return False, f"删除失败: {str(e)}"
    
    def delete_all_data(self):
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute('DELETE FROM agriculture_data')
            conn.commit()
            conn.close()
            return True, "所有数据已清空"
        except Exception as e:
            return False, f"清空失败: {str(e)}"
    
    def get_statistics(self):
        df = self.get_all_data()
        if df.empty:
            return None
        stats = {
            'total_records': len(df),
            'total_production': df['产量'].sum(),
            'avg_production': df['产量'].mean(),
            'max_production': df['产量'].max(),
            'min_production': df['产量'].min(),
            'total_price': df['价格'].sum(),
            'avg_price': df['价格'].mean(),
            'max_price': df['价格'].max(),
            'min_price': df['价格'].min(),
            'unique_products': df['农产品名称'].nunique()
        }
        return stats

class DataCleaner:
    @staticmethod
    def remove_duplicates(df):
        if df.empty:
            return df, 0
        original_count = len(df)
        df_cleaned = df.drop_duplicates(subset=['农产品名称', '录入日期', '产量', '价格'], keep='first')
        removed_count = original_count - len(df_cleaned)
        return df_cleaned, removed_count
    
    @staticmethod
    def detect_outliers(df, column, method='iqr', threshold=1.5):
        if df.empty or column not in df.columns:
            return []
        data = df[column].dropna()
        if len(data) < 4:
            return []
        
        if method == 'iqr':
            Q1 = data.quantile(0.25)
            Q3 = data.quantile(0.75)
            IQR = Q3 - Q1
            lower_bound = Q1 - threshold * IQR
            upper_bound = Q3 + threshold * IQR
            outliers = df[(data < lower_bound) | (data > upper_bound)].index.tolist()
        elif method == 'zscore':
            mean = data.mean()
            std = data.std()
            if std == 0:
                return []
            z_scores = np.abs((data - mean) / std)
            outliers = df[z_scores > threshold].index.tolist()
        else:
            outliers = []
        
        return outliers
    
    @staticmethod
    def filter_by_range(df, column, min_val, max_val):
        if df.empty or column not in df.columns:
            return df
        return df[(df[column] >= min_val) & (df[column] <= max_val)]
    
    @staticmethod
    def get_product_summary(df):
        if df.empty:
            return pd.DataFrame()
        summary = df.groupby('农产品名称').agg({
            '产量': ['sum', 'mean', 'max', 'min', 'count'],
            '价格': ['sum', 'mean', 'max', 'min']
        }).round(2)
        summary.columns = ['产量总计', '产量平均', '产量最大', '产量最小', '记录数',
                           '价格总计', '价格平均', '价格最大', '价格最小']
        return summary

class ChartVisualizer:
    @staticmethod
    def create_bar_chart(df, title, y_column, y_label, color='#1f77b4'):
        fig = Figure(figsize=(10, 6), dpi=100)
        ax = fig.add_subplot(111)
        
        if df.empty:
            ax.text(0.5, 0.5, '暂无数据', ha='center', va='center', fontsize=16, transform=ax.transAxes)
            ax.set_title(title)
            return fig
        
        x_labels = [f"{name}\n({date})" for name, date in zip(df['农产品名称'], df['录入日期'])]
        x_positions = range(len(x_labels))
        
        bars = ax.bar(x_positions, df[y_column], color=color, alpha=0.7, edgecolor='black')
        
        ax.set_xlabel('农产品名称 (录入日期)', fontsize=11)
        ax.set_ylabel(y_label, fontsize=11)
        ax.set_title(title, fontsize=14, fontweight='bold')
        ax.set_xticks(x_positions)
        ax.set_xticklabels(x_labels, rotation=45, ha='right', fontsize=9)
        ax.grid(axis='y', linestyle='--', alpha=0.7)
        
        for bar in bars:
            height = bar.get_height()
            ax.text(bar.get_x() + bar.get_width()/2., height,
                   f'{height:.2f}',
                   ha='center', va='bottom', fontsize=9)
        
        fig.tight_layout()
        return fig
    
    @staticmethod
    def create_line_chart(df, title):
        fig = Figure(figsize=(12, 6), dpi=100)
        ax1 = fig.add_subplot(111)
        ax2 = ax1.twinx()
        
        if df.empty:
            ax1.text(0.5, 0.5, '暂无数据', ha='center', va='center', fontsize=16, transform=ax1.transAxes)
            ax1.set_title(title)
            return fig
        
        df_sorted = df.sort_values('录入日期')
        x_labels = df_sorted['录入日期'].tolist()
        x_positions = range(len(x_labels))
        
        line1 = ax1.plot(x_positions, df_sorted['产量'], 'o-', color='#1f77b4', 
                        linewidth=2, markersize=8, label='产量')
        ax1.set_xlabel('录入日期', fontsize=11)
        ax1.set_ylabel('产量 (吨)', fontsize=11, color='#1f77b4')
        ax1.tick_params(axis='y', labelcolor='#1f77b4')
        ax1.grid(True, linestyle='--', alpha=0.7)
        
        line2 = ax2.plot(x_positions, df_sorted['价格'], 's-', color='#ff7f0e',
                        linewidth=2, markersize=8, label='价格')
        ax2.set_ylabel('价格 (元/公斤)', fontsize=11, color='#ff7f0e')
        ax2.tick_params(axis='y', labelcolor='#ff7f0e')
        
        ax1.set_xticks(x_positions)
        ax1.set_xticklabels(x_labels, rotation=45, ha='right', fontsize=9)
        ax1.set_title(title, fontsize=14, fontweight='bold')
        
        lines = line1 + line2
        labels = [l.get_label() for l in lines]
        ax1.legend(lines, labels, loc='upper left')
        
        for i, (p, pr) in enumerate(zip(df_sorted['产量'], df_sorted['价格'])):
            ax1.text(i, p, f'{p:.1f}', ha='center', va='bottom', fontsize=8, color='#1f77b4')
            ax2.text(i, pr, f'{pr:.1f}', ha='center', va='bottom', fontsize=8, color='#ff7f0e')
        
        fig.tight_layout()
        return fig
    
    @staticmethod
    def create_pie_chart(df, title, column, labels_column):
        fig = Figure(figsize=(8, 8), dpi=100)
        ax = fig.add_subplot(111)
        
        if df.empty:
            ax.text(0.5, 0.5, '暂无数据', ha='center', va='center', fontsize=16, transform=ax.transAxes)
            ax.set_title(title)
            return fig
        
        summary = df.groupby(labels_column)[column].sum()
        
        colors = plt.cm.Set3(np.linspace(0, 1, len(summary)))
        explode = [0.05] * len(summary)
        
        wedges, texts, autotexts = ax.pie(
            summary.values,
            labels=summary.index,
            autopct='%1.1f%%',
            startangle=90,
            colors=colors,
            explode=explode,
            shadow=True
        )
        
        ax.set_title(title, fontsize=14, fontweight='bold')
        ax.axis('equal')
        
        plt.setp(texts, fontsize=10)
        plt.setp(autotexts, fontsize=10, weight='bold')
        
        fig.tight_layout()
        return fig
    
    @staticmethod
    def create_comparison_chart(df, title):
        fig = Figure(figsize=(12, 8), dpi=100)
        
        if df.empty:
            ax = fig.add_subplot(111)
            ax.text(0.5, 0.5, '暂无数据', ha='center', va='center', fontsize=16, transform=ax.transAxes)
            ax.set_title(title)
            return fig
        
        ax1 = fig.add_subplot(211)
        ax2 = fig.add_subplot(212)
        
        x_labels = [f"{name}\n({date})" for name, date in zip(df['农产品名称'], df['录入日期'])]
        x_positions = range(len(x_labels))
        
        bars1 = ax1.bar(x_positions, df['产量'], color='#1f77b4', alpha=0.7, edgecolor='black')
        ax1.set_ylabel('产量 (吨)', fontsize=11)
        ax1.set_title('农产品产量柱状图', fontsize=12, fontweight='bold')
        ax1.set_xticks(x_positions)
        ax1.set_xticklabels(x_labels, rotation=45, ha='right', fontsize=9)
        ax1.grid(axis='y', linestyle='--', alpha=0.7)
        
        for bar in bars1:
            height = bar.get_height()
            ax1.text(bar.get_x() + bar.get_width()/2., height,
                   f'{height:.2f}', ha='center', va='bottom', fontsize=9)
        
        bars2 = ax2.bar(x_positions, df['价格'], color='#ff7f0e', alpha=0.7, edgecolor='black')
        ax2.set_xlabel('农产品名称 (录入日期)', fontsize=11)
        ax2.set_ylabel('价格 (元/公斤)', fontsize=11)
        ax2.set_title('农产品价格柱状图', fontsize=12, fontweight='bold')
        ax2.set_xticks(x_positions)
        ax2.set_xticklabels(x_labels, rotation=45, ha='right', fontsize=9)
        ax2.grid(axis='y', linestyle='--', alpha=0.7)
        
        for bar in bars2:
            height = bar.get_height()
            ax2.text(bar.get_x() + bar.get_width()/2., height,
                   f'{height:.2f}', ha='center', va='bottom', fontsize=9)
        
        fig.suptitle(title, fontsize=14, fontweight='bold')
        fig.tight_layout()
        return fig

class AgricultureDataGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("农产品产销数据可视化分析系统 v2.0")
        self.root.geometry("1200x800")
        self.root.minsize(1000, 700)
        
        self.db = AgricultureDatabase()
        self.current_df = pd.DataFrame()
        
        self.create_menu()
        self.create_main_layout()
        self.refresh_data()
    
    def create_menu(self):
        menubar = tk.Menu(self.root)
        self.root.config(menu=menubar)
        
        file_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="文件", menu=file_menu)
        file_menu.add_command(label="导入Excel数据", command=self.import_from_excel)
        file_menu.add_command(label="导出数据到Excel", command=self.export_to_excel)
        file_menu.add_separator()
        file_menu.add_command(label="清空所有数据", command=self.clear_all_data)
        file_menu.add_separator()
        file_menu.add_command(label="退出", command=self.root.quit)
        
        help_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="帮助", menu=help_menu)
        help_menu.add_command(label="关于", command=self.show_about)
    
    def create_main_layout(self):
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        notebook = ttk.Notebook(main_frame)
        notebook.pack(fill=tk.BOTH, expand=True)
        
        self.tab_input = self.create_input_tab(notebook)
        notebook.add(self.tab_input, text="数据录入")
        
        self.tab_data = self.create_data_tab(notebook)
        notebook.add(self.tab_data, text="数据管理")
        
        self.tab_clean = self.create_clean_tab(notebook)
        notebook.add(self.tab_clean, text="数据整理")
        
        self.tab_visual = self.create_visual_tab(notebook)
        notebook.add(self.tab_visual, text="数据可视化")
        
        self.tab_stats = self.create_stats_tab(notebook)
        notebook.add(self.tab_stats, text="统计分析")
    
    def create_input_tab(self, parent):
        frame = ttk.Frame(parent, padding="20")
        
        input_frame = ttk.LabelFrame(frame, text="单条数据录入", padding="15")
        input_frame.pack(fill=tk.X, pady=10)
        
        ttk.Label(input_frame, text="农产品名称:").grid(row=0, column=0, sticky=tk.W, pady=5)
        self.entry_name = ttk.Entry(input_frame, width=30)
        self.entry_name.grid(row=0, column=1, pady=5, padx=5)
        
        ttk.Label(input_frame, text="录入日期:").grid(row=0, column=2, sticky=tk.W, pady=5)
        self.entry_date = ttk.Entry(input_frame, width=20)
        self.entry_date.insert(0, datetime.now().strftime('%Y-%m-%d'))
        self.entry_date.grid(row=0, column=3, pady=5, padx=5)
        
        ttk.Label(input_frame, text="产量(吨):").grid(row=1, column=0, sticky=tk.W, pady=5)
        self.entry_production = ttk.Entry(input_frame, width=30)
        self.entry_production.grid(row=1, column=1, pady=5, padx=5)
        
        ttk.Label(input_frame, text="价格(元/公斤):").grid(row=1, column=2, sticky=tk.W, pady=5)
        self.entry_price = ttk.Entry(input_frame, width=20)
        self.entry_price.grid(row=1, column=3, pady=5, padx=5)
        
        btn_frame = ttk.Frame(input_frame)
        btn_frame.grid(row=2, column=0, columnspan=4, pady=15)
        
        ttk.Button(btn_frame, text="录入数据", command=self.insert_single_data).pack(side=tk.LEFT, padx=10)
        ttk.Button(btn_frame, text="清空表单", command=self.clear_input_form).pack(side=tk.LEFT, padx=10)
        
        quick_frame = ttk.LabelFrame(frame, text="快速录入模板", padding="15")
        quick_frame.pack(fill=tk.X, pady=10)
        
        self.quick_products = ["小麦", "玉米", "水稻", "大豆", "棉花", "花生", "油菜籽", "蔬菜", "水果"]
        self.selected_product = tk.StringVar()
        
        product_frame = ttk.Frame(quick_frame)
        product_frame.pack(fill=tk.X, pady=5)
        
        ttk.Label(product_frame, text="选择农产品:").pack(side=tk.LEFT)
        self.product_combo = ttk.Combobox(product_frame, textvariable=self.selected_product, 
                                           values=self.quick_products, width=20, state='readonly')
        self.product_combo.pack(side=tk.LEFT, padx=10)
        
        ttk.Label(product_frame, text="产量(吨):").pack(side=tk.LEFT, padx=(20, 0))
        self.quick_production = ttk.Entry(product_frame, width=15)
        self.quick_production.pack(side=tk.LEFT, padx=5)
        
        ttk.Label(product_frame, text="价格(元/公斤):").pack(side=tk.LEFT, padx=(20, 0))
        self.quick_price = ttk.Entry(product_frame, width=15)
        self.quick_price.pack(side=tk.LEFT, padx=5)
        
        ttk.Button(product_frame, text="快速录入", command=self.quick_insert).pack(side=tk.LEFT, padx=20)
        
        return frame
    
    def create_data_tab(self, parent):
        frame = ttk.Frame(parent, padding="10")
        
        toolbar = ttk.Frame(frame)
        toolbar.pack(fill=tk.X, pady=5)
        
        ttk.Button(toolbar, text="刷新数据", command=self.refresh_data).pack(side=tk.LEFT, padx=5)
        ttk.Button(toolbar, text="删除选中", command=self.delete_selected).pack(side=tk.LEFT, padx=5)
        ttk.Button(toolbar, text="编辑选中", command=self.edit_selected).pack(side=tk.LEFT, padx=5)
        
        search_frame = ttk.LabelFrame(toolbar, text="搜索", padding="5")
        search_frame.pack(side=tk.RIGHT, padx=10)
        
        ttk.Label(search_frame, text="按名称:").pack(side=tk.LEFT)
        self.search_entry = ttk.Entry(search_frame, width=15)
        self.search_entry.pack(side=tk.LEFT, padx=5)
        ttk.Button(search_frame, text="搜索", command=self.search_data).pack(side=tk.LEFT)
        ttk.Button(search_frame, text="重置", command=self.refresh_data).pack(side=tk.LEFT, padx=5)
        
        tree_frame = ttk.Frame(frame)
        tree_frame.pack(fill=tk.BOTH, expand=True, pady=10)
        
        columns = ('id', 'product_name', 'entry_date', 'production', 'price')
        self.tree = ttk.Treeview(tree_frame, columns=columns, show='headings', selectmode='browse')
        
        self.tree.heading('id', text='ID')
        self.tree.heading('product_name', text='农产品名称')
        self.tree.heading('entry_date', text='录入日期')
        self.tree.heading('production', text='产量(吨)')
        self.tree.heading('price', text='价格(元/公斤)')
        
        self.tree.column('id', width=50, anchor=tk.CENTER)
        self.tree.column('product_name', width=150, anchor=tk.CENTER)
        self.tree.column('entry_date', width=120, anchor=tk.CENTER)
        self.tree.column('production', width=100, anchor=tk.E)
        self.tree.column('price', width=120, anchor=tk.E)
        
        scrollbar_y = ttk.Scrollbar(tree_frame, orient=tk.VERTICAL, command=self.tree.yview)
        scrollbar_x = ttk.Scrollbar(tree_frame, orient=tk.HORIZONTAL, command=self.tree.xview)
        self.tree.configure(yscrollcommand=scrollbar_y.set, xscrollcommand=scrollbar_x.set)
        
        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar_y.pack(side=tk.RIGHT, fill=tk.Y)
        
        self.tree.bind('<Double-1>', lambda e: self.edit_selected())
        
        return frame
    
    def create_clean_tab(self, parent):
        frame = ttk.Frame(parent, padding="10")
        
        notebook_clean = ttk.Notebook(frame)
        notebook_clean.pack(fill=tk.BOTH, expand=True)
        
        dedup_frame = ttk.Frame(notebook_clean, padding="10")
        notebook_clean.add(dedup_frame, text="数据去重")
        
        ttk.Label(dedup_frame, text="数据去重功能", font=('Arial', 12, 'bold')).pack(pady=10)
        ttk.Label(dedup_frame, text="检测并删除重复的数据记录（相同农产品名称、日期、产量和价格）").pack(pady=5)
        
        ttk.Button(dedup_frame, text="检测重复数据", command=self.detect_duplicates).pack(pady=10)
        
        self.duplicate_label = ttk.Label(dedup_frame, text="", foreground='red')
        self.duplicate_label.pack(pady=5)
        
        ttk.Button(dedup_frame, text="删除所有重复数据", command=self.remove_duplicates).pack(pady=10)
        
        outlier_frame = ttk.Frame(notebook_clean, padding="10")
        notebook_clean.add(outlier_frame, text="异常值检测")
        
        ttk.Label(outlier_frame, text="异常值检测方法:", font=('Arial', 10, 'bold')).pack(pady=5)
        
        self.outlier_method = tk.StringVar(value='iqr')
        method_frame = ttk.Frame(outlier_frame)
        method_frame.pack(pady=5)
        ttk.Radiobutton(method_frame, text="IQR方法", variable=self.outlier_method, value='iqr').pack(side=tk.LEFT, padx=10)
        ttk.Radiobutton(method_frame, text="Z-score方法", variable=self.outlier_method, value='zscore').pack(side=tk.LEFT, padx=10)
        
        ttk.Label(outlier_frame, text="检测字段:").pack(pady=5)
        self.outlier_column = tk.StringVar(value='产量')
        column_frame = ttk.Frame(outlier_frame)
        column_frame.pack(pady=5)
        ttk.Radiobutton(column_frame, text="产量", variable=self.outlier_column, value='产量').pack(side=tk.LEFT, padx=10)
        ttk.Radiobutton(column_frame, text="价格", variable=self.outlier_column, value='价格').pack(side=tk.LEFT, padx=10)
        
        ttk.Button(outlier_frame, text="检测异常值", command=self.detect_outliers).pack(pady=10)
        
        self.outlier_label = ttk.Label(outlier_frame, text="", foreground='red')
        self.outlier_label.pack(pady=5)
        
        filter_frame = ttk.Frame(notebook_clean, padding="10")
        notebook_clean.add(filter_frame, text="数据筛选")
        
        ttk.Label(filter_frame, text="按范围筛选数据", font=('Arial', 12, 'bold')).pack(pady=10)
        
        filter_col_frame = ttk.Frame(filter_frame)
        filter_col_frame.pack(pady=5)
        ttk.Label(filter_col_frame, text="筛选字段:").pack(side=tk.LEFT)
        self.filter_column = ttk.Combobox(filter_col_frame, values=['产量', '价格'], state='readonly', width=10)
        self.filter_column.current(0)
        self.filter_column.pack(side=tk.LEFT, padx=10)
        
        range_frame = ttk.Frame(filter_frame)
        range_frame.pack(pady=10)
        ttk.Label(range_frame, text="最小值:").pack(side=tk.LEFT)
        self.filter_min = ttk.Entry(range_frame, width=10)
        self.filter_min.pack(side=tk.LEFT, padx=5)
        ttk.Label(range_frame, text="最大值:").pack(side=tk.LEFT, padx=(10, 0))
        self.filter_max = ttk.Entry(range_frame, width=10)
        self.filter_max.pack(side=tk.LEFT, padx=5)
        
        ttk.Button(filter_frame, text="应用筛选", command=self.apply_filter).pack(pady=10)
        ttk.Button(filter_frame, text="重置筛选", command=self.refresh_data).pack(pady=5)
        
        return frame
    
    def create_visual_tab(self, parent):
        frame = ttk.Frame(parent, padding="10")
        
        control_frame = ttk.LabelFrame(frame, text="图表类型选择", padding="10")
        control_frame.pack(fill=tk.X, pady=5)
        
        chart_types = [
            ("产量柱状图", "bar_production"),
            ("价格柱状图", "bar_price"),
            ("产量价格对比图", "comparison"),
            ("产量价格趋势折线图", "line"),
            ("产量占比饼图", "pie_production"),
            ("价格占比饼图", "pie_price")
        ]
        
        self.chart_var = tk.StringVar(value='bar_production')
        
        btn_frame = ttk.Frame(control_frame)
        btn_frame.pack(fill=tk.X)
        
        for i, (text, value) in enumerate(chart_types):
            ttk.Radiobutton(btn_frame, text=text, variable=self.chart_var, 
                           value=value, command=self.update_chart).grid(row=i//3, column=i%3, padx=10, pady=5, sticky=tk.W)
        
        self.chart_frame = ttk.Frame(frame)
        self.chart_frame.pack(fill=tk.BOTH, expand=True, pady=10)
        
        self.current_canvas = None
        
        return frame
    
    def create_stats_tab(self, parent):
        frame = ttk.Frame(parent, padding="10")
        
        info_frame = ttk.LabelFrame(frame, text="数据概览", padding="10")
        info_frame.pack(fill=tk.X, pady=5)
        
        self.stats_text = tk.Text(info_frame, height=8, width=80)
        self.stats_text.pack(fill=tk.X)
        
        summary_frame = ttk.LabelFrame(frame, text="按农产品汇总", padding="10")
        summary_frame.pack(fill=tk.BOTH, expand=True, pady=5)
        
        columns = ('product', 'count', 'prod_sum', 'prod_avg', 'prod_max', 'prod_min',
                  'price_sum', 'price_avg', 'price_max', 'price_min')
        self.summary_tree = ttk.Treeview(summary_frame, columns=columns, show='headings')
        
        headings = [('农产品名称', 100), ('记录数', 60), 
                   ('产量总计', 80), ('产量平均', 80), ('产量最大', 80), ('产量最小', 80),
                   ('价格总计', 80), ('价格平均', 80), ('价格最大', 80), ('价格最小', 80)]
        
        for col, (heading, width) in zip(columns, headings):
            self.summary_tree.heading(col, text=heading)
            self.summary_tree.column(col, width=width, anchor=tk.CENTER)
        
        scrollbar = ttk.Scrollbar(summary_frame, orient=tk.VERTICAL, command=self.summary_tree.yview)
        self.summary_tree.configure(yscrollcommand=scrollbar.set)
        
        self.summary_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        return frame
    
    def refresh_data(self):
        self.current_df = self.db.get_all_data()
        self.update_treeview()
        self.update_statistics()
        self.update_chart()
    
    def update_treeview(self):
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        for _, row in self.current_df.iterrows():
            self.tree.insert('', tk.END, values=(
                row['id'],
                row['农产品名称'],
                row['录入日期'],
                f"{row['产量']:.2f}",
                f"{row['价格']:.2f}"
            ))
    
    def update_statistics(self):
        stats = self.db.get_statistics()
        
        self.stats_text.delete(1.0, tk.END)
        
        if stats:
            stats_info = f"""
数据统计概览:
═══════════════════════════════════════
总记录数: {stats['total_records']} 条
农产品种类: {stats['unique_products']} 种

产量统计 (吨):
  总计: {stats['total_production']:.2f}
  平均: {stats['avg_production']:.2f}
  最大: {stats['max_production']:.2f}
  最小: {stats['min_production']:.2f}

价格统计 (元/公斤):
  总计: {stats['total_price']:.2f}
  平均: {stats['avg_price']:.2f}
  最大: {stats['max_price']:.2f}
  最小: {stats['min_price']:.2f}
═══════════════════════════════════════
"""
            self.stats_text.insert(tk.END, stats_info)
        
        for item in self.summary_tree.get_children():
            self.summary_tree.delete(item)
        
        if not self.current_df.empty:
            summary = DataCleaner.get_product_summary(self.current_df)
            for product, row in summary.iterrows():
                self.summary_tree.insert('', tk.END, values=(
                    product,
                    int(row['记录数']),
                    f"{row['产量总计']:.2f}",
                    f"{row['产量平均']:.2f}",
                    f"{row['产量最大']:.2f}",
                    f"{row['产量最小']:.2f}",
                    f"{row['价格总计']:.2f}",
                    f"{row['价格平均']:.2f}",
                    f"{row['价格最大']:.2f}",
                    f"{row['价格最小']:.2f}"
                ))
    
    def update_chart(self):
        chart_type = self.chart_var.get()
        df = self.current_df
        
        if chart_type == 'bar_production':
            fig = ChartVisualizer.create_bar_chart(df, '农产品产量柱状图', '产量', '产量 (吨)', '#1f77b4')
        elif chart_type == 'bar_price':
            fig = ChartVisualizer.create_bar_chart(df, '农产品价格柱状图', '价格', '价格 (元/公斤)', '#ff7f0e')
        elif chart_type == 'comparison':
            fig = ChartVisualizer.create_comparison_chart(df, '农产品产量价格对比图')
        elif chart_type == 'line':
            fig = ChartVisualizer.create_line_chart(df, '农产品产量价格趋势图')
        elif chart_type == 'pie_production':
            fig = ChartVisualizer.create_pie_chart(df, '各农产品产量占比', '产量', '农产品名称')
        elif chart_type == 'pie_price':
            fig = ChartVisualizer.create_pie_chart(df, '各农产品价格占比', '价格', '农产品名称')
        else:
            return
        
        if self.current_canvas:
            self.current_canvas.get_tk_widget().destroy()
        
        self.current_canvas = FigureCanvasTkAgg(fig, master=self.chart_frame)
        self.current_canvas.draw()
        self.current_canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
    
    def insert_single_data(self):
        name = self.entry_name.get().strip()
        date = self.entry_date.get().strip()
        production_str = self.entry_production.get().strip()
        price_str = self.entry_price.get().strip()
        
        if not all([name, date, production_str, price_str]):
            messagebox.showerror("错误", "请填写所有字段!")
            return
        
        try:
            production = float(production_str)
            price = float(price_str)
            
            if production < 0 or price < 0:
                messagebox.showerror("错误", "产量和价格不能为负数!")
                return
            
            success, message = self.db.insert_data(name, date, production, price)
            if success:
                messagebox.showinfo("成功", message)
                self.clear_input_form()
                self.refresh_data()
            else:
                messagebox.showwarning("提示", message)
        except ValueError:
            messagebox.showerror("错误", "产量和价格必须是有效数字!")
    
    def quick_insert(self):
        product = self.selected_product.get()
        production_str = self.quick_production.get().strip()
        price_str = self.quick_price.get().strip()
        date = datetime.now().strftime('%Y-%m-%d')
        
        if not all([product, production_str, price_str]):
            messagebox.showerror("错误", "请选择农产品并填写产量和价格!")
            return
        
        try:
            production = float(production_str)
            price = float(price_str)
            
            if production < 0 or price < 0:
                messagebox.showerror("错误", "产量和价格不能为负数!")
                return
            
            success, message = self.db.insert_data(product, date, production, price)
            if success:
                messagebox.showinfo("成功", message)
                self.quick_production.delete(0, tk.END)
                self.quick_price.delete(0, tk.END)
                self.refresh_data()
            else:
                messagebox.showwarning("提示", message)
        except ValueError:
            messagebox.showerror("错误", "产量和价格必须是有效数字!")
    
    def clear_input_form(self):
        self.entry_name.delete(0, tk.END)
        self.entry_date.delete(0, tk.END)
        self.entry_date.insert(0, datetime.now().strftime('%Y-%m-%d'))
        self.entry_production.delete(0, tk.END)
        self.entry_price.delete(0, tk.END)
    
    def delete_selected(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("提示", "请先选择要删除的数据!")
            return
        
        item = self.tree.item(selected[0])
        values = item['values']
        data_id = values[0]
        product_name = values[1]
        
        if messagebox.askyesno("确认删除", f"确定要删除 {product_name} 的数据吗?"):
            success, message = self.db.delete_data(data_id)
            if success:
                messagebox.showinfo("成功", message)
                self.refresh_data()
            else:
                messagebox.showerror("错误", message)
    
    def edit_selected(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("提示", "请先选择要编辑的数据!")
            return
        
        item = self.tree.item(selected[0])
        values = item['values']
        data_id = values[0]
        
        data = self.db.get_data_by_id(data_id)
        if not data:
            messagebox.showerror("错误", "数据不存在!")
            return
        
        edit_window = tk.Toplevel(self.root)
        edit_window.title("编辑数据")
        edit_window.geometry("400x250")
        edit_window.transient(self.root)
        edit_window.grab_set()
        
        ttk.Label(edit_window, text="农产品名称:").grid(row=0, column=0, sticky=tk.W, pady=10, padx=10)
        edit_name = ttk.Entry(edit_window, width=30)
        edit_name.insert(0, data['product_name'])
        edit_name.grid(row=0, column=1, pady=10, padx=10)
        
        ttk.Label(edit_window, text="录入日期:").grid(row=1, column=0, sticky=tk.W, pady=10, padx=10)
        edit_date = ttk.Entry(edit_window, width=30)
        edit_date.insert(0, data['entry_date'])
        edit_date.grid(row=1, column=1, pady=10, padx=10)
        
        ttk.Label(edit_window, text="产量(吨):").grid(row=2, column=0, sticky=tk.W, pady=10, padx=10)
        edit_production = ttk.Entry(edit_window, width=30)
        edit_production.insert(0, str(data['production']))
        edit_production.grid(row=2, column=1, pady=10, padx=10)
        
        ttk.Label(edit_window, text="价格(元/公斤):").grid(row=3, column=0, sticky=tk.W, pady=10, padx=10)
        edit_price = ttk.Entry(edit_window, width=30)
        edit_price.insert(0, str(data['price']))
        edit_price.grid(row=3, column=1, pady=10, padx=10)
        
        def save_edit():
            try:
                name = edit_name.get().strip()
                date = edit_date.get().strip()
                production = float(edit_production.get().strip())
                price = float(edit_price.get().strip())
                
                if not name or not date:
                    messagebox.showerror("错误", "请填写所有字段!")
                    return
                
                if production < 0 or price < 0:
                    messagebox.showerror("错误", "产量和价格不能为负数!")
                    return
                
                success, message = self.db.update_data(data_id, name, date, production, price)
                if success:
                    messagebox.showinfo("成功", message)
                    edit_window.destroy()
                    self.refresh_data()
                else:
                    messagebox.showerror("错误", message)
            except ValueError:
                messagebox.showerror("错误", "产量和价格必须是有效数字!")
        
        ttk.Button(edit_window, text="保存", command=save_edit).grid(row=4, column=0, columnspan=2, pady=20)
    
    def search_data(self):
        keyword = self.search_entry.get().strip()
        if not keyword:
            self.refresh_data()
            return
        
        all_data = self.db.get_all_data()
        self.current_df = all_data[all_data['农产品名称'].str.contains(keyword, case=False, na=False)]
        self.update_treeview()
        self.update_statistics()
        self.update_chart()
    
    def detect_duplicates(self):
        df = self.db.get_all_data()
        if df.empty:
            self.duplicate_label.config(text="当前没有数据")
            return
        
        duplicates = df.duplicated(subset=['农产品名称', '录入日期', '产量', '价格'], keep=False)
        duplicate_count = duplicates.sum()
        
        if duplicate_count > 0:
            self.duplicate_label.config(text=f"检测到 {duplicate_count} 条重复数据")
            duplicate_df = df[duplicates]
            messagebox.showinfo("重复数据", f"检测到 {duplicate_count} 条重复数据\n\n重复数据预览:\n{duplicate_df.to_string()}")
        else:
            self.duplicate_label.config(text="没有检测到重复数据", foreground='green')
    
    def remove_duplicates(self):
        df = self.db.get_all_data()
        if df.empty:
            messagebox.showinfo("提示", "当前没有数据")
            return
        
        original_count = len(df)
        df_cleaned, removed_count = DataCleaner.remove_duplicates(df)
        
        if removed_count == 0:
            messagebox.showinfo("提示", "没有需要删除的重复数据")
            return
        
        if messagebox.askyesno("确认", f"将删除 {removed_count} 条重复数据，是否继续?"):
            success, message = self.db.delete_all_data()
            if success:
                data_list = []
                for _, row in df_cleaned.iterrows():
                    data_list.append({
                        'product_name': row['农产品名称'],
                        'entry_date': row['录入日期'],
                        'production': row['产量'],
                        'price': row['价格']
                    })
                if data_list:
                    self.db.batch_insert(data_list)
                messagebox.showinfo("成功", f"已删除 {removed_count} 条重复数据")
                self.refresh_data()
                self.duplicate_label.config(text="")
            else:
                messagebox.showerror("错误", message)
    
    def detect_outliers(self):
        df = self.current_df
        if df.empty:
            self.outlier_label.config(text="当前没有数据")
            return
        
        method = self.outlier_method.get()
        column = self.outlier_column.get()
        
        outliers = DataCleaner.detect_outliers(df, column, method=method, threshold=1.5)
        outlier_count = len(outliers)
        
        if outlier_count > 0:
            self.outlier_label.config(text=f"检测到 {outlier_count} 条异常值数据")
            outlier_df = df.iloc[outliers]
            messagebox.showinfo("异常值检测", f"使用{method.upper()}方法检测{column}\n检测到 {outlier_count} 条异常值\n\n异常数据预览:\n{outlier_df.to_string()}")
        else:
            self.outlier_label.config(text="没有检测到异常值", foreground='green')
    
    def apply_filter(self):
        df = self.current_df
        if df.empty:
            messagebox.showinfo("提示", "当前没有数据可筛选")
            return
        
        column = self.filter_column.get()
        min_str = self.filter_min.get().strip()
        max_str = self.filter_max.get().strip()
        
        if not min_str or not max_str:
            messagebox.showerror("错误", "请输入筛选范围的最小值和最大值")
            return
        
        try:
            min_val = float(min_str)
            max_val = float(max_str)
            
            if min_val > max_val:
                messagebox.showerror("错误", "最小值不能大于最大值")
                return
            
            filtered_df = DataCleaner.filter_by_range(df, column, min_val, max_val)
            original_count = len(df)
            filtered_count = len(filtered_df)
            
            if filtered_count < original_count:
                self.current_df = filtered_df
                self.update_treeview()
                self.update_statistics()
                self.update_chart()
                messagebox.showinfo("筛选结果", f"筛选完成\n原数据: {original_count} 条\n筛选后: {filtered_count} 条")
            else:
                messagebox.showinfo("筛选结果", "所有数据都在筛选范围内")
                
        except ValueError:
            messagebox.showerror("错误", "请输入有效的数字")
    
    def import_from_excel(self):
        file_path = filedialog.askopenfilename(
            title="选择Excel文件",
            filetypes=[("Excel文件", "*.xlsx *.xls"), ("所有文件", "*.*")]
        )
        
        if not file_path:
            return
        
        try:
            df = pd.read_excel(file_path)
            
            required_columns = ['农产品名称', '录入日期', '产量', '价格']
            if not all(col in df.columns for col in required_columns):
                messagebox.showerror("错误", f"Excel文件必须包含以下列: {', '.join(required_columns)}")
                return
            
            data_list = []
            for _, row in df.iterrows():
                try:
                    data_list.append({
                        'product_name': str(row['农产品名称']).strip(),
                        'entry_date': str(row['录入日期']).strip(),
                        'production': float(row['产量']),
                        'price': float(row['价格'])
                    })
                except (ValueError, TypeError):
                    continue
            
            if not data_list:
                messagebox.showwarning("提示", "没有找到有效的数据")
                return
            
            if messagebox.askyesno("确认导入", f"将导入 {len(data_list)} 条数据，是否继续?"):
                success, message = self.db.batch_insert(data_list)
                if success:
                    messagebox.showinfo("成功", message)
                    self.refresh_data()
                else:
                    messagebox.showerror("错误", message)
                    
        except Exception as e:
            messagebox.showerror("错误", f"导入失败: {str(e)}")
    
    def export_to_excel(self):
        if self.current_df.empty:
            messagebox.showwarning("提示", "当前没有数据可导出")
            return
        
        file_path = filedialog.asksaveasfilename(
            title="保存Excel文件",
            defaultextension=".xlsx",
            filetypes=[("Excel文件", "*.xlsx"), ("所有文件", "*.*")]
        )
        
        if not file_path:
            return
        
        try:
            export_df = self.current_df.drop(columns=['id'])
            export_df.to_excel(file_path, index=False)
            messagebox.showinfo("成功", f"数据已导出到: {file_path}")
        except Exception as e:
            messagebox.showerror("错误", f"导出失败: {str(e)}")
    
    def clear_all_data(self):
        if messagebox.askyesno("确认清空", "确定要清空所有数据吗?\n此操作不可恢复!"):
            if messagebox.askyesno("再次确认", "真的要删除所有数据吗?"):
                success, message = self.db.delete_all_data()
                if success:
                    messagebox.showinfo("成功", message)
                    self.refresh_data()
                else:
                    messagebox.showerror("错误", message)
    
    def show_about(self):
        messagebox.showinfo("关于", 
            "农产品产销数据可视化分析系统 v2.0\n\n"
            "技术栈: Python + SQLite + Pandas + Matplotlib + Tkinter\n\n"
            "功能特点:\n"
            "• 数据录入: 单条录入、快速录入、Excel导入\n"
            "• 数据管理: 查看、编辑、删除、搜索\n"
            "• 数据整理: 去重、异常值检测、范围筛选\n"
            "• 可视化: 柱状图、折线图、饼图\n"
            "• 统计分析: 数据概览、按农产品汇总"
        )

def main():
    root = tk.Tk()
    app = AgricultureDataGUI(root)
    root.mainloop()

if __name__ == '__main__':
    main()
