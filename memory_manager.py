class SessionMemoryManager:
    """
    Paging simulation with FIFO and Optimal page replacement.

    CCP constraint:
    - Maximum memory size: 512 MB
    - Fixed page size: 4 KB

    For classroom demonstration:
    - Theoretical frames = 131072
    - Simulation frames kept small to visibly generate page faults
    """

    def __init__(
        self,
        logger,
        memory_size_mb=512,
        page_size_kb=4,
        simulation_frames=5,
        page_table_limit=128,
    ):
        self.logger = logger
        self.memory_size_mb = memory_size_mb
        self.page_size_kb = page_size_kb
        self.theoretical_frames = (memory_size_mb * 1024) // page_size_kb
        self.simulation_frames = simulation_frames
        self.page_table_limit = page_table_limit
        self.last_stats = self._empty_stats()

    def _empty_stats(self):
        return {
            "algorithm": "FIFO",
            "frames": [],
            "page_hits": 0,
            "page_faults": 0,
            "total_accesses": 0,
            "page_fault_frequency": 0,
            "memory_utilization": 0,
            "theoretical_frames": self.theoretical_frames,
        }

    def simulate(self, reference_string, algorithm="FIFO"):
        algorithm = algorithm.upper().strip()

        if algorithm not in {"FIFO", "OPTIMAL"}:
            raise ValueError("Memory algorithm must be FIFO or OPTIMAL.")

        for page in reference_string:
            if page < 0 or page >= self.page_table_limit:
                raise ValueError(f"Page {page} exceeds fixed page table range.")

        if algorithm == "FIFO":
            stats = self._fifo(reference_string)
        else:
            stats = self._optimal(reference_string)

        self.last_stats = stats
        self.logger.memory(
            f"Simulation completed | algorithm={algorithm} refs={reference_string} "
            f"faults={stats['page_faults']} hits={stats['page_hits']} "
            f"frequency={stats['page_fault_frequency']:.2f} utilization={stats['memory_utilization']:.2f}%"
        )

        return stats

    def _fifo(self, refs):
        frames = []
        queue = []
        hits = 0
        faults = 0
        timeline = []

        for index, page in enumerate(refs):
            replaced = None

            if page in frames:
                hits += 1
                status = "HIT"
            else:
                faults += 1
                status = "FAULT"

                if len(frames) < self.simulation_frames:
                    frames.append(page)
                    queue.append(page)
                else:
                    replaced = queue.pop(0)
                    replace_index = frames.index(replaced)
                    frames[replace_index] = page
                    queue.append(page)

            timeline.append({
                "step": index + 1,
                "page": page,
                "status": status,
                "frames": frames.copy(),
                "replaced": replaced,
            })

        return self._stats("FIFO", refs, frames, hits, faults, timeline)

    def _optimal(self, refs):
        frames = []
        hits = 0
        faults = 0
        timeline = []

        for index, page in enumerate(refs):
            replaced = None

            if page in frames:
                hits += 1
                status = "HIT"
            else:
                faults += 1
                status = "FAULT"

                if len(frames) < self.simulation_frames:
                    frames.append(page)
                else:
                    replaced = self._optimal_victim(frames, refs, index + 1)
                    replace_index = frames.index(replaced)
                    frames[replace_index] = page

            timeline.append({
                "step": index + 1,
                "page": page,
                "status": status,
                "frames": frames.copy(),
                "replaced": replaced,
            })

        return self._stats("OPTIMAL", refs, frames, hits, faults, timeline)

    def _optimal_victim(self, frames, refs, start_index):
        future = refs[start_index:]
        farthest_distance = -1
        victim = frames[0]

        for page in frames:
            if page not in future:
                return page

            distance = future.index(page)

            if distance > farthest_distance:
                farthest_distance = distance
                victim = page

        return victim

    def _stats(self, algorithm, refs, frames, hits, faults, timeline):
        total = len(refs)
        utilization = (len(frames) / self.simulation_frames) * 100 if self.simulation_frames else 0
        frequency = faults / total if total else 0

        return {
            "algorithm": algorithm,
            "frames": frames.copy(),
            "page_hits": hits,
            "page_faults": faults,
            "total_accesses": total,
            "page_fault_frequency": frequency,
            "memory_utilization": utilization,
            "theoretical_frames": self.theoretical_frames,
            "timeline": timeline,
        }

    def print_stats(self, stats):
        print("\nMEMORY SIMULATION RESULT")
        print("-" * 75)
        print(f"Algorithm: {stats['algorithm']}")
        print(f"Theoretical frames with 512MB/4KB: {stats['theoretical_frames']}")
        print(f"Simulation frames used: {self.simulation_frames}")
        print("-" * 75)

        for row in stats["timeline"]:
            replaced = f" | Replaced: {row['replaced']}" if row["replaced"] is not None else ""
            print(
                f"Step {row['step']:<2} | Page {row['page']:<3} | {row['status']:<5} | "
                f"Frames: {row['frames']}{replaced}"
            )

        print("-" * 75)
        print(f"Total accesses: {stats['total_accesses']}")
        print(f"Page hits: {stats['page_hits']}")
        print(f"Page faults: {stats['page_faults']}")
        print(f"Page fault frequency: {stats['page_fault_frequency']:.2f}")
        print(f"Memory utilization: {stats['memory_utilization']:.2f}%")
        print("-" * 75)

    def current_stats(self):
        return self.last_stats
