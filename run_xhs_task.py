import asyncio
import json
import os
import sys

# Add skill script to path
skill_path = os.path.abspath('xhs-interview-crawler/scripts')
sys.path.append(skill_path)

import run

async def execute():
    params = {
        "keywords": ["后端面经"],
        "output_dir": "测试文件夹"
    }
    await run.main_async(params)

if __name__ == "__main__":
    asyncio.run(execute())
