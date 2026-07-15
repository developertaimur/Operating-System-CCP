from datetime import datetime
import math


class FileNode:
    def __init__(self, name, content, owner, visibility, permission, blocks):
        self.name = name
        self.content = content
        self.owner = owner
        self.visibility = visibility
        self.permission = permission
        self.blocks = blocks
        self.created_at = datetime.now()
        self.modified_at = datetime.now()

    @property
    def size(self):
        return len(self.content)


class DirectoryNode:
    def __init__(self, name):
        self.name = name
        self.children = {}
        self.created_at = datetime.now()


class LinkedStorageManager:
    """
    Hierarchical file system with linked file allocation.

    Difference from indexed allocation:
    Each file is stored as a linked chain of disk blocks:
    block 4 -> block 9 -> block 12 -> None
    """

    def __init__(self, logger, access_control, total_blocks=120, block_size_chars=64):
        self.logger = logger
        self.access = access_control
        self.root = DirectoryNode("/")
        self.total_blocks = total_blocks
        self.block_size_chars = block_size_chars
        self.free_blocks = list(range(total_blocks))
        self.disk_blocks = {}

    def _normalize(self, path):
        path = (path or "").strip()

        if not path:
            raise ValueError("Path cannot be empty.")

        if not path.startswith("/"):
            path = "/" + path

        return [part for part in path.split("/") if part]

    def _split(self, path):
        parts = self._normalize(path)

        if not parts:
            raise ValueError("Cannot perform this operation directly on root.")

        return parts[:-1], parts[-1]

    def _get_directory(self, parts):
        current = self.root

        for part in parts:
            if part not in current.children:
                raise FileNotFoundError(f"Directory '{part}' not found.")

            current = current.children[part]

            if not isinstance(current, DirectoryNode):
                raise NotADirectoryError(f"'{part}' is not a directory.")

        return current

    def _get_file(self, path):
        parent_parts, name = self._split(path)
        parent = self._get_directory(parent_parts)

        if name not in parent.children:
            raise FileNotFoundError(f"File '{name}' not found.")

        node = parent.children[name]

        if not isinstance(node, FileNode):
            raise IsADirectoryError(f"'{name}' is a directory.")

        return node

    def _allocate_linked_blocks(self, content):
        chunks = [
            content[index:index + self.block_size_chars]
            for index in range(0, len(content), self.block_size_chars)
        ]

        if not chunks:
            chunks = [""]

        required = len(chunks)

        if required > len(self.free_blocks):
            raise MemoryError("Not enough simulated disk blocks available.")

        blocks = []

        for _ in range(required):
            blocks.append(self.free_blocks.pop(0))

        for index, block in enumerate(blocks):
            next_block = blocks[index + 1] if index + 1 < len(blocks) else None
            self.disk_blocks[block] = {
                "data": chunks[index],
                "next": next_block,
            }

        return blocks

    def _free_blocks(self, blocks):
        for block in blocks:
            if block in self.disk_blocks:
                del self.disk_blocks[block]

            if block not in self.free_blocks:
                self.free_blocks.append(block)

        self.free_blocks.sort()

    def create_directory(self, path, role, username):
        if not self.access.allowed(role, "create_dir", path=path, username=username):
            print("Access denied: directory creation not allowed.")
            return False

        parent_parts, name = self._split(path)
        parent = self._get_directory(parent_parts)

        if name in parent.children:
            raise FileExistsError(f"'{name}' already exists.")

        parent.children[name] = DirectoryNode(name)
        self.logger.storage(f"Directory created | path='{path}' user='{username}' role='{role}'")
        print(f"Directory created successfully: {path}")
        return True

    def create_file(self, path, content, role, username, visibility="private", permission="read-write"):
        if visibility not in {"public", "private"}:
            raise ValueError("Visibility must be public or private.")

        if permission not in {"read-only", "read-write"}:
            raise ValueError("Permission must be read-only or read-write.")

        if not self.access.allowed(role, "create_file", path=path, username=username):
            print("Access denied: file creation not allowed.")
            return False

        parent_parts, name = self._split(path)
        parent = self._get_directory(parent_parts)

        if name in parent.children:
            raise FileExistsError(f"'{name}' already exists.")

        blocks = self._allocate_linked_blocks(content)
        node = FileNode(name, content, username, visibility, permission, blocks)
        parent.children[name] = node

        self.logger.storage(
            f"File created | path='{path}' owner='{username}' visibility='{visibility}' "
            f"permission='{permission}' linked_blocks={self.linked_chain(blocks)}"
        )

        print(f"File created successfully: {path}")
        print(f"Linked allocation chain: {self.linked_chain(blocks)}")
        return True

    def read_file(self, path, role, username):
        node = self._get_file(path)

        if not self.access.allowed(
            role,
            "read_file",
            path=path,
            username=username,
            owner=node.owner,
            visibility=node.visibility,
            file_permission=node.permission,
        ):
            print("Access denied: read not allowed.")
            return None

        self.logger.storage(
            f"File read | path='{path}' user='{username}' linked_blocks={self.linked_chain(node.blocks)}"
        )

        print("\nFILE READ RESULT")
        print("-" * 75)
        print(f"Path: {path}")
        print(f"Owner: {node.owner}")
        print(f"Visibility: {node.visibility}")
        print(f"Permission: {node.permission}")
        print(f"Linked allocation chain: {self.linked_chain(node.blocks)}")
        print("Content:")
        print(node.content)
        print("-" * 75)

        return {
            "path": path,
            "content": node.content,
            "blocks": node.blocks.copy(),
            "owner": node.owner,
            "visibility": node.visibility,
            "permission": node.permission,
        }

    def write_file(self, path, content, role, username):
        node = self._get_file(path)

        if not self.access.allowed(
            role,
            "write_file",
            path=path,
            username=username,
            owner=node.owner,
            visibility=node.visibility,
            file_permission=node.permission,
        ):
            print("Access denied: write not allowed.")
            return False

        self._free_blocks(node.blocks)
        node.blocks = self._allocate_linked_blocks(content)
        node.content = content
        node.modified_at = datetime.now()

        self.logger.storage(
            f"File written | path='{path}' user='{username}' new_chain={self.linked_chain(node.blocks)}"
        )

        print(f"File updated successfully: {path}")
        print(f"New linked allocation chain: {self.linked_chain(node.blocks)}")
        return True

    def delete_file(self, path, role, username):
        parent_parts, name = self._split(path)
        parent = self._get_directory(parent_parts)

        if name not in parent.children:
            raise FileNotFoundError(f"File '{name}' not found.")

        node = parent.children[name]

        if not isinstance(node, FileNode):
            raise IsADirectoryError(f"'{name}' is a directory.")

        if not self.access.allowed(
            role,
            "delete_file",
            path=path,
            username=username,
            owner=node.owner,
            visibility=node.visibility,
            file_permission=node.permission,
        ):
            print("Access denied: delete not allowed.")
            return False

        chain = self.linked_chain(node.blocks)
        self._free_blocks(node.blocks)
        del parent.children[name]

        self.logger.storage(f"File deleted | path='{path}' user='{username}' released_chain={chain}")
        print(f"File deleted successfully: {path}")
        return True

    def list_directory(self, path, role, username):
        if not self.access.allowed(role, "list_dir", path=path, username=username):
            print("Access denied: list directory not allowed.")
            return False

        parts = [] if path == "/" else self._normalize(path)
        directory = self.root if not parts else self._get_directory(parts)

        print(f"\nDIRECTORY LISTING: {path}")
        print("-" * 95)
        print(f"{'Type':<12}{'Name':<22}{'Owner':<14}{'Visibility':<12}{'Permission':<14}{'Blocks'}")
        print("-" * 95)

        if not directory.children:
            print("Empty directory.")

        for name, node in directory.children.items():
            if isinstance(node, DirectoryNode):
                print(f"{'Directory':<12}{name:<22}{'-':<14}{'-':<12}{'-':<14}{'-'}")
            else:
                print(
                    f"{'File':<12}{name:<22}{node.owner:<14}{node.visibility:<12}"
                    f"{node.permission:<14}{self.linked_chain(node.blocks)}"
                )

        print("-" * 95)
        self.logger.storage(f"Directory listed | path='{path}' user='{username}'")
        return True

    def linked_chain(self, blocks):
        if not blocks:
            return "None"

        return " -> ".join(str(block) for block in blocks) + " -> None"

    def storage_stats(self):
        used = self.total_blocks - len(self.free_blocks)
        utilization = (used / self.total_blocks) * 100

        return {
            "total_blocks": self.total_blocks,
            "used_blocks": used,
            "free_blocks": len(self.free_blocks),
            "storage_utilization": utilization,
        }

    def print_storage_stats(self):
        stats = self.storage_stats()

        print("\nSTORAGE STATUS")
        print("-" * 75)
        print(f"Allocation technique: Linked List Allocation")
        print(f"Total blocks: {stats['total_blocks']}")
        print(f"Used blocks: {stats['used_blocks']}")
        print(f"Free blocks: {stats['free_blocks']}")
        print(f"Storage utilization: {stats['storage_utilization']:.2f}%")
        print("-" * 75)
