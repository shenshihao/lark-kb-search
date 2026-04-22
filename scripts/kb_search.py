#!/usr/bin/env python3
"""
lark-kb-search: 飞书知识库搜索
用法: python kb_search.py --query "关键词" [--system 低延时|顶点|all] [--page-size 10]
"""

import argparse
import json
import subprocess
import os

# 知识库配置
KNOWLEDGE_SPACE_ID = "7628219860123667634"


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


def search_knowledge_base(query, system="all", page_size=10):
    """搜索知识库"""
    # 构建过滤条件
    filter_args = []
    if system != "all":
        # 按系统筛选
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
        import re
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

    args = parser.parse_args()

    print(f"[搜索] {args.query}")
    print(f"[系统] {args.system}")
    print()

    data, error = search_knowledge_base(args.query, args.system, args.page_size)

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
