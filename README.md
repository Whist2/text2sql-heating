# Text-to-SQL 供热领域智能SQL生成系统 v5
# 赛博打灰2025团队
基于 DeepSeek Reasoner 大语言模型的供热领域 Text-to-SQL 系统，专为供热行业数据查询场景设计。

## 📋 目录

- [功能特性](#功能特性)
- [项目结构](#项目结构)
- [快速开始](#快速开始)
- [安装配置](#安装配置)
- [使用方法](#使用方法)
- [支持的查询类型](#支持的查询类型)
- [系统架构](#系统架构)
- [常见问题](#常见问题)

## ✨ 功能特性

- 🎯 **精准SQL生成**: 针对供热领域优化的25种查询模式
- 🔧 **智能纠错**: 自动修复常见SQL语法错误
- 📊 **批量处理**: 支持Excel文件批量导入导出
- 🖥️ **图形界面**: 简洁易用的GUI操作界面
- 📝 **模板匹配**: 关键场景直接匹配标准答案
- ⚡ **LIMIT优化**: 智能检测返回行数

## 📁 项目结构

```
text2sql_project/
├── text2sql_system_v5.py    # 主程序核心代码
├── training_examples.py      # 训练样例与SQL模板
├── text2sql_gui.py          # 图形界面程序
├── requirements.txt         # Python依赖包
├── environment.yml          # Conda环境配置
├── CONDA_SETUP.md          # Conda环境配置教程
├── README.md               # 项目说明文档
└── data/                   # 数据目录
    ├── input/              # 输入文件
    └── output/             # 输出结果
```

## 🚀 快速开始

### 1. 克隆项目
```bash
git clone https://github.com/Whist2/text2sql-heating.git
cd text2sql-heating
```

### 2. 安装依赖
```bash
# 使用 pip
pip install -r requirements.txt

# 或使用 conda
conda env create -f environment.yml
conda activate text2sql
```

### 3. 运行程序

**GUI模式（推荐）:**
```bash
python text2sql_gui.py
```

**命令行模式:**
```bash
# 批量处理
python text2sql_system_v5.py --mode batch --xls_path 赛题验证模板4.xlsx --output_path result.xlsx

# 单个问题
python text2sql_system_v5.py --mode inference --question "商河恒泰24-25供热季燃气用量"

# 运行测试
python text2sql_system_v5.py --mode test
```

## 🔧 安装配置

### 系统要求
- Python 3.8+
- Windows / Linux / macOS
- 网络连接（用于API调用）

### 依赖安装

```bash
pip install pandas>=1.5.0
pip install requests>=2.28.0
pip install openpyxl>=3.0.0
pip install xlrd>=2.0.0
```

### API配置

系统使用 DeepSeek API，可通过以下方式配置：

1. **环境变量**（推荐）:
```bash
export DEEPSEEK_API_KEY="your-api-key"
```

2. **GUI界面输入**: 启动GUI后直接输入

3. **命令行参数**:
```bash
python text2sql_system_v5.py --api_key "your-api-key"
```

## 📖 使用方法

### GUI界面

1. 启动程序: `python text2sql_gui.py`
2. 输入API Key（默认已填写）
3. 点击"浏览"选择Excel题目文件
4. 点击"开始处理"
5. 等待处理完成
6. 点击"保存结果"导出

![GUI截图](docs/gui_screenshot.png)

### 命令行接口

```bash
# 批量处理模式
python text2sql_system_v5.py \
    --mode batch \
    --xls_path 赛题验证模板4.xls \
    --output_path result_v5.xlsx \
    --api_key your-api-key

# 单问题推理模式
python text2sql_system_v5.py \
    --mode inference \
    --question "24-25供热季电单耗最高的是哪几个站？"

# 测试模式
python text2sql_system_v5.py --mode test
```
## ❓ 常见问题

### Q: 提示 "API调用失败"
**A:** 检查网络连接和API Key是否正确。可能需要使用代理。

### Q: Excel文件读取错误
**A:** 确保安装了 `openpyxl` 和 `xlrd`:
```bash
pip install openpyxl xlrd
```

### Q: 找不到 tkinter
**A:** 
```bash
# Ubuntu
sudo apt-get install python3-tk

# CentOS
sudo yum install python3-tkinter

# macOS
brew install python-tk
```

### Q: 处理速度慢
**A:** DeepSeek Reasoner 模型需要较长推理时间，每题约10-30秒为正常范围。
