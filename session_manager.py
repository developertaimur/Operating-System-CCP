from datetime import datetime


class SessionManager:
    """
    Manages simulated lab sessions.

    Each selected application generates:
    - page reference string for memory simulation
    - disk request queue for disk scheduling
    """

    APPLICATIONS = {
        "Compiler": {
            "pages": [1, 2, 3, 4, 2, 5, 1, 6, 2, 7, 3, 4],
            "disk": [42, 58, 73, 91, 110, 132],
            "description": "Compiles code and repeatedly accesses source, object, and library pages.",
        },
        "Browser": {
            "pages": [4, 5, 6, 4, 7, 8, 5, 9, 4, 10, 7, 6],
            "disk": [12, 35, 61, 86, 119, 144, 166],
            "description": "Loads cached pages, scripts, tabs, and web assets.",
        },
        "IDE": {
            "pages": [2, 4, 2, 6, 8, 2, 10, 4, 12, 6, 14],
            "disk": [25, 45, 65, 95, 125, 155],
            "description": "Simulates an editor with code indexing, debugging, and project file access.",
        },
        "Database Tool": {
            "pages": [8, 9, 10, 8, 11, 12, 13, 8, 9, 14, 15, 12],
            "disk": [30, 54, 78, 102, 126, 150, 174],
            "description": "Simulates table pages, indexes, and storage blocks.",
        },
    }

    def __init__(self, logger):
        self.logger = logger
        self.counter = 0
        self.sessions = {}

    def start_session(self, username, role, application):
        if application not in self.APPLICATIONS:
            raise ValueError("Invalid application selected.")

        self.counter += 1
        session_id = f"LAB-{self.counter:03d}"

        data = self.APPLICATIONS[application]

        session = {
            "session_id": session_id,
            "username": username,
            "role": role,
            "application": application,
            "description": data["description"],
            "pages": data["pages"].copy(),
            "disk_requests": data["disk"].copy(),
            "started_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        }

        self.sessions[session_id] = session

        self.logger.session(
            f"Session started | id='{session_id}' user='{username}' role='{role}' "
            f"application='{application}' pages={session['pages']} disk={session['disk_requests']}"
        )

        return session

    def list_applications(self):
        return list(self.APPLICATIONS.keys())
