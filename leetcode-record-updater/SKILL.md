---
name: leetcode-record-updater
description: 自动从 GitHub 拉取 NeetCode 刷题记录，将其映射为 LeetCode 题目，更新 Obsidian 刷题笔记，并在速刷目录中进行记录。
version: 1.0.0
---

# LeetCode Record Updater Skill

此技能用于在用户完成一道或多道 NeetCode 题目后，自动从用户的 GitHub 刷题仓库拉取代码，并将其转换为对应的 LeetCode 题目记录，更新到本地 Obsidian 知识库中。

## 触发条件
当用户明确要求“更新刷题记录”、“同步 NeetCode” 或运行此技能时使用。

## 核心工作流 (Workflow)

### 1. 从 GitHub 同步代码
- 进入临时目录（如 `scratch/`），拉取或克隆用户的 GitHub 仓库：
  `git clone https://github.com/Jackieji00/neetcode-submissions.git`
  （如果已存在则执行 `git pull` 更新）
- 浏览 `Data Structures & Algorithms/` 等目录，找出用户最新提交的题目文件夹（例如 `duplicate-integer`、`two-integer-sum`）。

### 2. 映射为 LeetCode 题目信息 ("对应啥题")
- 针对提取到的 NeetCode 题目标识（Slug），利用你的内部知识库将其**映射为标准的 LeetCode 题号和名称**。
  - 示例：`duplicate-integer` -> `217. Contains Duplicate` / `存在重复元素`
  - 示例：`two-integer-sum` -> `1. Two Sum` / `两数之和`
  - 示例：`is-anagram` -> `242. Valid Anagram` / `有效的字母异位词`
- 分析该题目的核心算法类型（例如 Arrays & Hashing, Sliding Window 等），并确定它在《速刷目录》中对应的分类。

### 3. 创建/更新本地题目笔记
- **目标目录**：`C:\Users\zaxsc\Desktop\jk\找工作\leetcode\题目\`
- 寻找或创建对应的 Markdown 文件（如 `217. 存在重复元素.md`）。
- **文件要求**：
  - 文件顶部必须包含 YAML Frontmatter（需包含 `id`, `title`, `difficulty`, `tags`, `status: solved`, `dates`）。
  - **如果文件已存在（即过去在 Obsidian 记录过）**：
    1. 将今天的日期追加到 YAML Frontmatter 的 `dates` 列表中（实现复习打卡）。
    2. 读取过去笔记中的代码，并与本次 GitHub 拉取的新代码进行对比。
    3. 在正文中新增一个模块，记录本次的新解法代码，并简要分析本次解法与旧解法相比的改进或差异（例如复杂度是否优化、思路是否不同等）。
  - **如果是新建的文件**：
    1. 在正文中补充本次提交的代码。
    2. 补充**题目类型分析**（这道题考查了什么）。
    3. 补充**相关题目推荐**（1-2 道类似的题）。

### 4. 更新速刷目录 (`leetcode 速刷目录.md`)
- **目标文件**：`C:\Users\zaxsc\Desktop\jk\找工作\leetcode\leetcode 速刷目录.md`
- 读取文件内容，检查表格中是否已存在该题（如通过题号判断）。
- **如果已存在**：自动利用代码编辑工具将该行的“已刷”状态置为 `1`。
- **如果不存在**：
  - 找到对应的分类（如 `## 双指针`、`## 哈希表` 等），如果在表格里，则在表格末尾插入一行。
  - **重要提醒**：如果插入的表格有 4 列，格式为 `| LeetCode | 力扣 | 难度 | 已刷 |`，如果是 3 列，可以自动补上第四列，或仅填 3 列。插入格式类似：
    `| [217. Contains Duplicate](url) | [217. 存在重复元素](url) | 简单 | 1 |`

### 5. 反馈总结
- 工作完成后，向用户报告同步了哪些题目，它们分别对应 LeetCode 的第几题，以及归类到了哪个模块。
