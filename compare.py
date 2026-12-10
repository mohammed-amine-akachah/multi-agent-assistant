import logging
import time

from agent import run_agent
from graph import run

log = logging.getLogger(__name__)
TOOLS = ("course_search(", "calculator(", "schedule_checker(", "report_generator(")


class Counter(logging.Handler):
    def __init__(self):
        super().__init__()
        self.calls = 0

    def emit(self, record):
        if record.getMessage().startswith(TOOLS):
            self.calls += 1


def measure(label, fn):
    counter = Counter()
    logging.getLogger().addHandler(counter)
    start = time.perf_counter()
    out = fn()
    delay = time.perf_counter() - start
    logging.getLogger().removeHandler(counter)
    log.info("%s | tool calls=%d | delay=%.3f s", label, counter.calls, delay)
    return out


if __name__ == "__main__":
    log.info("Start: mono-agent vs multi-agent")
    for request in ["What is the total number of hours of the three courses?",
                    "Are there any conflicts in Monday's schedule?"]:
        log.info("===== %s", request)
        mono = measure("mono-agent", lambda: run_agent(request))
        log.info("mono-agent answer: %s (no source, no message trace)", mono)
        multi = measure("multi-agent", lambda: run(request))
        log.info("multi-agent: tasks=%d messages=%d sources=%s",
                 len(multi["tasks"]), len(multi["messages"]),
                 {t: r["evidence"] for t, r in multi["results"].items() if t != "T-report"})
    log.info("End")