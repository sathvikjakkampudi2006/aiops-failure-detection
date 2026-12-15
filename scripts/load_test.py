import sys
import time
import threading
import urllib.request

from concurrent.futures import ThreadPoolExecutor

BASE_URL = sys.argv[1].rstrip("/")
WORKERS = int(sys.argv[2]) if len(sys.argv) > 2 else 16
DURATION = int(sys.argv[3]) if len(sys.argv) > 3 else 180

stop_event = threading.Event()
lock = threading.Lock()

successful = 0
failed = 0


def worker():

    global successful, failed

    while not stop_event.is_set():

        try:
            with urllib.request.urlopen(
                f"{BASE_URL}/api/process",
                timeout=15
            ) as response:

                response.read()

                with lock:
                    if response.status == 200:
                        successful += 1
                    else:
                        failed += 1

        except Exception:
            with lock:
                failed += 1


def main():

    print(f"Target: {BASE_URL}")
    print(f"Concurrent workers: {WORKERS}")
    print(f"Duration: {DURATION} seconds")

    start = time.monotonic()

    with ThreadPoolExecutor(max_workers=WORKERS) as executor:

        for _ in range(WORKERS):
            executor.submit(worker)

        try:

            while time.monotonic() - start < DURATION:

                time.sleep(5)

                with lock:
                    print(
                        f"Elapsed={time.monotonic() - start:.0f}s | "
                        f"Successful={successful} | "
                        f"Failed={failed}",
                        flush=True
                    )

        except KeyboardInterrupt:
            print("\nStopping load test...")

        finally:
            stop_event.set()

    print("\nLoad test completed")
    print(f"Successful requests: {successful}")
    print(f"Failed requests: {failed}")


if __name__ == "__main__":
    main()
    