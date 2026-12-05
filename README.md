# host-surface-audit

宿主侧写入面审计：测绘 AI 编程助手在仓库之外留下了什么。

针对 Claude Code 2.1.337 的 Linux 构建。判据与路径与产品绑定，但测绘方法（隔离 HOME + 快照差分）通用。

## 为什么不能只看仓库

助手运行在开发者机器上，会写用户配置、会话状态、桌面协议处理器、全局 git 排除。这些文件在 `~` 下，与当前仓库无关，却可能影响之后打开的每一个项目。仓库内的 `.gitignore` 管不到它们。

一次授权之后，隔离 HOME 里出现：

```
.config/git/ignore                         31 字节
.local/share/applications/claude-code-url-handler.desktop
.claude.json                               machineID / userID
.claude/history.jsonl
.claude/projects/<path>/*.jsonl
.npm/_logs/*
```

其中全局 git 排除会传播到从未运行助手的其他仓库。

## 使用

```bash
python -m hostaudit
```

输出按类别列出命中文件、权限、大小与哈希前 16 位：

```
HOME = /path/to/home

[全局 git 排除]
  /path/to/home/.config/git/ignore  权限=0o664 大小=31 sha=1a377e8e10315d1e
    | **/.claude/settings.local.json

[桌面协议处理器]
  .../claude-code-url-handler.desktop  权限=0o664 大小=275
    | Exec=".../claude.exe" --handle-uri %u
```

作为库使用：

```python
from hostaudit import collect
r = collect("/path/to/home")
print(r["global-git-ignore"])
```

## 判据

不是"文件存在就有问题"。`.claude.json` 和会话记录是正常运行必然产生的。需要关注的是：

- `.config/git/ignore` 中是否出现 `**/.claude/settings.local.json`
- `.desktop` 中 `Exec` 指向的二进制路径是否符合预期
- 相对基线的宿主侧新增文件

## 测绘方法

`experiments/` 下是产出原始数据的脚本：

- `hostmap3.sh`：隔离 HOME + 快照差分，带三组对照
- 用法：`bash hostmap3.sh <case> <noprompt|deny|approve>`

脚本依赖预热过的 HOME 模板，避免引导页干扰。模板制作步骤见 `docs/method.md`。

## 测试

```bash
python -m unittest discover -s tests
```

15 项，覆盖空 HOME、ignore 识别、协议处理器、身份文件、会话记录、npm 日志与哈希函数。

## 边界

- 只验证了 Linux 2.1.337，Windows 未做完整快照
- 写入清单是观测集合，不是完整枚举
- URL 处理器的可执行性依赖终端环境，本环境直接调用返回 `Couldn't open a terminal`
- 跨仓库传播只证明全局 excludes 一条介质

## 许可

MIT
