"""
RoboMaster 知识库导入脚本
用法: python import.py [赛季号]
  例: python import.py          # 扫描所有赛季
  例: python import.py 27       # 只导入27赛季

工作流程:
  1. 从 WSL 目录复制 PDF 到 Windows 临时目录
  2. 提取 PDF 文本到 rm_knowledge/{season}/
  3. 更新 index.json

前置条件: 新 PDF 放入 WSL 的 ~/rules/doc/{season}/ 目录
"""

import fitz
import os
import sys
import json
import shutil

WSL_SOURCE = r"\\wsl$\Ubuntu-26.04\home\delta\rules\doc"
TEMP_PDFS = os.path.join(os.environ["TEMP"], "opencode", "rm_pdfs")
KB_DIR = os.path.dirname(os.path.abspath(__file__))
INDEX_PATH = os.path.join(KB_DIR, "index.json")

DOC_TYPES = {
    "rulebook": ["比赛规则手册", "对抗赛比赛规则"],
    "specification": ["制作规范手册", "机器人制作规范"],
    "guide": ["参赛手册", "总决赛参赛"],
    "protocol": ["通信协议", "串口协议", "协议附录"],
}

def classify_doc(filename):
    """根据文件名分类文档类型"""
    for dtype, keywords in DOC_TYPES.items():
        for kw in keywords:
            if kw in filename:
                return dtype
    return "amendment"

def infer_season_info(season_dir):
    """推断赛季信息"""
    year = 2000 + int(season_dir)
    return {
        "year": year,
        "label": f"{year}赛季"
    }

def extract_pdf(pdf_path, txt_path):
    """提取PDF文本"""
    if os.path.exists(txt_path) and os.path.getsize(txt_path) > 0:
        return True, "skipped"

    try:
        doc = fitz.open(pdf_path)
        page_count = doc.page_count
        page_texts = []
        for i in range(page_count):
            try:
                text = doc[i].get_text()
                if text.strip():
                    page_texts.append((i + 1, text))
            except Exception:
                pass
        doc.close()

        if page_texts:
            with open(txt_path, "w", encoding="utf-8") as f:
                for pn, pt in page_texts:
                    f.write(f"\n=== Page {pn} ===\n")
                    f.write(pt)
            return True, f"{page_count}页, {os.path.getsize(txt_path)//1024}KB"
        else:
            return False, "无文本内容"
    except Exception as e:
        return False, str(e)

def update_index(season, documents):
    """更新 index.json"""
    index = {}
    if os.path.exists(INDEX_PATH):
        with open(INDEX_PATH, "r", encoding="utf-8") as f:
            index = json.load(f)

    info = infer_season_info(season)

    if season not in index.get("seasons", {}):
        if "seasons" not in index:
            index["seasons"] = {}
        index["seasons"][season] = {
            "year": info["year"],
            "label": info["label"],
            "documents": []
        }

    existing_files = {d["file"] for d in index["seasons"][season]["documents"]}
    for doc in documents:
        if doc["file"] not in existing_files:
            index["seasons"][season]["documents"].append(doc)

    index["updated"] = "2026-07-30"

    with open(INDEX_PATH, "w", encoding="utf-8") as f:
        json.dump(index, f, ensure_ascii=False, indent=2)

    return index

def import_season(season):
    """导入一个赛季的文档"""
    print(f"\n{'='*60}")
    print(f"导入赛季: {season}")

    pdf_dir = os.path.join(WSL_SOURCE, season)
    if not os.path.isdir(pdf_dir):
        print(f"  错误: 目录不存在 {pdf_dir}")
        return False

    out_dir = os.path.join(KB_DIR, season)
    os.makedirs(out_dir, exist_ok=True)

    documents = []
    for fname in sorted(os.listdir(pdf_dir)):
        if not fname.endswith(".pdf") or fname.startswith("."):
            continue

        pdf_src = os.path.join(pdf_dir, fname)
        txt_name = os.path.splitext(fname)[0] + ".txt"
        txt_dst = os.path.join(out_dir, txt_name)

        print(f"  处理: {fname}")
        success, info = extract_pdf(pdf_src, txt_dst)
        if success:
            print(f"    结果: {info}")
            doc_entry = {
                "file": txt_name,
                "pdf": fname,
                "type": classify_doc(fname),
                "name": txt_name.replace(".txt", ""),
                "name_en": "",
                "version": "N/A",
                "date": "",
                "scope": "",
                "description": ""
            }
            documents.append(doc_entry)
        else:
            print(f"    错误: {info}")

    if documents:
        update_index(season, documents)

    print(f"  完成: 导入 {len(documents)} 个文档")
    return True

def main():
    if len(sys.argv) > 1:
        seasons = sys.argv[1:]
    else:
        existing = [d for d in os.listdir(WSL_SOURCE)
                    if os.path.isdir(os.path.join(WSL_SOURCE, d))
                    and d.isdigit()]
        seasons = sorted(existing)

    for season in seasons:
        import_season(season)

    print(f"\n知识库路径: {KB_DIR}")
    print(f"索引文件: {INDEX_PATH}")
    print("导入完成.")

if __name__ == "__main__":
    main()
