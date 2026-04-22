#!/usr/bin/env python3
"""
lark-kb-search: 飞书知识库搜索
用法: python kb_search.py --query "关键词" [--system 低延时|顶点|all] [--page-size 10]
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


def run_command(cmd):
    """执行 shell 命令并返回输出"""
    result = subprocess.run(
        cmd,
        shell=True,
        capture_output=True,
        text=True,
        cwd=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    )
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
    # 构建过滤条件
    if system != "all":
        query = f"{query} {system}"

    # 调用 lark-cli 搜索
    cmd = f'lark-cli docs +search --query "{query}" --page-size {page_size} --format json'
    stdout, stderr, code = run_command(cmd)

    if code != 0:
        return None, f"搜索失败: {stderr}"

    try:
        data = json.loads(stdout)
        if data.get("ok"):
            results = data.get("data", {}).get("results", [])
            total = data.get("data", {}).get("total", 0)
            return {
                "total": total,
                "results": results
            }, None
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


def format_results(results):
    """格式化搜索结果"""
    output = []
    for i, item in enumerate(results, 1):
        meta = item.get("result_meta", {})
        title = meta.get("title", "无标题")
        url = meta.get("url", "")
        doc_type = meta.get("doc_types", "")
        summary = item.get("summary_highlighted", "")

        # 清理高亮标签
        summary = re.sub(r'</?[^>]+>', '', summary)

        output.append(f"{i}. {title}")
        output.append(f"   [类型] {doc_type}")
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
    parser.add_argument("--no-expand", action="store_true", help="禁用查询扩展")

    args = parser.parse_args()

    print(f"[搜索] {args.query}")
    print(f"[系统] {args.system}")
    print()

    if args.no-expand:
        data, error = search_knowledge_base(args.query, args.system, args.page_size)
    else:
        data, error = search_with_expansion(args.query, args.system, args.page_size)

    if error:
        print(f"[错误] {error}")
        return

    if not data or not data.get("results"):
        print("[未找到结果]")
        return

    results = data["results"]
    total = data["total"]

    print(f"[找到 {total} 条结果，显示前 {len(results)} 条]\n")

    if args.format == "json":
        print(json.dumps(data, ensure_ascii=False, indent=2))
    else:
        print(format_results(results))


if __name__ == "__main__":
    main()