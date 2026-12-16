# 05 — A continuation is a value: store it, call it later = pause/resume — my solutions
# Run the tests: python3 test.py --solution
# (The lesson itself is examples.py.)

# ---------- given: from examples.py ----------
from collections import deque

ready = deque()

def pause(k):            # "yield": don't continue now; park my continuation
    ready.append(k)

def run():
    while ready:
        ready.popleft()()


# EXERCISE: add a `sleep(ticks, k)` and make B sleep 2 ticks per step
# (instead of a plain pause). A "tick" = one trip through the ready queue,
# i.e. the other tasks get that many extra turns before k runs.
#   Part 1: write sleep using only `pause` (no scheduler changes needed).
#           B should then advance about once per three steps of A.
#   Part 2 (optional): real event loops don't busy-wait. Change the scheduler
#           so sleepers wait OUTSIDE the ready queue with a wake-up time,
#           and run() keeps going while anything is ready OR sleeping.


def sleep(ticks, k):
    assert ticks >= 0
    if ticks == 0:
        return pause(k)
    pause(lambda: sleep(ticks - 1, k))

