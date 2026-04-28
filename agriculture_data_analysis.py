import pandas as pd
import matplotlib.pyplot as plt
import os
from datetime import datetime

plt.rcParams['font.sans-serif'] = ['SimHei', 'Microsoft YaHei', 'Arial Unicode MS']
plt.rcParams['axes.unicode_minus'] = False

class AgricultureDataAnalysis:
    def __init__(self, data_file='agriculture_data.xlsx'):
        self.data_file = data_file
        self.df = self.load_data()
    
    def load_data(self):
        if os.path.exists(self.data_file):
            try:
                df = pd.read_excel(self.data_file)
                if df.empty:
                    return self.create_empty_df()
                return df
            except Exception as e:
                print(f"读取数据文件出错: {e}")
                return self.create_empty_df()
        else:
            return self.create_empty_df()
    
    def create_empty_df(self):
        return pd.DataFrame(columns=[
            '农产品名称', 
            '录入日期', 
            '产量(吨)', 
            '价格(元/公斤)'
        ])
    
    def save_data(self):
        try:
            self.df.to_excel(self.data_file, index=False)
            print(f"数据已保存到 {self.data_file}")
            return True
        except Exception as e:
            print(f"保存数据出错: {e}")
            return False
    
    def input_data(self):
        print("\n" + "="*50)
        print("数据录入模块")
        print("="*50)
        
        try:
            product_name = input("请输入农产品名称: ").strip()
            if not product_name:
                print("农产品名称不能为空!")
                return False
            
            production = float(input("请输入产量(吨): ").strip())
            if production < 0:
                print("产量不能为负数!")
                return False
            
            price = float(input("请输入价格(元/公斤): ").strip())
            if price < 0:
                print("价格不能为负数!")
                return False
            
            current_date = datetime.now().strftime('%Y-%m-%d')
            
            new_data = {
                '农产品名称': product_name,
                '录入日期': current_date,
                '产量(吨)': production,
                '价格(元/公斤)': price
            }
            
            self.df = pd.concat([self.df, pd.DataFrame([new_data])], ignore_index=True)
            print("\n数据录入成功!")
            print(f"录入信息: {product_name} - 产量: {production}吨, 价格: {price}元/公斤, 日期: {current_date}")
            
            return self.save_data()
            
        except ValueError as e:
            print(f"输入格式错误: {e}")
            return False
        except Exception as e:
            print(f"录入数据出错: {e}")
            return False
    
    def organize_data(self):
        print("\n" + "="*50)
        print("数据整理模块")
        print("="*50)
        
        if self.df.empty:
            print("当前没有数据可整理!")
            return
        
        print("\n原始数据:")
        print("-"*50)
        print(self.df.to_string(index=False))
        
        print("\n数据统计信息:")
        print("-"*50)
        
        numeric_cols = ['产量(吨)', '价格(元/公斤)']
        for col in numeric_cols:
            if col in self.df.columns:
                col_data = pd.to_numeric(self.df[col], errors='coerce')
                print(f"\n{col}:")
                print(f"  总计: {col_data.sum():.2f}")
                print(f"  平均值: {col_data.mean():.2f}")
                print(f"  最大值: {col_data.max():.2f}")
                print(f"  最小值: {col_data.min():.2f}")
        
        print("\n数据整理完成!")
    
    def visualize_data(self):
        print("\n" + "="*50)
        print("数据可视化模块")
        print("="*50)
        
        if self.df.empty:
            print("当前没有数据可可视化!")
            return
        
        print("\n请选择要可视化的数据类型:")
        print("1. 产量柱状图")
        print("2. 价格柱状图")
        print("3. 产量和价格对比图")
        
        choice = input("\n请输入选项(1-3): ").strip()
        
        try:
            self.df['产量(吨)'] = pd.to_numeric(self.df['产量(吨)'], errors='coerce')
            self.df['价格(元/公斤)'] = pd.to_numeric(self.df['价格(元/公斤)'], errors='coerce')
            
            if choice == '1':
                self.plot_production()
            elif choice == '2':
                self.plot_price()
            elif choice == '3':
                self.plot_both()
            else:
                print("无效的选项!")
                return
            
        except Exception as e:
            print(f"生成图表出错: {e}")
    
    def plot_production(self):
        fig, ax = plt.subplots(figsize=(10, 6))
        
        x_labels = [f"{name}\n({date})" for name, date in zip(self.df['农产品名称'], self.df['录入日期'])]
        x_positions = range(len(x_labels))
        
        bars = ax.bar(x_positions, self.df['产量(吨)'], color='skyblue', edgecolor='navy', alpha=0.7)
        
        ax.set_xlabel('农产品名称 (录入日期)', fontsize=12)
        ax.set_ylabel('产量 (吨)', fontsize=12)
        ax.set_title('农产品产量柱状图', fontsize=14, fontweight='bold')
        ax.set_xticks(x_positions)
        ax.set_xticklabels(x_labels, rotation=45, ha='right')
        ax.grid(axis='y', linestyle='--', alpha=0.7)
        
        for bar in bars:
            height = bar.get_height()
            ax.text(bar.get_x() + bar.get_width()/2., height,
                   f'{height:.2f}',
                   ha='center', va='bottom', fontsize=10)
        
        plt.tight_layout()
        plt.show()
        print("\n产量柱状图已显示!")
    
    def plot_price(self):
        fig, ax = plt.subplots(figsize=(10, 6))
        
        x_labels = [f"{name}\n({date})" for name, date in zip(self.df['农产品名称'], self.df['录入日期'])]
        x_positions = range(len(x_labels))
        
        bars = ax.bar(x_positions, self.df['价格(元/公斤)'], color='lightcoral', edgecolor='darkred', alpha=0.7)
        
        ax.set_xlabel('农产品名称 (录入日期)', fontsize=12)
        ax.set_ylabel('价格 (元/公斤)', fontsize=12)
        ax.set_title('农产品价格柱状图', fontsize=14, fontweight='bold')
        ax.set_xticks(x_positions)
        ax.set_xticklabels(x_labels, rotation=45, ha='right')
        ax.grid(axis='y', linestyle='--', alpha=0.7)
        
        for bar in bars:
            height = bar.get_height()
            ax.text(bar.get_x() + bar.get_width()/2., height,
                   f'{height:.2f}',
                   ha='center', va='bottom', fontsize=10)
        
        plt.tight_layout()
        plt.show()
        print("\n价格柱状图已显示!")
    
    def plot_both(self):
        fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12, 10))
        
        x_labels = [f"{name}\n({date})" for name, date in zip(self.df['农产品名称'], self.df['录入日期'])]
        x_positions = range(len(x_labels))
        
        bars1 = ax1.bar(x_positions, self.df['产量(吨)'], color='skyblue', edgecolor='navy', alpha=0.7)
        ax1.set_ylabel('产量 (吨)', fontsize=12)
        ax1.set_title('农产品产量柱状图', fontsize=14, fontweight='bold')
        ax1.set_xticks(x_positions)
        ax1.set_xticklabels(x_labels, rotation=45, ha='right')
        ax1.grid(axis='y', linestyle='--', alpha=0.7)
        
        for bar in bars1:
            height = bar.get_height()
            ax1.text(bar.get_x() + bar.get_width()/2., height,
                   f'{height:.2f}',
                   ha='center', va='bottom', fontsize=10)
        
        bars2 = ax2.bar(x_positions, self.df['价格(元/公斤)'], color='lightcoral', edgecolor='darkred', alpha=0.7)
        ax2.set_xlabel('农产品名称 (录入日期)', fontsize=12)
        ax2.set_ylabel('价格 (元/公斤)', fontsize=12)
        ax2.set_title('农产品价格柱状图', fontsize=14, fontweight='bold')
        ax2.set_xticks(x_positions)
        ax2.set_xticklabels(x_labels, rotation=45, ha='right')
        ax2.grid(axis='y', linestyle='--', alpha=0.7)
        
        for bar in bars2:
            height = bar.get_height()
            ax2.text(bar.get_x() + bar.get_width()/2., height,
                   f'{height:.2f}',
                   ha='center', va='bottom', fontsize=10)
        
        plt.tight_layout()
        plt.show()
        print("\n产量和价格对比图已显示!")
    
    def view_data(self):
        print("\n" + "="*50)
        print("数据查看")
        print("="*50)
        
        if self.df.empty:
            print("当前没有数据!")
        else:
            print(f"\n共 {len(self.df)} 条数据记录:")
            print("-"*80)
            print(self.df.to_string(index=False))

def main():
    print("="*60)
    print("    农产品产销数据可视化分析系统")
    print("="*60)
    print("技术栈: Python + Pandas + Matplotlib")
    print("数据存储: 本地Excel文件")
    print("操作方式: 控制台操作")
    print("="*60)
    
    system = AgricultureDataAnalysis()
    
    while True:
        print("\n" + "="*50)
        print("主菜单")
        print("="*50)
        print("1. 数据手动录入")
        print("2. 简单数据整理")
        print("3. 基础柱状图可视化")
        print("4. 查看所有数据")
        print("5. 退出系统")
        print("="*50)
        
        choice = input("\n请输入选项(1-5): ").strip()
        
        if choice == '1':
            system.input_data()
        elif choice == '2':
            system.organize_data()
        elif choice == '3':
            system.visualize_data()
        elif choice == '4':
            system.view_data()
        elif choice == '5':
            print("\n感谢使用农产品产销数据可视化分析系统!")
            print("再见!")
            break
        else:
            print("无效的选项，请重新输入!")

if __name__ == '__main__':
    main()
