![Ansible](https://img.shields.io/badge/Ansible-EE0000.svg?style=for-the-badge&logo=Ansible&logoColor=white)
![Python](https://img.shields.io/badge/Python-3.14-3776AB.svg?style=for-the-badge&logo=Python&logoColor=white)
![Task](https://img.shields.io/badge/Task-29BEB0.svg?style=for-the-badge&logo=Task&logoColor=white)
![Ruff](https://img.shields.io/badge/Ruff-D7FF64.svg?style=for-the-badge&logo=Ruff&logoColor=black)
![uv](https://img.shields.io/badge/uv-DE5FE9.svg?style=for-the-badge&logo=uv&logoColor=white)
![License: GPL v3](https://img.shields.io/badge/License-GPLv3-blue.svg?style=for-the-badge)

# Ansible Collection — cdelgehier.sfs

Ansible module for managing files on **Secure File Service (SFS)**: upload, download, list and delete.

## Network flow

```mermaid
flowchart LR
    subgraph Controller
        Ansible[Ansible Controller]
    end

    subgraph SFS
        API[SFS API<br>HTTPS :443]
    end

    Ansible -->|"PUT /org/context/ (upload)"| API
    Ansible -->|"GET /org/context/file (download)"| API
    Ansible -->|"DELETE /org/context/file"| API
    Ansible -->|"GET /org/ (list)"| API

    style Controller fill:#2d2d2d,stroke:#EE0000,color:#fff
    style SFS fill:#2d2d2d,stroke:#3776AB,color:#fff
```

## Installation

### From Ansible Galaxy

```bash
ansible-galaxy collection install cdelgehier.sfs
```

### From Git

Add the collection to your `collections/requirements.yml`:

```yaml
---
collections:
  - name: cdelgehier.sfs
    src: https://github.com/cdelgehier/sfs-ansible-module.git
    type: git
    version: v1.1.0
```

Then install:

```bash
ansible-galaxy collection install -r collections/requirements.yml
```

## Authentication

The module uses three variables that can be set per-task or via environment variables:

| Parameter  | Environment variable | Description |
|------------|----------------------|-------------|
| `url`      | `SFS_UPLOAD_URL`     | Base URL of the SFS API |
| `user`     | `TOWER_USERNAME`     | Username for authentication |
| `password` | `TOWER_PASSWORD`     | Password for authentication |

```bash
export SFS_UPLOAD_URL='https://secure-file-service.local'
export TOWER_USERNAME='local_user'
export TOWER_PASSWORD='MyP@5sW0RD'
```

## Module parameters

| Parameter          | Type   | Required | Default         | Description |
|--------------------|--------|----------|-----------------|-------------|
| `method`           | str    | no       | `put`           | Action: `put`, `get`, `delete`, `list_contexts`, `list_files`, `file_most_recent` |
| `org`              | str    | yes      |                 | Organization namespace |
| `context`          | str    | no       |                 | Context (folder) where files are stored |
| `local_file_path`  | str    | no       | `$PWD/sfs`      | Local directory (source for upload, destination for download) |
| `remote_file_name` | str    | no       | auto-generated  | Filename on SFS |
| `url`              | str    | no       | `$SFS_UPLOAD_URL` | SFS API URL |
| `user`             | str    | no       | `$TOWER_USERNAME` | Username |
| `password`         | str    | no       | `$TOWER_PASSWORD` | Password |
| `cert_verify`      | bool   | no       | `true`          | Enable TLS verification |

## Usage

### Upload a file

```yaml
- name: Push file to a context
  cdelgehier.sfs.sfs:
    org: "{{ org }}"
    context: "{{ context }}"
    local_file_path: /path/to/folder
```

### Download a file

```yaml
- name: Get a file from a context
  cdelgehier.sfs.sfs:
    method: get
    org: "{{ org }}"
    context: "{{ context }}"
    remote_file_name: "{{ remote_file_name }}"
    local_file_path: /tmp
```

### Delete a file

```yaml
- name: Delete a file from a context
  cdelgehier.sfs.sfs:
    method: delete
    org: "{{ org }}"
    context: "{{ context }}"
    remote_file_name: test.zip
```

### List contexts

```yaml
- name: List contexts
  cdelgehier.sfs.sfs:
    method: list_contexts
    org: "{{ org }}"
```

### List files in a context

```yaml
- name: List files in a context
  cdelgehier.sfs.sfs:
    method: list_files
    org: "{{ org }}"
    context: "{{ context }}"
```

### Get the most recent file

```yaml
- name: Return the latest file in a context
  cdelgehier.sfs.sfs:
    method: file_most_recent
    org: "{{ org }}"
    context: "{{ context }}"
```

## Development

Requires [uv](https://docs.astral.sh/uv/) and [Task](https://taskfile.dev/).

```bash
task lint          # ruff check
task test          # run tests with coverage
```

## Changelog

See [CHANGELOG.md](CHANGELOG.md).

## License

GNU General Public License v3.0 — see [LICENSE](LICENSE).
