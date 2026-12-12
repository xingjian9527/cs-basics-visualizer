# 计算机基础概念可视化演示程序

> 综合实验「计算机科学基础概念可视化探索」小组项目 ——
> 以 **Vibe Coding** 方式协作开发的开源教学演示程序。

---

## 项目简介

把《课程讲义》中抽象的基础概念（如进位制转换、补码运算、校验码等）
做成**可交互的桌面可视化程序**，让学习者在"看得见的步骤"中理解原理，而不是死记结论。

- **目标用户**：刚开始学习计算机基础课程的学生
- **核心价值**：把"看不见的位运算/进位/校验过程"逐帧展示出来，支持单步、回退与参数对比
- **开发方式**：团队分工 + Git 分支协作 + LLM 辅助编码（Vibe Coding），全过程记录在
  [`AI_Prompts_Log.md`](AI_Prompts_Log.md)

- **选题**：数值表示——进制转换与码制的分步可视化（选题论证见
  [需求与设计文档](Project_Requirements_and_Design.md) §2）

## 功能特性

- [ ] 核心概念的分步可视化演示（支持单步执行 / 自动播放 / 回退）
- [ ] 参数可调，实时展示中间状态与中间结果
- [ ] 关键步骤配有中文说明，可直接用于课堂讲解
- [ ] 异常与边界情况提示（如溢出、非法输入）
- [ ] 跨平台运行（Windows / macOS / Linux）

## 运行截图

> 开发完成后替换为真实截图（`assets/` 目录下），并保留 Markdown 图片语法。

<!-- 截图占位：程序完成后取消注释并替换文件名
![主界面截图](assets/screenshot-main.png)
-->

| 主界面 | 分步演示 |
| :---: | :---: |
| _待补充_ | _待补充_ |

## 技术栈

| 类别 | 选型 | 说明 |
| --- | --- | --- |
| 编程语言 | Python 3.10+ | 课程推荐语言，生态成熟 |
| 图形界面 | Tkinter（备选 Pygame） | 标准库自带，零额外安装成本 |
| 版本控制 | Git + GitHub | 分支协作、PR 代码审查 |
| 文档 | Markdown | 需求文档与 README |
| AI 辅助 | DeepSeek | 生成初版文档、生成代码、排查报错 |

## 快速开始

### 环境要求

- Python **3.10** 及以上（`python --version` 检查）
- Git（克隆仓库需要）

### 安装

```bash
# 1. 克隆仓库
git clone https://github.com/xingjian9527/cs-basics-visualizer.git
cd cs-basics-visualizer

# 2. 创建虚拟环境
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate

# 3. 安装依赖
pip install -r requirements.txt
```

### 运行

```bash
python src/main.py
```

### 使用说明

1. 在左侧面板选择演示主题与参数（如进制、位宽、操作数）；
2. 点击 **单步执行** 观察每一步的中间结果，或点击 **自动播放** 连续演示；
3. 右侧说明区同步显示当前步骤的原理讲解。

## 目录结构

```text
.
├── README.md                            # 项目主页（本文件）
├── Project_Requirements_and_Design.md   # 需求与设计文档
├── AI_Prompts_Log.md                    # AI 结对编程记录
├── LICENSE                              # 开源协议
├── requirements.txt                     # Python 依赖
├── assets/                              # 截图、示意图等静态资源
├── docs/                                # 补充文档（可选）
└── src/                                 # 源代码
    ├── main.py                          # 程序入口
    ├── ui/                              # 界面模块
    └── core/                            # 核心计算模块
```

## 团队分工

| 成员 | 角色 | 负责模块 | GitHub |
| --- | --- | --- | --- |
| 王书琪 | 组长 / 仓库负责人 | 架构、文档、代码审查、合并 PR | @xingjian9527 |
| 张文博 | 核心开发 | 数值推导引擎、应用外壳 | @ZhangWenbo71 |
| 李博远 | 界面开发 | 输入区：数值输入与校验 | @boerry |
| 鹿星灿 | 界面开发 | 位格渲染：符号位与翻转位 | @lu0088 |
| 赵子墨 | 界面开发 | 推导区渲染：五个推导面板 | @_待填写_ |
| 雷志博 | 核心开发 | 步骤模型与测试用例 | @_待填写_ |

> 详细任务拆分与时间节点见
> [`Project_Requirements_and_Design.md`](Project_Requirements_and_Design.md) 的「6. 分工」一节。

## 协作流程

本项目采用 **功能分支 + Pull Request** 的协作模型，`main` 分支始终保持可运行。

```text
main ──●──────────────●──────────────●──▶
        \            /  \            /
         ●──●──●────●    ●──●──●────●
       feature/ui     feature/core
```

1. **同步主干**：`git switch main && git pull`
2. **新建分支**：`git switch -c feature/<模块名>`（文档类用 `docs/<主题>`）
3. **小步提交**：遵循 [Conventional Commits](https://www.conventionalcommits.org/zh-hans/)，
   例如 `feat(ui): 增加位宽选择下拉框`、`docs: 补充分工表格`
4. **推送并发起 PR**：`git push -u origin feature/<模块名>`，在 GitHub 上创建 PR 并 @ 组长审查
5. **审查合并**：至少 1 人 Approve 后由组长 squash/merge 到 `main`，删除已合并分支

**提交信息规范**

| 前缀 | 含义 | 示例 |
| --- | --- | --- |
| `feat` | 新功能 | `feat(core): 实现补码加法溢出判断` |
| `fix` | 修复缺陷 | `fix(ui): 修正窗口缩放时按钮错位` |
| `docs` | 文档变更 | `docs: 新增选题背景章节` |
| `refactor` | 重构（不改行为） | `refactor(core): 拆分进制转换函数` |
| `test` | 测试相关 | `test(core): 补充边界值用例` |
| `chore` | 杂项（配置等） | `chore: 添加 .gitignore` |

## 开源协议

本项目基于 [MIT License](LICENSE) 开源，欢迎学习与二次开发。

## 致谢

- 课程讲义与任课教师的选题指导
- 各成员在 Vibe Coding 过程中使用的 AI 编程助手
