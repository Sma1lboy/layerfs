# macOS 上用 FSKit 代替 NFS 挂载：第 1、2 步的结果

2026-12-27，macOS 27.3.1，M4 Pro，Xcode 26.6（SDK 26.5），LayerFS 2.0.1 官方包。

**结论：按现有数据推算，不值得接 FSKit，没直接验证。先改 NFS。** 直通目录的 FSKit 卷要签名才能跑，决定先不跑。下面的 FSKit 数字来自苹果自带的 FAT32 模块，它在 macOS 27 上就是 FSKit。

## 对照

中位数。小文件 4 KB，每轮 1 万个，4 轮；FAT32 每轮 2000 个。仓库测试 3 到 8 轮。

| | 普通磁盘 | LayerFS 2.0.1 NFS | NFS 原型 | FSKit（苹果 FAT32，内存盘） |
|---|---|---|---|---|
| 建小文件，1 线程，每个 | 61 µs | 536 µs | 256 µs（同场 NFS 478） | 7583 µs |
| 建小文件，8 线程，每个 | 33 µs | 176 µs | 107 µs（同场 NFS 165） | 4053 µs |
| stat，热 / 冷 | 2 / 11 µs | 2 / 29 µs | 没单独测 | 2 / 224 µs |
| 读小文件，热 / 冷 | 14 / 86 µs | 42 / 133 µs | 没单独测 | 17 / 2444 µs |
| 顺序写 1 GB | 5148 MiB/s | 794 MiB/s | 没单独测 | 1272 MiB/s |
| 顺序读 1 GB，热 / 冷 | 18.1 / 2.0 GiB/s | 17.4 / 5.3 GiB/s | 没单独测 | 18.6 / 6.5 GiB/s |
| 查一个不存在的名字（一次往返） | 没单独测 | 23 µs | 没单独测 | 74 µs |
| git clone，1 万个文件 | 3.0 s | 8.0 s | 5.6 s | 没测 |
| git status，热 | 0.17 s | 0.14 s | 0.07 s | 没测 |
| bun install，10.4 万个文件，缓存已热 | 1.8 s | 41.6 s | 36.4 s | 没测 |
| cargo 并行编译 layerfs-daemon | 19 s | 22 s | 20 s | 没测 |

- 磁盘的冷数据来自 SSD 上的 APFS 映像。冷 = 真卸载再挂载；`purge` 要 sudo，没用。
- FAT32 不能代表我们自己的模块：它不存扩展属性，也会多写 `._` 文件，格式本身也慢。能参考的是 74 µs 的往返，里面含 FAT32 自己的查找时间。
- 别人在 macOS 27.2 上测 macFUSE 的 FSKit 后端，建小文件约 340 到 370 个/秒：<https://github.com/kurok/ntfs-macos/blob/main/docs/spikes/M5-perf.md>。

功能：

| | 普通磁盘 | NFS | FSKit |
|---|---|---|---|
| Unix socket、命名管道 | 能 | 不能 | 不能。FAT32 上报 ENOTSUP；macFUSE #1244 说请求到不了文件系统；头文件里 `createItem` 只写了文件和目录 |
| SQLite WAL | 能 | 退回 delete | 能 |
| mmap 写、flock | 能 | 能 | 能（flock 只在本机内核里） |
| 重音、假名、韩文的 NFD 名字 | 能 | 能打开，但列出来变成 NFC | FAT32 列成 NFD；自己的模块能不能原样保留，没测 |

## FSKit 能不能做

- 目录或 URL 作来源：支持，macOS 26 起有 `FSPathURLResource` 和 `FSGenericURLResource`。苹果有直通目录的官方样例，本机不签名能编译。
- 不用 sudo：能。普通用户同时挂了两个苹果自带的 FAT32 卷。
- xattr 有接口。文件锁没有接口。
- 签名：要付费开发者账号。免费账号会被 Xcode 拒绝，不签名会被系统杀掉（来自别人的记录，没自己试）。
- 用户要在「系统设置 > 通用 > 登录项与扩展 > 文件系统扩展」里手动打开。
- macOS 27 加了内核数据缓存 `DataCacheHandler`。要 Xcode 27 的 SDK，没测。
- 苹果工程师在开发者论坛说：「FSKit isn't currently at a place where it can properly support a network file system」。同一帖有人报告，URL 来源的卷 `fsync` 返回成功，但模块收不到调用：<https://developer.apple.com/forums/thread/842736>。
- macFUSE 作者说 FSKit 在部分负载下比内核后端慢一个数量级（macfuse/macfuse#1209）。写很多之后忙几小时、卸载卡住：#1246。挂载多次后扩展被停用：#1232。

## NFS 的时间花在哪

单线程建一个 4 KB 文件：12.5 次请求，561 到 569 µs。

| | 每个文件 |
|---|---|
| LayerFS 服务端，含 SQLite | 约 85 µs |
| 服务端发回复 | 约 25 µs |
| macOS 客户端、回环网络、等待 | 约 450 µs |

客户端先建文件，再为系统自动写的 `com.apple.provenance` 建一个 `._` 文件，还要绕一趟 `doubleagentd`。bun install 每个文件 26 次请求，其中 11.5 次是给 `._` 的。

三条猜测：

1. 并行处理、乱序回复：试了，没有变快，1 线程和 8 线程都没有收益。
2. 合并事务：没试。服务端总共约 85 µs，全省掉也只快 15%。WRITE 本来就不落盘（`synchronous=OFF`）。
3. 减少 LOOKUP、GETATTR：客户端源码里 SETATTR 和关闭文件后会自己作废缓存，服务端和挂载参数管不到。能减的是 `._`。

试过的改动：

| | 建小文件，1 线程 | bun install |
|---|---|---|
| 只换 Unix socket | 478 → 397 µs | 约 41 s，和同场 NFS 的 45 s 差不多 |
| Unix socket，并拒绝所有 `._` | 没单独测 | 28 s |
| 原型：Unix socket，并只拒绝建文件时系统自动写的那次 `._` | 478 → 256 µs | 41.6 → 36.4 s |

拒绝所有 `._` 会让 `cp`、`ditto`、`xattr -w` 报错，不能用。原型下这些工具都正常，用户自己的属性还在。

原型里 1 万个文件 commit、卸载、重挂后校验和一致。`layerfs-nfs` 现有测试在开关关闭时全过，开着没跑。没做断电测试。

原型的风险：

- 它靠「刚建好的文件，头两次 `._` 请求」来认系统自动写的属性。不带这个标记的进程，建完文件马上设属性会失败，属性丢失，quarantine 也一样。后来查到 launchd 起的系统程序就不带标记。所以正式改动里它默认关闭，见下一节。
- 文件会少掉 `com.apple.provenance`。LayerFS 现在卸载时也会丢掉它。
- bun 复制文件时会再写一次属性，所以只快 12%。

## 建议

NFS 上做两处：换 Unix socket；处理自动写的 `._`。估计 300 到 500 行加测试。小文件约快 1.9 倍，bun install 大约 28 到 36 秒，追不上磁盘的 1.8 秒，因为 bun 在磁盘上用的是整包克隆。

FSKit 建一个文件估计要 5 到 7 次往返，每次约 75 µs，再加 LayerFS 自己的约 100 µs，合计 480 到 630 µs，不比现在的 NFS 快。这是推算，要签名后跑直通样例才能确认。它确定能带来的只有 WAL。

## 如果以后接 FSKit（第 4 步）

- 新的 Swift 扩展和承载它的 App：约 2000 到 3000 行，加签名、公证、安装和引导用户打开开关。
- 扩展在沙盒里，要和 daemon 通信。这一跳要新协议，约 1000 行，还会再加一次跨进程。
- daemon 侧新路由，对应 `layerfs-vfs` 的 `RequestServices`：参考 `layerfs-fuse` 的 4600 行，估 2000 到 3000 行。
- `KernelRoute` 加一种，挂载、commit 前刷盘、强制卸载、commit 后让内核缓存失效，各要重写。
- 最大的风险：commit 前要保证内核里的数据都到了 daemon，而 `fsync` 可能到不了模块；其次是缓存失效和卸载卡住。

## 没测到

直通样例的真实速度；`DataCacheHandler`；FSKit 上的 git、bun、cargo；扩展连本机 daemon 的方式；macFUSE（没装）；真正清空系统缓存的冷读。

机器上有别的任务，1 分钟负载多在 4 到 11。每项开始前等到低于 11，仓库测试中途有几轮超过 11；`data/` 里每条都带负载。`var.jsonl` 那组最吵，结论以 `var2.jsonl` 为准，并行那项只有吵的数据。

`nfs-trial.patch` 是实验代码，写死了 `/tmp` 路径，不能合并。

## 后续：正式改动和新开工作目录

正式改动在两个分支上，都从 upstream/main 开：`nfs-small-files` 换 Unix socket，挂不上就用 TCP；`nfs-skip-provenance` 叠在它上面，加默认关闭的「跳过系统标记」。

建小文件，每个，5 轮中位数：

| | 官方 2.0.1 | 换 socket | 再跳过系统标记 |
|---|---|---|---|
| 1 线程 | 489 µs | 409 µs | 259 µs |
| 8 线程 | 166 µs | 159 µs | 112 µs |

同一个 Bun 大仓库新开一份工作目录，开到第 10 份：

| | git worktree 加 APFS 克隆 | LayerFS 2.0.1 |
|---|---|---|
| 前 5 份 / 第 10 份 | 2.9 / 2.9 秒 | 0.7 / 0.7 秒 |
| 每份磁盘 | 约 213 MB | 约 1 MB |
| 一次性导入 | 无 | 48 秒，5.8 GB |

数据：`final-small-files.jsonl`、`final-repo.jsonl`、`open.jsonl`。`final-repo.jsonl` 里 bun install 那几轮机器较忙，三者看不出明确差别。
