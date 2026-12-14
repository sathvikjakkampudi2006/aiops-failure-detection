import sys
import time
import urllib.request
import urllib.error

from concurrent.futures import ThreadPoolExecutor


URL = sys.argv[1].rstrip("/")

WORKERS = int(sys.argv[2]) if len(sys.argv) > 2 else 4

INTERVAL = float(sys.argv[3]) if len(sys.argv) > 3 else 1.0


def worker(worker_id):

    while True:

        start = time.monotonic()

        try:

            with urllib.request.urlopen(
                f"{URL}/api/process",
                timeout=10
            ) as response:

                status = response.status

        except urllib.error.HTTPError as error:

            status = error.code

        except Exception:

            status = 0

        elapsed = (
            time.monotonic() - start
        ) * 1000

        print(
            f"Worker={worker_id} "
            f"HTTP={status} "
            f"Latency={elapsed:.2f}ms",
            flush=True
        )

        time.sleep(INTERVAL)


with ThreadPoolExecutor(
    max_workers=WORKERS
) as executor:

    for worker_id in range(WORKERS):

        executor.submit(worker, worker_id)
        