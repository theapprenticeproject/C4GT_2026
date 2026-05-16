import asyncio
import time
from app.core.memoize import memoize

@memoize(ttl=1)
async def slow_func(x):
    await asyncio.sleep(0.5)
    return x * 2

async def main():
    print("Testing async memoization...")
    start = time.time()
    res1 = await slow_func(10)
    print(f"Call 1: {res1} (Took {time.time() - start:.2f}s)")

    start = time.time()
    res2 = await slow_func(10)
    print(f"Call 2: {res2} (Took {time.time() - start:.2f}s - should be fast)")

    print("Waiting for TTL to expire...")
    await asyncio.sleep(1.1)

    start = time.time()
    res3 = await slow_func(10)
    print(f"Call 3: {res3} (Took {time.time() - start:.2f}s - should be slow again)")

    @memoize(ttl=5)
    def sync_slow_func(x):
        time.sleep(0.5)
        return x * 3

    print("\nTesting sync memoization...")
    start = time.time()
    res4 = sync_slow_func(20)
    print(f"Sync Call 1: {res4} (Took {time.time() - start:.2f}s)")

    start = time.time()
    res5 = sync_slow_func(20)
    print(f"Sync Call 2: {res5} (Took {time.time() - start:.2f}s - should be fast)")

if __name__ == "__main__":
    asyncio.run(main())
