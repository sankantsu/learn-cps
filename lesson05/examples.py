# 05 — A continuation is a value: store it, call it later = pause/resume
# Run: python3 examples.py
#
# If "the rest of my program" is a function, I can put it in a queue
# instead of calling it. That's a paused thread.
from collections import deque

ready = deque()

def pause(k):            # "yield": don't continue now; park my continuation
    ready.append(k)

def run():
    while ready:
        ready.popleft()()

# A "thread" written in CPS: count to n, pausing between steps.
def counter(name, n, i=1, k=None):
    k = k or (lambda: print(f"{name} done"))
    if i > n:
        return k()
    print(f"{name}: {i}")
    pause(lambda: counter(name, n, i + 1, k))

print("--- CPS threads ---")
counter("A", 3)
counter("B", 5)
run()

# ---------- the same thing with Python generators ----------
# A generator is a function whose continuation Python saves for you at
# every `yield`. Calling next(g) = "resume the saved continuation".
def counter_gen(name, n):
    for i in range(1, n + 1):
        print(f"{name}: {i}")
        yield                    # <- Python captures "the rest of this function" here
    print(f"{name} done")

print("\n--- generator threads ---")
threads = deque([counter_gen("A", 3), counter_gen("B", 5)])
while threads:
    g = threads.popleft()
    try:
        next(g)                  # resume it
        threads.append(g)        # it paused again: back of the queue
    except StopIteration:
        pass                     # it finished

# Same output. asyncio is exactly this: an event loop holding parked
# continuations (coroutines), resuming each when its I/O is ready.
