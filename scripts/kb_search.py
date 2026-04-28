#!/usr/bin/env python3
"""
lark-kb-search: 飞书知识库搜索
用法: python kb_search.py --query "关键词" [--system 低延时|顶点|all] [--page-size 10] [--expand]
"""

import argparse
import json
import subprocess
import os
import re

# 知识库配置
KNOWLEDGE_SPACE_ID = "7628219860123667634"

# 查询扩展词库（近义词/相关概念）
QUERY_EXPANSIONS = {
    # 交易时段相关
    "交易时段": ["申报时间", "业务时段", "交易时间", "可交易时间", "禁止申报", "禁用时段"],
    "禁用": ["禁止", "不允许", "无法申报", "暂停"],
    "申报": ["委托", "下单", "交易申报"],

    # 折算率相关
    "折算率": ["折算比例", "折算系数", "担保比例", "折算"],
    "担保比例": ["维持担保比例", "风控比例", "平仓线", "警戒线"],

    # 资金相关
    "可用余额": ["可取余额", "资金余额", "账户余额", "可用资金"],
    "可取余额": ["可用余额", "资金余额", "可取资金"],

    # 交易相关
    "开仓": ["买入", "建仓", "融资开仓"],
    "平仓": ["卖出", "了结", "融资平仓"],
    "补仓": ["追保", "追加保证金"],
    "强平": ["强制平仓", "强行平仓"],

    # 错误相关
    "报错": ["错误", "失败", "异常", "问题"],
    "两融报错": ["融资报错", "融券报错", "两融错误", "融资融券异常"],
}

# 搜索缓存 (TTL 5分钟)
_SEARCH_CACHE = {}
_CACHE_TTL = 300


def _get_cache_key(query, system, page_size):
    return f"{query}|{system}|{page_size}"


def _get_cached(key):
    import time
    if key in _SEARCH_CACHE:
        timestamp, data = _SEARCH_CACHE[key]
        if time.time() - timestamp < _CACHE_TTL:
            return data
        del _SEARCH_CACHE[key]
    return None


def _set_cache(key, data):
    import time
    _SEARCH_CACHE[key] = (time.time(), data)


def _clear_expired_cache():
    import time
    keys_to_delete = []
    for key, (timestamp, _) in _SEARCH_CACHE.items():
        if time.time() - timestamp >= _CACHE_TTL:
            keys_to_delete.append(key)
    for key in keys_to_delete:
        del _SEARCH_CACHE[key]


def html_escape(text):
    """安全转义 HTML 特殊字符"""
    if not text:
        return ""
    return (text
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
        .replace("'", "&#39;"))


def run_command(cmd):
    """执行 shell 命令并返回输出"""
    # 支持 list 或 str，list 时使用 shell=False 防止注入
    if isinstance(cmd, list):
        result = subprocess.run(
            cmd,
            shell=False,
            capture_output=True,
            text=True,
            cwd=os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    else:
        result = subprocess.run(
            cmd,
            shell=True,
            capture_output=True,
            text=True,
            cwd=os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    return result.stdout, result.stderr, result.returncode


def expand_query(query):
    """扩展查询词"""
    expanded = [query]

    # 检查是否有需要扩展的关键词
    for key, synonyms in QUERY_EXPANSIONS.items():
        if key in query.lower() or any(s in query.lower() for s in synonyms):
            for syn in synonyms:
                if syn not in expanded and syn != query:
                    expanded.append(syn)

    return expanded[:6]


def search_knowledge_base(query, system="all", page_size=10):
    """搜索知识库"""
    # 检查缓存
    _clear_expired_cache()
    cache_key = _get_cache_key(query, system, page_size)
    cached = _get_cached(cache_key)
    if cached is not None:
        print(f"[缓存命中] {query}")
        return cached, None

    # 构建过滤条件
    if system != "all":
        query = f"{query} {system}"

    # 调用 lark-cli 搜索（需要 --as user 以用户身份搜索）
    cmd = ["lark-cli", "docs", "+search", "--query", query, "--page-size", str(page_size), "--format", "json", "--as", "user"]
    stdout, stderr, code = run_command(cmd)

    if code != 0:
        return None, f"搜索失败: {stderr}"

    try:
        data = json.loads(stdout)
        if data.get("ok"):
            results = data.get("data", {}).get("results", [])
            total = data.get("data", {}).get("total", 0)
            result_data = {
                "total": total,
                "results": results
            }
            _set_cache(cache_key, result_data)
            return result_data, None
        else:
            return None, f"搜索失败: {data.get('error', {})}"
    except json.JSONDecodeError as e:
        return None, f"解析搜索结果失败: {e}"


def search_with_expansion(query, system="all", page_size=10):
    """带查询扩展的搜索"""
    queries = expand_query(query)

    all_results = {}

    for q in queries:
        data, error = search_knowledge_base(q, system, page_size)
        if error:
            continue
        if data and data.get("results"):
            for r in data["results"]:
                title = r.get("result_meta", {}).get("title", "")
                if title not in all_results:
                    all_results[title] = r

    results = list(all_results.values())
    return {
        "total": len(results),
        "results": results
    }, None


def deduplicate_results(results):
    """根据 title 去重，避免重复文档"""
    seen_titles = set()
    unique_results = []
    for item in results:
        meta = item.get("result_meta", {})
        title = meta.get("title", "")
        if title and title not in seen_titles:
            seen_titles.add(title)
            unique_results.append(item)
    return unique_results


def format_results(results):
    """格式化搜索结果"""
    output = []
    for i, item in enumerate(results, 1):
        meta = item.get("result_meta", {})
        title = html_escape(meta.get("title", "") or "无标题")
        url = meta.get("url", "") or ""
        doc_type = meta.get("doc_types", "") or ""
        summary = item.get("summary_highlighted", "") or ""

        # 清理高亮标签
        summary = re.sub(r'</?[^>]+>', '', summary)
        summary = html_escape(summary)

        output.append(f"{i}. {title}")
        output.append(f"   [类型] {html_escape(doc_type)}")
        output.append(f"   [链接] {url}")
        if summary:
            output.append(f"   [摘要] {summary[:200]}...")
        output.append("")

    return "\n".join(output)


def main():
    parser = argparse.ArgumentParser(description="飞书知识库搜索")
    parser.add_argument("--query", "-q", required=True, help="搜索关键词")
    parser.add_argument("--system", "-s", default="all", help="系统: 低延时|顶点|all")
    parser.add_argument("--page-size", "-n", type=int, default=10, help="每页数量")
    parser.add_argument("--format", "-f", choices=["text", "json"], default="text", help="输出格式")
    parser.add_argument("--expand", "-e", action="store_true", default=True, help="启用近义词扩展")

    args = parser.parse_args()

    print(f"[搜索] {args.query}")
    print(f"[系统] {args.system}")

    # 近义词扩展
    if args.expand:
        expanded_query = expand_query(args.query)
        if expanded_query != [args.query]:
            print(f"[扩展查询] {expanded_query}")
    else:
        expanded_query = [args.query]

    print()

    data, error = search_with_expansion(expanded_query[0], args.system, args.page_size)

    if error:
        print(f"[错误] {error}")
        return

    if not data or not data.get("results"):
        print("[未找到结果]")
        return

    results = data["results"]
    total = data["total"]

    # 去重
    original_count = len(results)
    results = deduplicate_results(results)

    print(f"[找到 {total} 条结果，去重后 {len(results)} 条，显示前 {len(results)} 条]\n")

    if args.format == "json":
        print(json.dumps(data, ensure_ascii=False, indent=2))
    else:
        print(format_results(results))


if __name__ == "__main__":
    main()
