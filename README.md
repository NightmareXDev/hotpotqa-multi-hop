# 运行app.py前需要完成的事情：

## 一、安装Redis和依赖

### 1、安装Redis

安装最新版Redis：

```bash
sudo apt install redis-server -y
```

启动Redis：

```bash
sudo systemctl start redis-server
```

查看运行状态：

```bash
sudo systemctl status redis-server
```

---

### 2、安装依赖

```bash
pip3 install --break-system-packages flask redis scikit-learn matplotlib pandas datasets tqdm
```

---

## 二、下载数据集

创建工作文件夹：

```bash
mkdir -p ~/bigjob && cd ~/bigjob
```

创建数据集下载脚本：

```bash
nano download_full_dataset.py
```

代码：

```python
import os
from datasets import load_dataset
from tqdm import tqdm
import pandas as pd

# 强制开启国内镜像下载
os.environ["HF_ENDPOINT"] = "https://hf-mirror.com"

print("="*50)
print("正在处理 【完整 HotpotQA 数据集】")
print("数据已下载完成，正在保存为本地JSON文件...")
print("="*50)

# 加载数据集
dataset = load_dataset(
    "hotpot_qa",
    "fullwiki"
)

# 分别保存 train/validation/test 三个部分为JSON文件
for split in dataset.keys():
    print(f"\n正在保存 {split} 集...")
    
    # 转成pandas DataFrame，方便稳定保存
    df = dataset[split].to_pandas()

    # 保存为JSON文件（orient="records" 保证格式正确）
    df.to_json(
        f"hotpot_qa_{split}.json",
        orient="records",
        lines=False
    )

    print(f"{split} 集保存完成：hotpot_qa_{split}.json")

print("\n全部完成！")
print("文件位置：~/bigjob/")
print("生成文件：")
print("hotpot_qa_train.json")
print("hotpot_qa_validation.json")
print("hotpot_qa_test.json")
```

执行数据集下载脚本：

```bash
python3 download_full_dataset.py
```

---

## 三、Redis数据结构设计和全量数据导入

### 1、Redis 数据结构设计

我们使用Redis Hash（哈希）存储数据，这是最适合文本存储、支持快速查询的结构。

#### Key规则

```text
hotpot:qa:{数据ID}
```

#### 存储字段

```text
question
answer
context
supporting_facts
```

#### 优势

```text
支持单条查询
支持批量检索
支持多跳匹配
完美满足作业要求
```

---

### 2、全量数据导入

创建数据导入脚本：

```bash
nano import_to_redis.py
```

代码：

```python
import redis
import json
import os
from tqdm import tqdm

# 连接本地 Redis
r = redis.Redis(
    host="localhost",
    port=6379,
    db=0,
    decode_responses=True,
    charset="utf-8"
)

# 清空旧数据
r.flushdb()

print("Redis 数据库已清空，开始导入...")

# 导入训练集
data_file = "hotpot_qa_train.json"

with open(data_file, "r", encoding="utf-8") as f:
    data = json.load(f)

# 带进度条导入数据
count = 0

for idx, item in tqdm(
    enumerate(data),
    total=len(data),
    desc="导入进度"
):
    key = f"hotpot:qa:{idx}"

    # 存储核心字段
    r.hset(
        key,
        mapping={
            "question": item.get("question", ""),
            "answer": item.get("answer", ""),
            "context": str(item.get("context", {})),
            "supporting_facts": str(item.get("supporting_facts", []))
        }
    )

    count += 1

print("\n数据导入完成！")
print(f"总导入条数：{count}")
print("Redis 存储结构：hotpot:qa:数字ID")
```

执行数据导入脚本：

```bash
python3 import_to_redis.py
```

验证数据：

```bash
redis-cli hgetall hotpot:qa:0
```
