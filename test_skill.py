import asyncio
import json
import os
import sys

# Add the scripts directory to sys.path
sys.path.append(os.path.join(os.getcwd(), 'xhs-interview-crawler', 'scripts'))

import run

async def test():
    params = {
        "keywords": ["字节跳动"],
        "output_dir": "xhs_test_output"
    }
    # We need to mock the current working directory as if we are in xhs-interview-crawler
    # or ensure run.py can find its config.
    # The current run.py uses base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    # which should work if imported correctly.
    
    print("Starting test...")
    await run.main_async(params)
    print("Test finished.")

if __name__ == "__main__":
    asyncio.run(test())
