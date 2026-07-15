# Digital Lab Operating System Simulator
## A Session-Based Resource Management Simulation

This is a second CCP variant designed around the same professor requirements, but with a different implementation style.

## Why this version is different

This version is session/process-based instead of only file-operation based.

Main differences:
- Memory: FIFO and Optimal replacement
- File allocation: Linked List Allocation
- Disk scheduling: SCAN and C-SCAN
- Security: public/private files with Admin, Student, Guest roles
- UI: session-oriented professional GUI with popup terminal

## How to Run

```bash
python gui.py
```

or

```bash
python main.py
```

## Recommended Demo Flow

1. Login as student1 / student
2. Start a session using Compiler or IDE
3. Show FIFO memory simulation
4. Show SCAN disk scheduling
5. Create directory `/lab`
6. Create file `/lab/session_notes.txt`
7. Set visibility to private
8. Login as guest
9. Try to read/delete the private file
10. Show security log

## CCP Requirement Mapping

- Paging system: implemented with FIFO and Optimal
- Page faults: counted and logged
- Page replacement: FIFO and Optimal
- File system: hierarchical directories and files
- File operations: create, read, write, delete, list
- Permissions: read-only/read-write plus public/private visibility
- File allocation: linked list allocation
- Disk scheduling: FCFS, SCAN, C-SCAN
- Security: Admin, Student, Guest roles
- Logs: memory, storage, disk, security, session, audit

## Important Note

This is not a real operating system kernel. It is an academic simulator for OS resource management concepts.


## UI Difference

This version uses a completely different user interface from the first project:
- Top navigation instead of sidebar
- Teal/indigo command-center theme
- Session-first workflow
- Light dashboard hero section
- Separate simulation output console
- Responsive card layout
