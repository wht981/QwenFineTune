# Android GUI Agent 数据集下载说明

本文件用于指导你下载并整理开源数据集，供 Android GUI Agent 的数据构建与训练使用。

## 1. 目标与原则

- 先跑通闭环，再追求规模。
- 推荐先接入 ScreenSpot + AITW，Rico 作为补充。
- 所有数据落盘前先记录来源与许可证信息。

## 2. 目录结构（建议）

在项目根目录执行：

```bash
mkdir -p data/open/{raw,converted,merged,splits,meta}
```

目录说明：

- `data/open/raw/`：原始下载数据
- `data/open/converted/`：转换后的统一 JSONL
- `data/open/merged/`：合并后的全集
- `data/open/splits/`：train/val/test 切分结果
- `data/open/meta/`：许可证、版本、来源记录

## 3. ScreenSpot 下载

推荐源（优先）：`https://huggingface.co/datasets/rootsautomation/ScreenSpot`

备选源：`https://github.com/likaixin2000/ScreenSpot-Pro-GUI-Grounding`

```bash
git clone https://huggingface.co/datasets/rootsautomation/ScreenSpot data/open/raw/screenspot
```

下载后建议记录：

- commit hash
- README 中的许可信息
- 数据文件路径（图像与标注）

可在 `data/open/meta/screenspot.md` 记录。

如果是 Git LFS 数据，务必执行：

```bash
git -C data/open/raw/screenspot lfs pull
```

否则你会看到 `.parquet` 文件其实只有 3 行指针文本（不是实际数据）。

## 4. AITW 下载（Android In The Wild）

AITW 位于 Google Research 仓库子目录。

仓库：`https://github.com/google-research/google-research`

```bash
git clone https://github.com/google-research/google-research.git data/open/raw/google-research
```

通常位置（随上游变更可能调整）：

- `data/open/raw/google-research/android_in_the_wild/`

你可以手动检查该目录下的数据说明与标注格式。

## 5. Rico 下载

Rico 常见为独立发布，不一定通过 Git 仓库完整提供原始数据，通常需要按官网流程申请或下载。

参考入口：

- `http://interactionmining.org/rico`

建议：

1. 在官网确认当前下载方式与许可条款。
2. 下载后放到 `data/open/raw/rico/`。
3. 在 `data/open/meta/rico.md` 记录版本、日期、条款。

## 6. 许可证与使用合规（必须）

每个数据集都要记录：

- 来源 URL
- 下载日期
- 版本/commit
- 许可证类型
- 是否允许商用
- 是否允许再分发

建议在 `data/open/meta/licenses.csv` 统一登记。

示例字段：

```csv
dataset,source_url,download_date,version,license,commercial_use,redistribution,notes
ScreenSpot,https://github.com/njucckevin/ScreenSpot,2026-03-05,commit_xxx,XXX,yes/no,yes/no,...
AITW,https://github.com/google-research/google-research,2026-03-05,commit_xxx,XXX,yes/no,yes/no,...
Rico,http://interactionmining.org/rico,2026-03-05,vX,XXX,yes/no,yes/no,...
```

## 7. 下载后快速检查清单

- [ ] 原始目录存在且非空
- [ ] 图像文件可读取
- [ ] 标注文件可解析
- [ ] 元信息与许可证已记录

可先运行：

```bash
python -c "from pathlib import Path; p=Path('data/open/raw'); print('exists=', p.exists()); print('subdirs=', [x.name for x in p.iterdir()] if p.exists() else [])"
```

## 8. 接入训练前的下一步

下载完成后按顺序执行：

1. 格式转换：`raw -> converted`
2. 校验：

```bash
python -m android_gui_agent.dataset.validator --input data/open/converted/screenspot_train.jsonl --check-images --max-records 200
```

3. 合并切分：`merged -> splits`
4. 干跑训练：

```bash
python -m android_gui_agent.training.train \
  --config android_gui_agent/configs/train_12gb.yaml \
  --data data/open/splits/train.jsonl \
  --max_steps 1 \
  --dataset-limit 20 \
  --dry-run
```

## 9. 常见问题

### Q1: 下载很慢怎么办？

- 使用浅克隆：

```bash
git clone --depth 1 <repo_url>
```

- 或改用镜像网络环境。

### Q2: 标注格式不一致怎么办？

- 不直接混训，先统一转换为项目 JSONL 格式。

### Q3: 图片路径校验失败怎么办？

- 检查 JSONL 中 `images` 是否为真实相对/绝对路径。
- 运行 `--check-images` 前确认文件已落盘。
