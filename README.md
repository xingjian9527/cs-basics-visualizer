# 计算机基础概念可视化演示程序

![Python](https://img.shields.io/badge/Python-3.10%2B-blue)
![GUI](https://img.shields.io/badge/GUI-Tkinter-green)
![License](https://img.shields.io/badge/License-MIT-lightgrey)

> 综合实验「计算机科学基础概念可视化探索」小组项目 ——
> 以 **Vibe Coding** 方式协作开发的开源教学演示程序。

---

## 项目简介

把《课程讲义》里抽象的基础概念做成**可交互的桌面可视化程序**，让学习者在「看得见的步骤」里理解原理，而不是死记结论。

本期选题是 **数值表示**：同一个整数，在机器里有十进制、二进制、原码、反码、补码五种写法。程序把五种写法排成一排，点哪一格，就看哪一格是怎么从上一格推出来的。

- **目标用户**：刚开始学计算机基础的学生
- **核心价值**：把「除二取余」「符号位与数值位」「按位取反」「末位加一与进位链」这些在黑板上只写一遍的过程，变成能反复点、能改数、能自己验算的演示
- **典型场景**：课堂上投屏演示一次补码是怎么来的；课后换个数字和字长自己看一遍

## 功能特性

- [x] **五种写法同屏**：十进制、二进制、原码、反码、补码，顶上一排五格
- [x] **点哪格看哪格**：五格都能点，下方推导区只讲这一步，其余四格不干扰
- [x] **字长可切换**：4 / 8 / 16 位，切完立刻告诉你这个数在当前字长下放不放得下
- [x] **多进制输入**：除十进制外，可直接写 `0b1010`、`0o17`、`0xFF`（也支持 `-0b101` 和 `1_000`）
- [x] **一键推导**：点「开始推导」或按回车，五格依次点亮，从 `-20` 一路走到 `11101100`
- [x] **补码进位链**：黄格标出反码末位加一时的连续进位位置，直观看到进位如何在最右的 `0` 处停下、不会破坏符号位
- [x] **边界特例讲解**：支持 4 / 8 / 16 位最小负数（如 8 位 `-128`）的「有补码、无原码与反码」专项说明
- [x] **按权展开验算**：最高位权为负，逐项相加正好回到原数——用它自己证明补码是对的
- [x] **输入校验**：非法输入、超出字长范围都有行内红框提示，不弹窗打断演示，不会静默算错
- [x] **键盘操作**：输入框内回车即可开始推导；点击格子后可用 `1`–`5` 或 `←` `→` 切换格子
- [x] **零第三方依赖**：只用标准库 Tkinter，装了 Python 就能跑

## 运行截图

### 五格总览：一个数的五种写法

![五格总览](assets/main-dec.png)

### 原码：符号位 + 绝对值

![原码推导](assets/main-orig.png)

### 补码：反码末位加一，黄格标出连续进位的位置

![补码推导](assets/main-comp.png)

<details>
<summary>展开查看更多截图（-128 特例与输入校验）</summary>

#### 最小负数特例（8 位 `-128`：有补码、无原码与反码）

![-128 特例](assets/main-orig-128.png)

#### 非法 / 越界输入的行内提示

![输入校验](assets/input-error.png)

</details>

更多字长与格子的截图见 [`assets/`](assets/) 目录。

## 技术栈

| 类别 | 选型 | 说明 |
| --- | --- | --- |
| 编程语言 | Python 3.10+ | 课程推荐语言，环境现成 |
| 图形界面 | Tkinter | 标准库自带，零安装成本，Windows / macOS / Linux 通用 |
| 版本控制 | Git + GitHub | 功能分支 + Pull Request 审查 |
| 测试 | unittest | `tests/` 下 93 个用例，覆盖进制转换、补码、步骤模型、输入解析与边界值 |
| 文档 | Markdown | 需求文档、演示脚本、AI 记录与 README |
| AI 辅助 | DeepSeek | 文档初稿、代码生成、报错排查，部分模块记录在 [`AI_Prompts_Log.md`](AI_Prompts_Log.md) |

## 快速开始

### 环境要求

- Python **3.10** 及以上（`python --version` 检查；需自带 `tkinter`，Ubuntu / Debian 若缺失可执行 `sudo apt install python3-tk`）
- Git（克隆仓库需要）

### 克隆与运行

本项目**零第三方依赖**，克隆后即可直接运行：

```bash
git clone https://github.com/xingjian9527/cs-basics-visualizer.git
cd cs-basics-visualizer
python src/main.py
```

Windows 也可以直接双击 [`run.bat`](run.bat)：它会优先检测本地 `.venv`（或系统 PATH）中的 Python 和 `tkinter`，缺失时给出中文提示，不会一闪而过。

<details>
<summary>可选：使用虚拟环境（标准工程流程）</summary>

```bash
# 创建并激活虚拟环境
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate

# 本项目当前仅使用标准库，requirements.txt 为预留依赖清单
pip install -r requirements.txt
python src/main.py
```

</details>

### 跑测试

```bash
python -m unittest discover -s tests -v
```

> `tests/test_numeric.py`（36 项）、`tests/test_steps.py`（13 项）与 `tests/test_input.py` 前 38 项均为纯函数测试，可在无图形界面的终端 / CI 中直接运行；`tests/test_input.py` 后 6 项会创建隐藏 Tk 窗口验证界面状态，无显示器时会自动跳过。

## 使用说明

1. 程序打开时默认是 **-20**、**8 位**字长；
2. 改数：在「输入数值」里直接输入并回车，或点下面的示例芯片 `-37` / `-128` / `127` / `0`；
   也支持 `0b`、`0o`、`0x` 前缀（如 `0b1010`、`-0x14`）；
3. 改字长：点 `4` / `8` / `16`；
4. 点 **开始推导**（或按回车）：五格依次点亮，最后停在 ⑤ 补码这一格；
5. 点任意一格（焦点移出输入框后也可按 `1`–`5` 或 `←` `→`）：下方推导区切换为这一步；
6. 底部状态栏一直显示「数值 · 字长 · 补码 · 十六进制」，随时报出结果。

> 演示时建议先试 **负数**（如 `-20`、`-37`），因为正数的原码、反码、补码完全相同；再试当前字长的最小负数（如 8 位下的 **`-128`**），观察「有补码、无原码与反码」的特例。
> 课堂演示的完整台词见 [`docs/demo-script.md`](docs/demo-script.md)。

## 目录结构

```text
.
├── .github/
│   ├── PULL_REQUEST_TEMPLATE.md         # PR 模板
│   └── workflows/
│       └── test.yml                     # 自动单元测试工作流
├── .gitignore
├── README.md                            # 项目主页（本文件）
├── Project_Requirements_and_Design.md   # 需求与设计文档
├── AI_Prompts_Log.md                    # AI 结对编程记录
├── LICENSE                              # 开源协议
├── requirements.txt                     # Python 依赖（当前为空，仅标准库）
├── run.bat                              # Windows 一键启动
├── assets/                              # 截图等静态资源
├── docs/                                # 演示脚本与交接说明
│   ├── demo-script.md
│   ├── handover-ui-input.md
│   ├── handover-ui-detail.md
│   └── merge-conflict.md                # 合并冲突演练记录
├── src/                                 # 源代码
│   ├── main.py                          # 程序入口：窗口、五格、推导区渲染（含未接入模块的回退实现）
│   ├── core/
│   │   ├── numeric.py                   # 纯计算：进制转换、补码、进位链、按权展开
│   │   └── steps.py                     # 步骤模型：不可变 Step 快照与分面板推导步骤生成
│   └── ui/
│       ├── input.py                     # 输入区：数值输入与校验
│       ├── bits.py                      # 位格渲染：符号位、翻转位、进位标记
│       └── detail.py                    # 推导区：五个推导面板与排版工具
└── tests/
    ├── test_numeric.py                  # 核心计算单元测试（36 项）
    ├── test_steps.py                    # 步骤模型单元测试（13 项）
    └── test_input.py                    # 输入校验与状态单元测试（44 项）
```

## 团队分工

| 成员 | 角色 | 负责模块 | 当前状态 | GitHub |
| --- | --- | --- | --- | --- |
| 王书琪 | 组长 / 仓库负责人 | 架构、文档、代码审查、合并 PR | 已完成 | [@xingjian9527](https://github.com/xingjian9527) |
| 张文博 | 核心开发 | 数值推导引擎、应用外壳 | 已合入 `main` | [@ZhangWenbo71](https://github.com/ZhangWenbo71) |
| 李博远 | 界面开发 | 输入区：数值输入与校验 | 已合入 `main` | [@boerry](https://github.com/boerry) |
| 鹿星灿 | 界面开发 | 位格渲染：符号位与翻转位（`src/ui/bits.py`） | 已合入 `main`（待接入主界面） | [@lu0088](https://github.com/lu0088) |
| 赵子墨 | 界面开发 | 推导区渲染：五个推导面板（`src/ui/detail.py`） | 已合入 `main`（待接入主界面） | [@zhaozimo-123](https://github.com/zhaozimo-123) |
| 雷志博 | 核心开发 | 步骤模型（`src/core/steps.py`） | 已合入 `main`（待接入主界面） | [@494335979](https://github.com/494335979) |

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
   例如 `feat(ui): 增加字长切换`、`docs: 补充分工表格`
4. **推送并发起 PR**：`git push -u origin feature/<模块名>`，在 GitHub 上创建 PR 并 @ 组长审查
5. **审查合并**：至少 1 人 Approve 后由组长 squash/merge 到 `main`，删除已合并分支

**提交信息规范**

| 前缀 | 含义 | 示例 |
| --- | --- | --- |
| `feat` | 新功能 | `feat(core): 实现补码进位链` |
| `fix` | 修复缺陷 | `fix(ui): 修正补码面板在 1000px 窗口下被裁切` |
| `docs` | 文档变更 | `docs: 补充分工表格` |
| `refactor` | 重构（不改行为） | `refactor(core): 拆分进制转换函数` |
| `test` | 测试相关 | `test(core): 补充边界值用例` |
| `chore` | 杂项（配置等） | `chore: 添加 .gitignore` |

## 关于 Vibe Coding

这个项目的界面和推导逻辑基本都是「描述需求 → AI 给一版 → 人跑起来看 → 指出问题 → 再改」的循环里长出来的。输入区等模块的关键提问、AI 的回答哪里能用哪里不能信、最后怎么落成代码，整理在 [`AI_Prompts_Log.md`](AI_Prompts_Log.md) 里供复盘参考。

## 已知限制

- 只处理**整数**；IEEE 754 浮点表示不在本期范围，已在设计文档中明确舍弃；
- 字长上限 16 位，够覆盖课程要求，再长屏幕放不下；
- 窗口高度按屏幕自适应，内容超出时推导区可滚动；
- 推导区渲染（`src/ui/detail.py`）、位格渲染（`src/ui/bits.py`）与步骤模型（`src/core/steps.py`）已合入 `main`，但主界面目前仍使用 `src/main.py` 内置的回退实现，尚未接入。

## 开源协议

本项目基于 [MIT License](LICENSE) 开源，欢迎学习与二次开发。

## 致谢

- 课程讲义与任课教师的选题指导
- 各成员在 Vibe Coding 过程中使用的 AI 编程助手
