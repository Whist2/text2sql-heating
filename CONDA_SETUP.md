# Conda 环境配置教程

## 1. 安装 Anaconda 或 Miniconda

### Windows
1. 下载 Anaconda: https://www.anaconda.com/download
2. 或下载 Miniconda (更轻量): https://docs.conda.io/en/latest/miniconda.html
3. 运行安装程序，按提示完成安装

### Linux / macOS
```bash
# 下载 Miniconda (推荐)
wget https://repo.anaconda.com/miniconda/Miniconda3-latest-Linux-x86_64.sh
bash Miniconda3-latest-Linux-x86_64.sh

# 或使用 curl
curl -O https://repo.anaconda.com/miniconda/Miniconda3-latest-Linux-x86_64.sh
bash Miniconda3-latest-Linux-x86_64.sh
```

---

## 2. 创建项目环境

### 方法一：使用 environment.yml（推荐）

创建 `environment.yml` 文件后，运行：
```bash
conda env create -f environment.yml
```

### 方法二：手动创建环境

```bash
# 创建名为 text2sql 的环境，Python 3.10
conda create -n text2sql python=3.10 -y

# 激活环境
conda activate text2sql

# 安装依赖
pip install -r requirements.txt
```

---

## 3. 环境管理命令

### 激活环境
```bash
conda activate text2sql
```

### 退出环境
```bash
conda deactivate
```

### 查看已安装的包
```bash
conda list
# 或
pip list
```

### 导出环境配置
```bash
# 导出为 yml 文件
conda env export > environment.yml

# 仅导出 pip 包
pip freeze > requirements.txt
```

### 删除环境
```bash
conda env remove -n text2sql
```

---

## 4. 项目文件结构

```
text2sql_project/
├── text2sql_system_v5.py    # 主程序
├── training_examples.py      # 训练样例数据
├── text2sql_gui.py          # GUI界面程序
├── requirements.txt         # pip依赖
├── environment.yml          # conda环境配置
├── README.md               # 项目说明
└── data/                   # 数据文件夹
    ├── input/              # 输入文件
    └── output/             # 输出文件
```

---

## 5. 运行程序

### 命令行模式
```bash
# 激活环境
conda activate text2sql

# 运行测试
python text2sql_system_v5.py --mode test

# 批量处理
python text2sql_system_v5.py --mode batch --xls_path 赛题验证模板4.xls --output_path result.xlsx

# 单个问题推理
python text2sql_system_v5.py --mode inference --question "商河恒泰24-25供热季燃气用量"
```

### GUI 模式
```bash
conda activate text2sql
python text2sql_gui.py
```

---

## 6. 常见问题

### Q: 提示找不到 tkinter
```bash
# Ubuntu/Debian
sudo apt-get install python3-tk

# CentOS/RHEL
sudo yum install python3-tkinter

# macOS (使用 Homebrew)
brew install python-tk
```

### Q: Excel 文件读取错误
```bash
# 确保安装了正确的 Excel 库
pip install openpyxl xlrd
```

### Q: API 调用超时
检查网络连接，或在代码中增加超时时间：
```python
# 在 Config 类中修改
TIMEOUT = 180  # 秒
```

---

## 7. environment.yml 文件内容

```yaml
name: text2sql
channels:
  - defaults
  - conda-forge
dependencies:
  - python=3.10
  - pip
  - pip:
    - pandas>=1.5.0
    - requests>=2.28.0
    - openpyxl>=3.0.0
    - xlrd>=2.0.0
    - ttkthemes>=3.2.0
```

将上述内容保存为 `environment.yml`，然后运行：
```bash
conda env create -f environment.yml
conda activate text2sql
```
