---
name: xhs-interview-crawler
description: 抓取小红书面经，拆解知识块，按公司+岗位聚合成 Obsidian MD，支持增量去重与重复统计。当用户要求“抓取面经”、“采集小红书面试题”、“整理面经”时使用。
---

# 小红书面经采集与知识整合 Skill

本 Skill 用于从小红书自动化采集面经笔记，通过正则算法将笔记内容拆解为“题目-答案”知识块，并按“公司 + 岗位”维度聚合到 Obsidian Markdown 文件中。

## 核心功能
1. **增量采集**：按关键词搜索，自动跳过已采集的笔记。
2. **知识拆解**：识别数字序号、加粗标题等特征，提取结构化面试题。
3. **聚合统计**：相同题目自动合并，统计出现频次，保留多个版本的参考答案。
4. **Obsidian 友好**：生成带 YAML Frontmatter 的 MD 文件，支持 Callout 语法和相对路径图片。
5. **安全合并**：在更新 MD 文件时，保留用户手动添加的笔记内容。

## 使用指南

主 Agent 应通过运行 `scripts/run.py` 脚本并传递 JSON 参数来调用此 Skill。

### 调用参数 (JSON)
- `keywords` (list[str]): 搜索关键词，默认 `["面经"]`。
- `max_pages_per_keyword` (int): 每个关键词采集的页数，默认 `5`。
- `run_mode` (str): `"incremental"` (增量) 或 `"full"` (全量)。
- `enable_ocr` (bool): 是否对纯图片笔记启用 OCR。
- `output_dir` (str): 输出根目录。

### 示例调用
```bash
python scripts/run.py --params '{"keywords": ["字节跳动面经"], "max_pages_per_keyword": 3}'
```

## 注意事项
- **首次运行**：如果没有 `auth.json`，脚本会启动可见浏览器，请及时扫码登录小红书。
- **反爬策略**：内置 3-6 秒随机间隔。若触发验证码，脚本将自动中止以保护账号。
- **依赖环境**：需安装 Python 3.8+, Playwright, BeautifulSoup4 等。
