class DiskQueueScheduler:
    """
    Disk scheduling simulation.

    Main algorithms for this variant:
    - SCAN
    - C-SCAN
    Also includes FCFS for baseline comparison.
    """

    def __init__(self, logger, disk_size=200):
        self.logger = logger
        self.disk_size = disk_size
        self.last_result = None

    def schedule(self, requests, head_position, algorithm="SCAN", direction="right"):
        if not requests:
            raise ValueError("Disk request list cannot be empty.")

        self._validate(requests, head_position)

        algorithm = algorithm.upper().strip()

        if algorithm == "FCFS":
            sequence = requests.copy()
        elif algorithm == "SCAN":
            sequence = self._scan(requests, head_position, direction)
        elif algorithm == "C-SCAN":
            sequence = self._cscan(requests, head_position, direction)
        else:
            raise ValueError("Disk algorithm must be FCFS, SCAN, or C-SCAN.")

        total = self._movement(head_position, sequence)
        avg = total / len(sequence) if sequence else 0

        result = {
            "algorithm": algorithm,
            "head_position": head_position,
            "direction": direction,
            "sequence": sequence,
            "total_head_movement": total,
            "average_seek_movement": avg,
        }

        self.last_result = result
        self.logger.disk(
            f"Scheduling completed | algorithm={algorithm} head={head_position} "
            f"direction={direction} requests={requests} sequence={sequence} "
            f"total_movement={total} average={avg:.2f}"
        )

        return result

    def _validate(self, requests, head):
        if head < 0 or head >= self.disk_size:
            raise ValueError(f"Head position must be between 0 and {self.disk_size - 1}.")

        for request in requests:
            if request < 0 or request >= self.disk_size:
                raise ValueError(f"Request {request} must be between 0 and {self.disk_size - 1}.")

    def _scan(self, requests, head, direction):
        left = sorted([request for request in requests if request < head])
        right = sorted([request for request in requests if request >= head])

        if direction.lower() == "left":
            return list(reversed(left)) + [0] + right

        return right + [self.disk_size - 1] + list(reversed(left))

    def _cscan(self, requests, head, direction):
        left = sorted([request for request in requests if request < head])
        right = sorted([request for request in requests if request >= head])

        if direction.lower() == "left":
            return list(reversed(left)) + [0, self.disk_size - 1] + list(reversed(right))

        return right + [self.disk_size - 1, 0] + left

    def _movement(self, head, sequence):
        total = 0
        current = head

        for request in sequence:
            total += abs(request - current)
            current = request

        return total

    def print_result(self, result):
        print("\nDISK SCHEDULING RESULT")
        print("-" * 75)
        print(f"Algorithm: {result['algorithm']}")
        print(f"Initial head position: {result['head_position']}")
        print(f"Direction: {result['direction']}")
        print(f"Request handling sequence: {result['sequence']}")
        print(f"Total head movement: {result['total_head_movement']}")
        print(f"Average seek movement: {result['average_seek_movement']:.2f}")
        print("-" * 75)
