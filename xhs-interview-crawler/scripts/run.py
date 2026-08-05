import os
import sys
import json
import yaml
import asyncio
import random
import re
import hashlib
import argparse
import logging
from datetime import datetime
from typing import List, Dict, Set
from playwright.async_api import async_playwright
from playwright_stealth import stealth_async

def setup_logger(output_dir, level="INFO"):
    log_dir = os.path.join(output_dir, "logs")
    os.makedirs(log_dir, exist_ok=True)
    log_file = os.path.join(log_dir, "skill_" + datetime.now().strftime("%Y%m%d") + ".log")
    logger = logging.getLogger("XHS-Skill")
    if logger.hasHandlers(): logger.handlers.clear()
    logger.setLevel(level)
    formatter = logging.Formatter("%(asctime)s - %(levelname)s - %(message)s")
    fh = logging.FileHandler(log_file, encoding="utf-8")
    fh.setFormatter(formatter)
    logger.addHandler(fh)
    ch = logging.StreamHandler()
    ch.setFormatter(formatter)
    logger.addHandler(ch)
    return logger

class XHSBot:
    def __init__(self, config: dict, logger):
        self.config, self.logger, self.browser, self.context = config, logger, None, None

    async def init(self):
        self.playwright = await async_playwright().start()
        auth_path = os.path.abspath(self.config["storage_state_path"])
        headless = self.config.get("headless", True)
        if not os.path.exists(auth_path):
            headless = False
            self.logger.warning("未发现登录状态文件，将开启浏览器。")
        self.browser = await self.playwright.chromium.launch(headless=headless)
        if os.path.exists(auth_path):
            self.context = await self.browser.new_context(storage_state=auth_path, user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/123.0.0.0 Safari/537.36")
            if not await self._verify_login():
                await self.context.close()
                await self._manual_login(auth_path)
        else:
            await self._manual_login(auth_path)

    async def _verify_login(self):
        page = await self.context.new_page()
        await stealth_async(page)
        try:
            await page.goto("https://www.xiaohongshu.com/explore", timeout=30000)
            await asyncio.sleep(5)
            indicators = ["a[href^='/user/profile/']", "button:has-text('发布')"]
            for ind in indicators:
                if await page.query_selector(ind): return True
            return False
        except: return False
        finally: await page.close()

    async def _manual_login(self, auth_path):
        self.context = await self.browser.new_context(user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/123.0.0.0 Safari/537.36")
        page = await self.context.new_page()
        await stealth_async(page)
        self.logger.warning("请在弹出的浏览器中完成扫码登录...")
        await page.goto("https://www.xiaohongshu.com")
        start_time = datetime.now()
        while True:
            await asyncio.sleep(2)
            if await page.query_selector("a[href^='/user/profile/']") or await page.query_selector("button:has-text('发布')"): break
            if (datetime.now() - start_time).seconds % 10 == 0: self.logger.info("等待扫码中...")
        await self.context.storage_state(path=auth_path)
        self.logger.info(f"登录成功！状态已保存。")
        await page.close()

    async def fetch_notes_via_api_intercept(self, keywords, max_pages):
        page = await self.context.new_page()
        await stealth_async(page)
        notes_data, seen_ids = [], set()

        async def handle_response(res):
            url = res.url
            if "/api/" in url:
                self.logger.info(f"Intercepted API: {url.split('?')[0]}")
                if "search" in url or "notes" in url or "feed" in url:
                    try:
                        data = await res.json()
                        self.logger.info(f"API Keys: {list(data.keys())}")
                        if "data" in data and isinstance(data["data"], dict):
                            self.logger.info(f"Data Keys: {list(data['data'].keys())}")
                            items = data["data"].get("items", [])
                        elif "items" in data:
                            items = data["items"]
                        else:
                            items = []
                            self.logger.warning(f"Unrecognized JSON structure in {url}")
                        
                        if items:
                            self.logger.info(f"API 截获成功: 发现 {len(items)} 条数据。")
                            for item in items:
                                note = item.get("note_card", item)
                                nid = note.get("note_id")
                                if nid and nid not in seen_ids:
                                    notes_data.append({"note_id": nid, "url": "https://www.xiaohongshu.com/explore/" + nid, "title": note.get("display_title", "无标题"), "content": note.get("desc", ""), "publish_time": datetime.now().strftime("%Y-%m-%d"), "author": note.get("user", {}).get("nickname", "未知")})
                                    seen_ids.add(nid)
                    except Exception as e: 
                        self.logger.error(f"Error parsing JSON from {url}: {e}")

        page.on("response", handle_response)
        for kw in keywords:
            self.logger.info(f"搜索关键词: {kw}")
            await page.goto("https://www.xiaohongshu.com/search_result?keyword=" + kw)
            await asyncio.sleep(10) # 延长等待加载

            for p in range(max_pages):
                self.logger.info(f"加载中... 第 {p+1} 页")
                await self._human_interaction(page)
                await asyncio.sleep(5)
                
                content = await page.content()
                
                # DEBUG DUMP: Save what the bot sees
                if p == 0:
                    with open(os.path.join(self.config.get('output_dir', '.'), f'debug_{kw}.html'), 'w', encoding='utf-8') as f:
                        f.write(content)
                    self.logger.info(f"已保存页面快照至 debug_{kw}.html")

                ids = re.findall(r"/explore/([a-f0-9]{24})", content)
                # 寻找形如 "note_id":"xxxxxxxxxxxxxxxxxxxxxxxx" 的 JSON 片段
                ids += re.findall(r'["\']note_id["\']\s*:\s*["\']([a-f0-9]{24})["\']', content)
                
                new_ids = [i for i in set(ids) if i not in seen_ids]
                if new_ids:
                    self.logger.info(f"超级提取成功: 发现 {len(new_ids)} 个新 ID。")
                    for nid in new_ids:
                        notes_data.append({"note_id": nid, "url": "https://www.xiaohongshu.com/explore/" + nid, "title": "扫描发现内容", "content": "", "publish_time": datetime.now().strftime("%Y-%m-%d"), "author": "未知"})
                        seen_ids.add(nid)
            
        await page.close()
        return notes_data

    async def _human_interaction(self, page):
        for _ in range(random.randint(4, 6)):
            await page.mouse.wheel(0, random.randint(600, 1200))
            await asyncio.sleep(1.5)

    async def close(self):
        if self.browser: await self.browser.close()

# (KnowledgeBlock, Extractor, ContentParser, KnowledgeMerger remain same as before)
class KnowledgeBlock:
    def __init__(self, q, a, nid, url, date):
        self.question, self.answer, self.source_id, self.source_url, self.date = q, a, nid, url, date
        self.normalized_question = re.sub(r"[^\w\s]", "", q).lower()
class Extractor:
    def __init__(self, dict_path):
        with open(dict_path, "r", encoding="utf-8") as f: self.dict = json.load(f)
    def infer(self, text):
        c, p = "未知公司", "未知岗位"
        for k, v in self.dict.items():
            if any(i in text for i in v):
                if "工程师" in k or "经理" in k: p = k
                else: c = k
        return c, p
class ContentParser:
    @staticmethod
    def split_into_blocks(note):
        txt = note["title"] + "\n" + note["content"]
        blocks, items = [], re.split(r"(?m)^(?:\d+[\.、\s]+|Q[:：\s]+|【\d+】|\*\*)(.*?)(?:\*\*|$)", txt)
        for i in range(1, len(items), 2):
            q, a = items[i].strip(), (items[i+1] if i+1 < len(items) else "").strip()
            if q: blocks.append(KnowledgeBlock(q, a, note["note_id"], note["url"], note["publish_time"]))
        return blocks or [KnowledgeBlock("综合经验总结", note["content"], note["note_id"], note["url"], note["publish_time"])]
class KnowledgeMerger:
    def __init__(self, config, logger):
        self.config, self.logger = config, logger
    def merge(self, company, position, new_blocks):
        path = os.path.join(self.config["knowledge_md_dir"], (company + "_" + position + ".md").replace("/", "_"))
        fm, data = self._parse_md(path)
        note_ids = set(fm.get("note_ids", []))
        for nb in new_blocks:
            note_ids.add(nb.source_id)
            if not any(eb["normalized"] == nb.normalized_question for eb in data):
                data.append({"question": nb.question, "normalized": nb.normalized_question, "answers": []})
            for eb in data:
                if eb["normalized"] == nb.normalized_question:
                    if not any(ans["text"][:50] == nb.answer[:50] for ans in eb["answers"]):
                        eb["answers"].append({"text": nb.answer, "url": nb.source_url, "date": nb.date})
                    break
        self._write_md(path, company, position, list(note_ids), data)
    def _parse_md(self, path):
        if not os.path.exists(path): return {}, []
        with open(path, "r", encoding="utf-8") as f: content = f.read()
        fm = {}
        try:
            fm_match = re.search(r"---\n(.*?)\n---", content, re.S)
            if fm_match: fm = yaml.safe_load(fm_match.group(1))
        except: pass
        blocks = []
        for sec in re.split(r"^##\s+", content, flags=re.M)[1:]:
            q = sec.split("\n", 1)[0].strip()
            answer_pattern = r">\s*\[!note\]-\s*答案.*?来自\s*\[.*?\]\((.*?)\),\s*采集于\s*(.*?)\)\n(.*?)(?=\n>\s*\[!note\]|$)"
            answers = [{"text": m.group(3).replace("> ", "").strip(), "url": m.group(1), "date": m.group(2)} for m in re.finditer(answer_pattern, sec, re.S)]
            blocks.append({"question": q, "normalized": re.sub(r"[^\w\s]", "", q).lower(), "answers": answers})
        return fm, blocks
    def _write_md(self, path, company, position, note_ids, blocks):
        with open(path, "w", encoding="utf-8") as f:
            yaml_fm = {"company": company, "position": position, "source_count": len(note_ids), "note_ids": note_ids, "last_updated": datetime.now().strftime("%Y-%m-%d"), "tags": ["面经", company, position]}
            f.write("---\n" + yaml.dump(yaml_fm, allow_unicode=True) + "---\n\n")
            for b in sorted(blocks, key=lambda x: len(x.get("answers", [])), reverse=True):
                f.write("## " + b["question"] + "\n\n**重复次数：" + str(len(b.get("answers", []))) + "**\n\n")
                for i, a in enumerate(b.get("answers", [])):
                    f.write("> [!note]- 答案" + str(i+1) + " (来自 [原始笔记](" + a.get("url", "") + "), " + a.get("date", "") + ")\n")
                    for line in a.get("text", "").split("\n"): f.write("> " + line + "\n")
                    f.write("\n")

async def main_async(params):
    output_dir = params.get("output_dir", "./crawler_output")
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    config_path, dict_path = os.path.join(base_dir, "config.yaml"), os.path.join(base_dir, "company_keywords.json")
    with open(config_path, "r", encoding="utf-8") as f: config = yaml.safe_load(f)
    config.update(params)
    for k in ["data_raw_dir", "knowledge_md_dir", "images_dir"]:
        config[k] = os.path.join(output_dir, config.get(k, k)); os.makedirs(config[k], exist_ok=True)
    logger = setup_logger(output_dir, config.get("log_level", "INFO"))
    bot = XHSBot(config, logger)
    try:
        await bot.init()
        notes = await bot.fetch_notes_via_api_intercept(config["keywords"], config.get("max_pages_per_keyword", 5))
        if not notes:
            logger.warning("最终扫描未发现任何有效笔记 ID。")
            return
        extractor, merger = Extractor(dict_path), KnowledgeMerger(config, logger)
        for note in notes:
            c, p = extractor.infer(note["title"] + note["content"])
            blocks = ContentParser.split_into_blocks(note)
            if blocks: merger.merge(c, p, blocks)
        logger.info(f"任务成功结束！处理了 {len(notes)} 个知识源。")
    except Exception as e:
        logger.exception("运行故障")
        print(json.dumps({"success": False, "message": str(e)}, ensure_ascii=False))
    finally:
        if bot.browser: await bot.close()

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--params", type=str, default="{}")
    args = parser.parse_args()
    asyncio.run(main_async(json.loads(args.params)))
