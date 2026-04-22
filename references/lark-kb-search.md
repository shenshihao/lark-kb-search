# kb +search（知识库文档检索）

> **前置条件：** 先阅读 [`../lark-shared/SKILL.md`](../lark-shared/SKILL.md) 了解认证、全局参数和安全规则。

在飞书知识库中搜索文档。支持按系统分类、关键词搜索、时间范围筛选。

## 命令

```bash
# 基础搜索（搜索所有知识库）
lark-cli kb +search --query "融资开仓"

# 搜索指定系统
lark-cli kb +search --query "低延时" --system 顶点
lark-cli kb +search --query "顶点" --system 低延时

# 只搜标题
lark-cli kb +search --query "接口调用" --only-title

# 按时间范围搜索
lark-cli kb +search --query "问题解决" --time-range "2026-04-01,2026-04-22"

# 组合条件
lark-cli kb +search --query "融资" --system 顶点 --sort CREATE_TIME

# 搜索所有知识库不过滤系统
lark-cli kb +search --query "账户" --system all
```

## 参数

| 参数 | 必填 | 说明 |
|------|------|------|
| `--query` | 是 | 搜索关键词 |
| `--system` | 否 | 系统分类：`低延时`、`顶点`、`all`（默认 all） |
| `--only-title` | 否 | 是否只搜索标题（默认 false） |
| `--time-range` | 否 | 时间范围，格式 `YYYY-MM-DD,YYYY-MM-DD` |
| `--sort` | 否 | 排序方式：`DEFAULT`、`CREATE_TIME`、`EDIT_TIME`、`OPEN_TIME` |
| `--page-size` | 否 | 每页数量（默认 10，最大 20） |
| `--page-token` | 否 | 分页标记 |

## 系统分类

| system 值 | 说明 | space_id |
|-----------|------|----------|
| `低延时` | 低延时系统文档 | 星河知识库 |
| `顶点` | 顶点系统文档 | 星河知识库 |
| `all` | 搜索所有系统 | 星河知识库 |

> **注意：** 当前所有文档都在"星河"知识库（space_id: 7628219860123667634）中，`--system` 参数主要用于结果筛选，不影响搜索范围。

## 知识库文档类型

| 类型 | doc_types | 说明 |
|------|-----------|------|
| Word 文档 | `DOCX` | .docx 文件 |
| Excel 表格 | `SHEET` | .xlsx 文件 |
| Wiki 节点 | `WIKI` | 知识库节点 |

## 输出格式

返回搜索结果，包含：
- `title_highlighted`：标题（可能含高亮标签 `<h>`）
- `summary_highlighted`：摘要（可能含高亮标签 `<hb>`）
- `url`：文档链接
- `doc_types`：文档类型
- `update_time_iso`：最后更新时间

## 权限

需要 `search:docs:read` scope。

## 参考

- [lark-doc-search](../lark-doc/references/lark-doc-search.md) -- 底层搜索能力
- [lark-shared](../lark-shared/SKILL.md) -- 认证和全局参数
