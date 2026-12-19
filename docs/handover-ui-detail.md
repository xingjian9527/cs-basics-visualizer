# 推导区模块 · 交接说明

**模块**：`src/ui/detail.py`　**分支**：`feature/ui-detail`　**状态**：可直接接入主界面（改一个方法即可）

---

## 一句话说清这个模块干了什么

五格点开之后那块「把这一步摊开给你看」的版面，全在这一个文件里。

它只回答**怎么摆**：位串、商余数、进位链、位权一律从 `core.numeric.Model` 取，自己不算任何一个结果；唯一的例外是补码竖式里那次一位加法，那是为了把进位画在正确的列上，算完还要和 `Model` 对一遍，不一致就以 `Model` 为准。

## 能力清单

| 格子 | 摊开讲的东西 |
|---|---|
| ① 十进制 | 这个数落在哪个字长的范围里（4/8/16 三行对照，当前字长标蓝）+ 按权展开 `2×10¹ + 0×10⁰ = 20` |
| ② 二进制 | 短除阶梯（除数、被除数、商、余数一列排开）+ 位权标尺（MSB 2⁴…2⁰ LSB）+ 按权展开复核 + 每 4 位一组 |
| ③ 原码 | 符号位红底、竖线隔开 + 数值位怎么补零 + 分组对齐 + 值域与 ±0 |
| ④ 反码 | 原码→反码上下两行对照，取反的位标橙 + 值域与 ±0 |
| ⑤ 补码 | 反码 +1 的竖式（进位画在列上方）+ 进位链（被改写的位标黄）+ 按负权展开验算 + 取反加一的可逆校验 |

四件排版工具，都是独立函数，换个面板也能用：

| 函数 | 用途 |
|---|---|
| `bit_row(bits, marks=…, sign=True)` | 分组对齐的位格；从最低位起每 4 位一组，组下标出十六进制；符号位红底并插一条竖线（竖线落在组内部，不破坏 4 位一组） |
| `mono_stack(rows)` | 竖式：逐字成列，行间可插横线，各行长度不同也会右端对齐 |
| `division_ladder(rows, base)` | 短除阶梯：`2 │ 20 … 0`，商落到下一行，超过 8 层自动压紧行距（16 位要 11 层） |
| `expand_block(bits, base, leading_negative)` | 按权展开：逐位乘回来再相加，返回总和，调用方直接拿它做验算 |

## 交付物

| 文件 | 内容 | 行数 |
|---|---|---|
| `src/ui/detail.py` | 五个推导面板 + 四件排版工具 | 696 行 |
| `assets/detail-dec.png` | 十进制格：-20，范围表 + 按权展开 | — |
| `assets/detail-bin.png` | 二进制格：-20，短除阶梯 + 位权标尺 | — |
| `assets/detail-orig.png` | 原码格：-20，符号位 + 补零 | — |
| `assets/detail-inv.png` | 反码格：-20，逐位取反对照 | — |
| `assets/detail-comp.png` | 补码格：-20，进位竖式 + 进位链 | — |
| `assets/detail-orig-128.png` | 边界：-128 没有原码那一屏 | — |
| `docs/handover-ui-detail.md` | 本文 | — |

截图都是**真实主窗口**截的：把 `App._render_detail` 临时指到本模块，再走正常的「输入 → 推导 → 点格子」，不是单独拼一个 Tk 窗口拍出来的。

## 接口

```python
from src.ui import detail

frame = detail.render("comp", model, parent)   # -> tk.Frame，还没 pack
frame.pack(fill="both", expand=True)
```

- `key`：`"dec" | "bin" | "orig" | "inv" | "comp"`，认不出的按十进制处理，不会抛异常；
- `model`：`core.numeric.describe(value, width)` 的返回值，一个字段都不用自己再算；
- `parent`：可以省。省了就挂在默认根窗口上，调用方再 `frame.pack(in_=body)` 塞进推导区（Tk 允许，我实测过）；显式传 `parent` 更直观。

## 组长接入：改一个方法

`src/main.py` 现在自己写了一整套 `_render_dec / _render_bin / _render_orig / _render_inv / _render_comp`。接进来只需要把 `_render_detail`（第 477 行起）里调 `renderer(body, self.model)` 那一行换掉：

```python
from src.ui import detail          # 顶部 import 区，和 from ui.input import ... 放一起

    def _render_detail(self):
        for child in self.detail_body.winfo_children():
            child.destroy()
        self.canvas.yview_moveto(0)

        if self.model is None:
            self._render_stale()
            return

        body = tk.Frame(self.detail_body, bg=CARD)
        body.pack(fill="both", expand=True, padx=20, pady=16)

        detail.render(self.current, self.model, body).pack(fill="both", expand=True)
        self._sync_scrollbar()
```

跑起来对一遍五格，确认无误后再删 `main.py` 里那五个 `_render_*` 方法（以及只给它们用的私有小工具）。**两版可以并存**：`_render_detail` 只改这一行，旧方法留在文件里不影响运行，出问题回滚一行就行——建议 PR 里就这么合，减少一次大删大改。

## 尺寸与滚动

- 面板不设固定宽高，全部左对齐（`anchor="w"`），比窗口宽的内容自己往右排；
- 说明文字的 `wraplength` 绑在容器 `<Configure>` 上，主窗口从 1000 拖窄到 700 也只会多折两行，不会横着溢出；
- 内容高于可视区时由 `main.py` 的 `canvas` + `vbar` 滚动，本模块不自己造滚动条，也不抢滚轮事件。

## 配色

`BORDER / CARD / FAMILY / PRIMARY / PRIMARY_DARK / TEXT / TEXT_MUTED` 从 `ui.input` import（那边已经定义过，避免两套色号各写一遍）。

位格的语义色在本文件顶部定义，和 `main.py` 的 `BitRow` 是同一套含义：

| 颜色 | 含义 |
|---|---|
| 红底 `#FDECEA / #D93025` | 符号位 |
| 橙底 `#FFF4E5 / #B45309` | 这一位被取反了 |
| 黄底 `#FEF3C7 / #92400E` | 这一位在加一时被改写 / 产生了进位 |
| 蓝字 `#EDF2FB / #1F4FB8` | 1 |
| 灰字 `#F7F9FC / #6B7280` | 0 |
| 更浅的灰 `#F3F4F6 / #9CA3AF` | 这个数在这一格里没有这一位（-128 的原码） |

## 我是怎么验的（你可以照着重跑）

1. **冒烟**：4/8/16 位 × `[-lo, -lo+1, -3, -1, 0, 1, 3, hi-1, hi]` × 五个面板 = 135 屏，全部 `render()` 成功、无异常；
2. **自洽断言**（每个字长遍历全值域，不是抽样）：
   - 竖式余数倒着读 == `model.binary`；
   - 按权展开的和 == `|value|`；
   - 补码按负权展开的和 == `value`；
   - 取反加一回 == `|value|`；
   - 负数时「反码 + 1」== 补码（列对齐后逐位比）。
   全部通过，失败数 0；
3. **视觉**：六张截图逐格看过，改掉了三处真实缺陷（见 `AI_Prompts_Log.md` 记录十）。

## 需要你注意的四件事

**一、推送卡在「没有写权限」，不是代码问题。** 三次提交已经在本地 `feature/ui-detail` 上，`git push` 被上游拒了：

```
remote: Permission to xingjian9527/cs-basics-visualizer.git denied to zhaozimo-123.
fatal: unable to access ... : The requested URL returned error: 403
```

`zhaozimo-123` 是今天新注册的账号，还不是这个仓库的 collaborator。两条路选一条：

1. **让组长加 collaborator**（推荐，之后能直接推）：仓库 → Settings → Collaborators → Add people → 搜 `zhaozimo-123`，接受邀请后 `git push -u origin feature/ui-detail`，再从仓库页面点 Compare & pull request；
2. **走 fork**（不用等别人）：在自己账号下 Fork 一份，然后

```
git remote add fork https://github.com/zhaozimo-123/cs-basics-visualizer.git
git push -u fork feature/ui-detail
```

再到上游仓库的 Fork 提示条上点 Compare & pull request，base 选 `main`、head 选 `zhaozimo-123:feature/ui-detail`；PR 正文可以直接整段粘 `pr-body.md`（在仓库外、主目录里）。

提交作者已经改成 `赵子墨 <371089153+zhaozimo-123@users.noreply.github.com>`，会正确归到这个账号名下，不用再改。

**二、`-128 / -32768` 不是报错，是一屏解释。** `Model.orig` / `Model.inv` 在这两个值上是 `None`（绝对值占满整个字长，没有位置留符号）。第③④格走 `_no_representation()`：先算「为什么放不下」，再讲「补码为什么可以」（最高位当负权 -2^(w-1)）。五格里的格子文本仍由 `main.py` 决定（现在是「无此表示」），**不要**把它改成异常或空白。

**三、二进制格只处理绝对值。** 第②格用的是 `model.binary`（`|value|` 的位串），负号不写进 0/1，这是教学设计——要让符号也占一位就看第③格。面板底部有一行提醒学生这件事。

**四、我没碰别人的文件。** 只新增 `src/ui/detail.py`、本文、六张截图，外加 `AI_Prompts_Log.md` 末尾一条记录。`main.py`、`ui/bits.py`、`ui/input.py`、`core/steps.py`、`tests/` 一行没动。

## 我做的取舍，答辩可能会问

| 决策 | 原因 |
|---|---|
| 一个字符一个 `Label`，不用一整串等宽文本 | 等宽字体在 Windows 125% / 150% 缩放下度量并不一致，一整串字符串排版，竖式的列在 16 位时会歪 1–2 像素；逐字成列才能保证「进位写在第 16 列」这种要求成立 |
| 竖式用 `grid` 对齐，不用空格对齐 | 左侧是中文标签（「进位」「反码」「＋ 1」），中文宽度和等宽字符对不上，靠空格凑必然歪 |
| 显示层再算一遍一位加法 | 只为知道进位落在哪一列；`Model` 没有「进位在哪一列」的信息，只有「补码是什么」。算完和 `Model` 交叉校验，不一致时显示 `Model` 的值——界面层永远不擅自改数 |
| 短除阶梯超过 8 行就压紧行距 | 16 位最多 11–16 层，不压紧要多滚大半屏，学生滚下去就看不到上面的商了 |
| 十六进制标签放在 4 位组**下面**，不放在右边 | 「分组对齐」这件事本身就是竖着看的：一组 → 一位，标签贴着组，眼睛不用左右跳 |
| 边界值单独一屏，不给红字报错 | -128 = `0x80` 是这一课最值得停一下的地方，处理成「错误」学生就只记住「特殊」，记不住「为什么」 |
| 只 import `ui.input` 的色号，不 import `main` | 主窗口会换掉这个模块，模块反过来依赖主窗口就成环了；色号在 `input.py` 里，是唯一的中立来源 |

## 没做的部分

- **4 位字长的截图**：版面完全一样，只是分组只剩一组；需要的话补一张。
- **逐格动画 / 分步播放**：`main.py` 有 `_play` 机制，本模块是静态版面。要拆步的话，`_section()` 的返回值和 `mono_stack()`/`expand_block()` 都是独立的，按小节逐步 `pack` 就能做出来。
- **单元测试**：按分工 `tests/` 归 steps 负责人，本模块的校验是上面第 2 条那套全值域断言，没有落成测试文件（它要建 Tk 根窗口，进 CI 还得处理无显示器的情况）。
