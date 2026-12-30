import sys
import threading
import queue
import time
import random

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

# Số lượng tiến trình
NUM_PROCESSES = 3
PRINT_LOCK = threading.Lock()


def safe_print(msg: str) -> None:
    with PRINT_LOCK:
        print(msg, flush=True)


class Process(threading.Thread):
    def __init__(self, pid, queues, events_per_process=8):
        super().__init__()
        self.pid = pid                           # ID của tiến trình (0, 1, 2)
        self.queues = queues                     # Mảng chứa 3 queues thread-safe
        self.events_per_process = events_per_process
        self.lamport_clock = 0                   # Số nguyên (Lamport Clock)
        self.vector_clock = [0] * NUM_PROCESSES  # Mảng size 3 (Vector Clock)
        self.conflicts_detected = 0

    def run(self):
        for _ in range(self.events_per_process):
            time.sleep(random.uniform(0.08, 0.25))

            if not self.queues[self.pid].empty():
                event_type = 3
            else:
                event_type = random.choice([1, 2])

            if event_type == 1:
                self.internal_event()
            elif event_type == 2:
                self.send_event()
            elif event_type == 3:
                self.receive_event()

    def internal_event(self):
        self.lamport_clock += 1
        self.vector_clock[self.pid] += 1
        safe_print(f"[P{self.pid}] LOCAL EVENT     | Lamport: {self.lamport_clock:<2} | Vector: {self.vector_clock}")

    def send_event(self):
        self.lamport_clock += 1
        self.vector_clock[self.pid] += 1

        target = random.choice([i for i in range(NUM_PROCESSES) if i != self.pid])
        message = {
            "sender": self.pid,
            "lamport": self.lamport_clock,
            "vector": list(self.vector_clock),
        }
        self.queues[target].put(message)
        safe_print(
            f"[P{self.pid}] SEND MSG to P{target}  | Lamport: {self.lamport_clock:<2} | Vector: {self.vector_clock}"
        )

    def receive_event(self):
        msg = self.queues[self.pid].get()
        recv_vector = msg["vector"]
        recv_lamport = msg["lamport"]
        sender = msg["sender"]

        # Phát hiện xung đột đồng thời: không có V_a <= V_b và cũng không có V_b <= V_a
        is_less_or_eq = all(self.vector_clock[i] <= recv_vector[i] for i in range(NUM_PROCESSES))
        is_greater_or_eq = all(self.vector_clock[i] >= recv_vector[i] for i in range(NUM_PROCESSES))

        if not is_less_or_eq and not is_greater_or_eq:
            self.conflicts_detected += 1
            safe_print(
                f"[P{self.pid}] CONFLICT DETECTED with P{sender}! Vector {self.vector_clock} || {recv_vector}"
            )

        # Component-wise max merge cho Vector Clock và max merge cho Lamport Clock
        for i in range(NUM_PROCESSES):
            self.vector_clock[i] = max(self.vector_clock[i], recv_vector[i])
        self.lamport_clock = max(self.lamport_clock, recv_lamport)

        # Tăng đồng hồ cục bộ cho sự kiện nhận tin nhắn
        self.vector_clock[self.pid] += 1
        self.lamport_clock += 1

        safe_print(
            f"[P{self.pid}] RECV MSG fr P{sender}  | Lamport: {self.lamport_clock:<2} | Vector: {self.vector_clock}"
        )


def run_simulation(seed: int = 42, events_per_process: int = 8):
    random.seed(seed)
    print("=" * 72)
    print("LAB 3: LOGICAL CLOCK SIMULATOR (LAMPORT & VECTOR CLOCKS)")
    print("Processes: P0, P1, P2 | Thread-Safe Queues | Concurrency Detection")
    print("=" * 72)

    queues = [queue.Queue() for _ in range(NUM_PROCESSES)]
    threads = [Process(i, queues, events_per_process=events_per_process) for i in range(NUM_PROCESSES)]

    for t in threads:
        t.start()
    for t in threads:
        t.join()

    total_conflicts = sum(t.conflicts_detected for t in threads)
    print("=" * 72)
    print("FINAL CLOCK STATES:")
    for t in threads:
        print(f"  P{t.pid} -> Final Lamport: {t.lamport_clock:<2} | Final Vector: {t.vector_clock}")
    print(f"Total Concurrent Conflicts Detected: {total_conflicts}")
    print("=" * 72)
    print(">>> LAB 3 LOGICAL CLOCK SIMULATION COMPLETED SUCCESSFULLY! <<<")


if __name__ == "__main__":
    run_simulation()
