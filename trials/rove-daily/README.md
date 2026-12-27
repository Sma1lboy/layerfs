# 用 LayerFS 会话在 Rove 里日常干活：实测

2026-12-27，macOS 27.3.1，M4 Pro，内置盘。Rove origin/main b5110b90bc（0.9.355），LayerFS 用 `nfs-small-files` 的构建（bf32c3664）。单独的 Rove 沙箱，不碰正在用的后台。

**结论：现在还不能给日常任务用，先要解决 macOS 的网络卷权限。** 权限没点时，会话会一直卡住，没有报错。权限没问题的进程里，测试结果和 worktree 一样，开关快很多。

## 对照

| | LayerFS | git worktree |
|---|---|---|
| 开一个会话（6 遍中位数） | 0.47 秒 | 3.9 秒；有预热 0.53 秒 |
| 关一个会话 | 0.82 秒 | 10.5 秒 |
| 每个仓库第一次 | 导入 75 秒，5.2 GB | 无 |
| 首次 `bun run setup` | 12.5–14.4 秒 | 3.6–8.0 秒 |
| 类型检查（3 遍） | 18.9 秒 | 18.6 秒 |
| pre-pr 快速检查，过（2 遍） | 75、91 秒 | 77、90 秒 |
| 网页构建（3 遍） | 4.6 秒 | 4.4 秒 |
| 网页测试（2 遍） | 85、87 秒 | 78、79 秒 |
| 单测，另有 2 个会话跑类型检查（1 遍） | 448 秒 | 464 秒 |
| `bun install`，没变 | 1.6–3.4 秒 | 1.5–1.8 秒 |
| 补 3 个包、8013 个文件 | 10.0 秒 | 3.1 秒 |
| 补 4 / 8 个包、约 1300 个文件 | 4.9 / 4.9 秒 | 1.9 / 1.5 秒 |

单测两边红同样 4 个，`test:socket` 两边红同样 3 个。网页测试 LayerFS 红 5 个，worktree 红 1 个：多出来的是因为那些测试依赖文件顺序。在 worktree 里按 LayerFS 的字母顺序跑，结果完全相同。

单测单独跑的两轮（`checks.txt`）机器负载差很多，时间不能比。5 个会话同时跑单测那一轮把负载推到 52，作废，不收录。

## 权限

- LayerFS 在 Mac 上是 NFS 挂载，macOS 当它是网络卷。tccd 日志在引擎第一次卡住的同一秒记下 `kTCCServiceSystemPolicyNetworkVolumes` 的 `AUTHREQ_PROMPTING`，责任程序是 `tmux`，发起的是 Magpie 自带的 `claude`。
- 没有答复之前 `open()` 不报错也不返回。最长看到 17 分半，是我杀掉的。`kill -9` 有效。
- 从 launchd 起的 `node`、`bun` 都这样。沙箱的 Rove 后台改由 launchd 起以后，`add --workspace layerfs` 60 秒没有返回，卡在 `git fetch`。从终端起的没事。
- 卡住的进程会拖住恢复：`umount -f` 超过 60 秒，杀掉那个进程后立刻恢复。
- 试读可行：`/bin/ls <挂载>`，3 秒超时加 SIGKILL。有权限时 5 毫秒返回，没有时 3 秒后被杀，不留进程（`scripts/probe.js`）。它只能查 Rove 自己，查不到 Magpie 这类另外起的程序。

## 丢数据

- `kill -9` LayerFS 的 daemon：同一个 Store 的会话全部断开，共用一个 daemon。Rove 16–28 秒后重新挂上，回到最近一次存档。存档之后的文件和 git 提交都没了；从没存过档的会话回到刚开的样子。
- Rove 的提示：「LayerFS stopped: <会话>. The folder is back at checkpoint 1. Later changes are gone. Restart the engine if it reports errors.」写了回到哪，没写丢了哪些文件、也没提 git 提交。有客户端连着才会发出。
- 正常重启 Rove 后台：没丢东西，终端和引擎都还在。
- 引擎每轮开始和结束各存一次档，所以引擎干活时最多丢当前这一轮。

## 没测到

`claudecpa` 完整一轮（等权限），流程是用 `agy` 走通的；在网页或 TUI 里看提示；重启 Mac；`rove-desktop`。
