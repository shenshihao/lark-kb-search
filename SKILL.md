---
name: lark-kb-search
version: 1.0.0
description: "飞书知识库检索：搜索知识库文档，支持按系统分类、关键词过滤、结果排序。当用户需要在知识库中查找业务文档、技术问题、配置说明时使用。"
trigger_keywords: "搜索、查找、查询文档、看看有没有、谁知道、哪个文档、哪里有、在哪、配置在哪、接口在哪"
metadata:
  requires:
    bins: ["lark-cli", "python3"]
  cliHelp: "python scripts/kb_search.py --help"
---

# kb（知识库检索）

**核心能力：** 基于飞书 Search v2 API，统一搜索知识库中的文档、Wiki、表格。

## 触发关键词

当用户消息包含以下关键词时，OpenClaw 将自动调用此 Skill：
- 搜索相关：搜索、查找、查询文档
- 查找相关：看看有没有、谁知道、哪个文档、哪里有、在哪

## 安装

```bash
# 复制到 OpenClaw 服务器
scp -r lark-kb-search user@server:~/.openclaw/skills/
```

## 使用方法

用户直接提问即可自动触发，例如：
- "搜索一下低延时相关文档"
- "查找配置相关的文档"
- "看看有没有接口调用的例子"

## 脚本参数

| 参数 | 说明 |
|------|------|
| `--query` | 搜索关键词 |
| `--system` | 系统分类：`低延时`、`顶点`、`all`（默认） |
| `--page-size` | 每页数量（默认 10） |
| `--format` | 输出格式：`text`（默认）或 `json` |

## 依赖

- Python 3.6+
- lark-cli（已配置好认证）

## 知识库结构

| 系统 | space_id | 说明 |
|------|----------|------|
| 星河（主知识库） | 7628219860123667634 | 包含所有分类 |

## 权限

| 操作 | 所需 scope |
|------|-----------|
| 搜索云空间对象 | `search:docs:read` |

## 文件结构

```
lark-kb-search/
├── SKILL.md
├── references/
│   └── lark-kb-search.md
└── scripts/
    └── kb_search.py
```
