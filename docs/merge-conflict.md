# 合并冲突演练记录

> 本文对应作业「阶段四：并行开发与合并冲突」。
> 记录一次**真实发生**的合并冲突：把 PR #3 接上最新 `main` 时自然产生

## 1. 冲突是怎么产生的

同一段时间里，两条分支都改了 `README.md`：

| 分支 / PR | 作者 | 对 README 做了什么 |
| --- | --- | --- |
| `docs/readme-real`（PR #7） | 张文博 | **整篇重写**：按程序真实能力重写功能列表、替换运行截图、补全安装步骤与成员表 |
| `docs/design-details`（PR #3） | 王书琪 | **零散修补**：改选题表述、把 `git clone` 的 `<OWNER>/<REPO>` 换成真实地址、把成员表从 4 行扩成 6 行 |

PR #7 先合入 `main`。PR #3 是基于两天前的 `main` 拉出来的，它记录的“旧版 README”已经不是 `main` 上的内容，于是 `git rebase main` 在重放 PR #3 的提交时，两边对同一批行做不同修改 —— 冲突。

冲突落在 PR #3 的两个提交上：

- `60b4681 docs: 修正 README 表述`
- `7e5f4e3 docs: 统一模块表与分工表口径，补全 README 选题与克隆地址`

## 2. 冲突现场

执行 `git rebase main` 后立刻停下：

```text
CONFLICT (content): Merge conflict in README.md
error: could not apply 60b4681... docs: 修正 README 表述
hint: Resolve all conflicts manually, mark them as resolved with
hint: "git add/rm <conflicted_files>", then run "git rebase --continue".
```

`git status` 显示 rebase 正在中途、停在哪个提交、还剩几个提交，以及冲突文件：

![rebase 中途的 git status：interactive rebase in progress、both modified: README.md](../assets/merge-conflict-status.png)

关键信息三行：

```text
interactive rebase in progress; onto 5a37229
Unmerged paths:
        both modified:   README.md
```

`README.md` 里出现了冲突标记：

```text
<<<<<<< HEAD
（main 上 #7 重写后的成员表）
=======
（PR #3 分支上的旧成员表）
>>>>>>> 60b4681 (docs: 修正 README 表述)
```

## 3. 为什么整体采用 main 的版本

三个候选方案：

| 方案 | 问题 |
| --- | --- |
| 逐行手工合并 | README 已被 #7 整篇重写|
| 保留 #3 的旧版 | 但是 #7 的截图和功能列表更准确 |
| **整体采用 main 版** | #3 里对 README 的修改已被 #7 覆盖，内容不丢失；#3 真正有价值的改动在另外两个文件 |

决定：**README.md 整体采用 `main` 的版本**，`AI_Prompts_Log.md` 与 `Project_Requirements_and_Design.md` 的修改全部保留。

## 4. 解决过程

```bash
# 1. 取 main 上的 README 覆盖冲突文件
git checkout main -- README.md

# 2. 标记为已解决
git add README.md

# 3. 继续 rebase
git rebase --continue

# 4. 若该提交的改动已被完全吸收，git 会提示没有内容可提交，跳过它
git rebase --skip
```

第二个冲突（`7e5f4e3`）用同样方式处理。全部重放完成后：

```text
Successfully rebased and updated refs/heads/docs/design-details.
```

因为 rebase 改写了提交历史，推送需要强推，但用 `--force-with-lease` 而不是 `--force`：一旦远端有别人的新提交，它会拒绝推送，不会误删别人的工作。

```text
$ git push --force-with-lease
 + 7e5f4e3...67bb4e7 docs/design-details -> docs/design-details (forced update)
```

## 5. 解决后的验证

| 检查项 | 命令 | 结果 |
| --- | --- | --- |
| README 与 main 一致 | `git diff main -- README.md` | 输出为空 ✅ |
| 无残留冲突标记 | 搜索 `<<<<<<<` / `=======` / `>>>>>>>` | 无 ✅ |
| 设计文档改动仍在 | 检查 §2.3 最终选题、§4.1 架构图、§6.1 任务分工、§8 自检 | 均在 ✅ |
| 代码未被破坏 | `python -m unittest discover -s tests` | `Ran 80 tests ... OK` ✅ |
| 提交历史线性 | `git log --oneline --graph` | 5 个提交依次叠在 `5a37229` 之上 ✅ |

最终提交图：

```text
* 67bb4e7 docs: 统一模块表与分工表口径，补全 README 选题与克隆地址
* 9658cd0 docs: 补回第 6 节父级标题，统一第 8 节标题表述
* 4aea267 docs: 修复架构图路径并补回最终选题与分工表
* dde2f6f docs: 重写AI结对编程记录并补充README 说明
* 106b0bf docs: 细化演示步骤设计与视觉约定
* 5a37229 docs: 按程序真实能力重写 README，替换运行截图 (#7)
```

## 6. 经验

1. **冲突的根源是“同一个文件被两个人改”** README 同时承载项目介绍和协作信息，是最容易被多人同时动的地方。
2. **rebase 之前先 `git fetch` 看清 `main` 上发生了什么**。如果早发现 #7 重写了 README，PR #3 里就不该再改 README。
3. **rebase 之后必须重新 review**。GitHub 的分支保护设置了 `dismiss_stale_reviews`，强推会让旧批准失效 —— 这不是麻烦，是保证“被合并的代码真的被人看过”。
4. **强推用 `--force-with-lease`**，不要用 `--force`。
