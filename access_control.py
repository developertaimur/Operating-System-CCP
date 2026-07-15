class AccessControl:
    """
    Role-Based Access Control for Admin, Student, and Guest.

    Difference from the other version:
    - Guest can only read public files.
    - Student can create files and modify/delete only own files.
    - Admin has full access.
    """

    ROLE_TABLE = {
        "admin": {
            "start_session", "create_dir", "create_file", "read_file",
            "write_file", "delete_file", "list_dir", "view_logs"
        },
        "student": {
            "start_session", "create_dir", "create_file", "read_file",
            "write_file", "delete_file", "list_dir"
        },
        "guest": {
            "start_session", "read_file", "list_dir"
        },
    }

    def __init__(self, logger):
        self.logger = logger

    def normalize(self, role):
        return (role or "guest").strip().lower()

    def is_valid_role(self, role):
        return self.normalize(role) in self.ROLE_TABLE

    def allowed(
        self,
        role,
        operation,
        path="",
        username="guest",
        owner=None,
        visibility="private",
        file_permission="read-write",
    ):
        role = self.normalize(role)
        operation = operation.strip().lower()

        basic_allowed = operation in self.ROLE_TABLE.get(role, set())

        if not basic_allowed:
            self._deny(role, operation, path, username, "operation not allowed for role")
            return False

        if role == "admin":
            return True

        if operation == "read_file":
            if visibility == "public" or owner == username:
                return True

            self._deny(role, operation, path, username, "private file access denied")
            return False

        if operation == "write_file":
            if owner != username:
                self._deny(role, operation, path, username, "write denied because user is not owner")
                return False

            if file_permission == "read-only":
                self._deny(role, operation, path, username, "file is read-only")
                return False

            return True

        if operation == "delete_file":
            if role == "student" and owner == username:
                return True

            self._deny(role, operation, path, username, "delete denied")
            return False

        if operation in {"create_dir", "create_file", "list_dir", "start_session"}:
            return True

        return True

    def _deny(self, role, operation, path, username, reason):
        self.logger.security(
            f"SECURITY VIOLATION | user='{username}' role='{role}' "
            f"operation='{operation}' target='{path}' reason='{reason}'"
        )

    def printable_role_table(self):
        return [
            ("Admin", "Full access to sessions, files, logs, and deletion"),
            ("Student", "Can create/read/write own files; can read public files; can delete own files"),
            ("Guest", "Can start demo session; can only read/list public content"),
        ]
