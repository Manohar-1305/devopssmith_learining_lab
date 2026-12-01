# files/shell_scripting.py

import json
import os
import tempfile
import threading
from pathlib import Path

from flask import Blueprint, jsonify, render_template, request, session

import files.ansible as ansible


shell_scripting_bp = Blueprint("shell_scripting_lab", __name__)

SHELL_SCRIPTING_DOCUMENTS_DIR = (
    Path(__file__).resolve().parent.parent
    / "documents"
    / "shell_scripting"
)

SHELL_SCRIPTING_PROGRESS_DIR = (
    Path(__file__).resolve().parent.parent
    / "instance"
    / "progress"
)

SHELL_SCRIPTING_PROGRESS_LOCK = threading.Lock()

ALLOWED_DOCUMENT_EXTENSIONS = {".html", ".htm", ".md", ".txt"}


def shell_scripting_creation_script(ctx):
    header = (
        f"NETWORK={ctx.network}\n"
        f"NAME={ctx.name('shell-scripting-server')}\n"
    )

    return header + r"""set -Eeuo pipefail

command -v docker >/dev/null 2>&1 || {
    echo "Docker is not installed on the remote VM." >&2
    exit 127
}

docker network inspect "$NETWORK" >/dev/null 2>&1 || \
    docker network create "$NETWORK" >/dev/null

if ! docker image inspect ubuntu:24.04 >/dev/null 2>&1; then
    docker pull ubuntu:24.04 >/dev/null
fi

if ! docker container inspect "$NAME" >/dev/null 2>&1; then
    docker run -d \
        --name "$NAME" \
        --hostname shell-scripting-server \
        --network "$NETWORK" \
        --network-alias shell-scripting-server \
        --restart unless-stopped \
        ubuntu:24.04 sleep infinity >/dev/null
else
    docker network connect "$NETWORK" "$NAME" >/dev/null 2>&1 || true
fi

docker start "$NAME" >/dev/null

running=$(docker inspect -f '{{.State.Running}}' "$NAME" 2>/dev/null || true)

[ "$running" = true ] || {
    echo "Shell scripting container did not start." >&2
    exit 1
}

echo "Shell scripting container is running."
"""


def shell_scripting_post_setup(ctx):
    header = f"NAME={ctx.name('shell-scripting-server')}\n"

    script = header + r"""set -Eeuo pipefail

docker exec -d "$NAME" bash -lc '
    export DEBIAN_FRONTEND=noninteractive

    if command -v jq >/dev/null 2>&1 &&
       command -v vim >/dev/null 2>&1 &&
       command -v ping >/dev/null 2>&1; then
        exit 0
    fi

    apt-get update -qq

    apt-get install -y -qq \
        bash \
        coreutils \
        findutils \
        grep \
        sed \
        gawk \
        curl \
        wget \
        vim \
        nano \
        less \
        procps \
        iproute2 \
        iputils-ping \
        dnsutils \
        net-tools \
        tar \
        gzip \
        unzip \
        jq
'

echo "Shell scripting container is ready. Package installation is running in the background."
"""

    return ansible.run_remote_script(script, timeout=30)


def get_shell_scripting_documents():
    documents = []

    if not SHELL_SCRIPTING_DOCUMENTS_DIR.is_dir():
        return documents

    for file_path in sorted(
        SHELL_SCRIPTING_DOCUMENTS_DIR.iterdir(),
        key=lambda path: path.name.lower(),
    ):
        if not file_path.is_file():
            continue

        if file_path.suffix.lower() not in ALLOWED_DOCUMENT_EXTENSIONS:
            continue

        try:
            content = file_path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue

        documents.append({
            "name": file_path.name,
            "title": (
                file_path.stem
                .replace("_", " ")
                .replace("-", " ")
                .title()
            ),
            "content": content,
        })

    return documents


def get_shell_scripting_user():
    username = session.get("username") or session.get("user")

    if isinstance(username, dict):
        username = (
            username.get("username")
            or username.get("email")
            or username.get("id")
        )

    if username is None:
        return None

    username = str(username).strip()

    return username or None


def get_shell_scripting_progress_file(username):
    safe_username = str(username)
    filename = f"{safe_username.encode('utf-8').hex()}.json"

    return SHELL_SCRIPTING_PROGRESS_DIR / filename


def read_shell_scripting_completed_documents(username):
    progress_file = get_shell_scripting_progress_file(username)

    if not progress_file.is_file():
        return []

    try:
        data = json.loads(progress_file.read_text(encoding="utf-8"))
        completed = data.get("completed", [])

        if not isinstance(completed, list):
            return []

        return completed

    except (OSError, json.JSONDecodeError, AttributeError):
        return []


def save_shell_scripting_completed_documents(username, completed):
    SHELL_SCRIPTING_PROGRESS_DIR.mkdir(parents=True, exist_ok=True)

    progress_file = get_shell_scripting_progress_file(username)

    payload = {"completed": completed}
    temporary_file = None

    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=SHELL_SCRIPTING_PROGRESS_DIR,
            delete=False,
            suffix=".tmp",
        ) as file:
            json.dump(payload, file, indent=2)
            temporary_file = file.name

        os.replace(temporary_file, progress_file)

    finally:
        if temporary_file and os.path.exists(temporary_file):
            os.remove(temporary_file)


def build_shell_scripting_progress(username):
    documents = get_shell_scripting_documents()

    with SHELL_SCRIPTING_PROGRESS_LOCK:
        completed_names = read_shell_scripting_completed_documents(username)

    document_names = [doc["name"] for doc in documents]

    completed_names = [
        name for name in completed_names
        if name in document_names
    ]

    completed_set = set(completed_names)

    current_document = None

    for doc in documents:
        if doc["name"] not in completed_set:
            current_document = doc["name"]
            break

    progress_documents = []

    for doc in documents:
        if doc["name"] in completed_set:
            status = "completed"
        elif doc["name"] == current_document:
            status = "current"
        else:
            status = "locked"

        progress_documents.append({
            "name": doc["name"],
            "title": doc["title"],
            "status": status,
            "has_check": False,
        })

    total = len(documents)
    completed_count = len(completed_set)

    percent = (
        round((completed_count / total) * 100)
        if total
        else 0
    )

    return {
        "success": True,
        "documents": progress_documents,
        "current": current_document,
        "completed": completed_count,
        "total": total,
        "percent": percent,
        "complete": total > 0 and completed_count == total,
    }


ansible.register_lab(
    "shell_scripting",
    shell_scripting_creation_script,
    post_setup=shell_scripting_post_setup,
)


@shell_scripting_bp.route("/shell-scripting")
def shell_scripting_page():
    if "user_id" not in session:
        return redirect("/login?next=/shell-scripting")

    return ansible.render_lab_template(
        "shell_scripting.html",
        "shell_scripting",
    )


@shell_scripting_bp.route("/shell-scripting/document")
def shell_scripting_document_page():
    return render_template(
        "document.html",
        host_ip=ansible.VM_HOST_IP,
        labs=ansible.LABS,
        LABS=ansible.LABS,
        networks=ansible.NETWORKS,
        current_lab="shell_scripting",
        slug="shell_scripting",
    )


@shell_scripting_bp.get("/api/shell_scripting/documents")
def shell_scripting_documents():
    try:
        return jsonify({
            "success": True,
            "documents": get_shell_scripting_documents(),
        })
    except Exception as exc:
        return jsonify({
            "success": False,
            "error": str(exc),
        }), 500


@shell_scripting_bp.get("/api/shell_scripting/progress")
def shell_scripting_progress():
    username = get_shell_scripting_user()

    if not username:
        return jsonify({
            "success": False,
            "error": "User session not found. Please log in again.",
        }), 401

    try:
        return jsonify(build_shell_scripting_progress(username))
    except Exception as exc:
        return jsonify({
            "success": False,
            "error": str(exc),
        }), 500


@shell_scripting_bp.post("/api/shell_scripting/progress/complete")
def shell_scripting_progress_complete():
    username = get_shell_scripting_user()

    if not username:
        return jsonify({
            "success": False,
            "error": "User session not found. Please log in again.",
        }), 401

    try:
        payload = request.get_json(silent=True) or {}
        requested_name = payload.get("name")

        if not requested_name:
            return jsonify({
                "success": False,
                "error": "Document name is required.",
            }), 400

        documents = get_shell_scripting_documents()
        document_names = [doc["name"] for doc in documents]

        if requested_name not in document_names:
            return jsonify({
                "success": False,
                "error": "Invalid document.",
            }), 404

        with SHELL_SCRIPTING_PROGRESS_LOCK:
            completed = read_shell_scripting_completed_documents(username)

            completed = [
                name for name in completed
                if name in document_names
            ]

            current_document = next(
                (
                    name for name in document_names
                    if name not in completed
                ),
                None,
            )

            if current_document is None:
                return jsonify(build_shell_scripting_progress(username))

            if requested_name != current_document:
                return jsonify({
                    "success": False,
                    "error": (
                        "Complete the current document before proceeding."
                    ),
                }), 403

            completed.append(requested_name)

            save_shell_scripting_completed_documents(
                username,
                completed,
            )

        return jsonify(build_shell_scripting_progress(username))

    except Exception as exc:
        return jsonify({
            "success": False,
            "error": str(exc),
        }), 500


@shell_scripting_bp.post("/api/shell_scripting/progress/reset")
def shell_scripting_progress_reset():
    username = get_shell_scripting_user()

    if not username:
        return jsonify({
            "success": False,
            "error": "User session not found. Please log in again.",
        }), 401

    try:
        with SHELL_SCRIPTING_PROGRESS_LOCK:
            save_shell_scripting_completed_documents(username, [])

        return jsonify(build_shell_scripting_progress(username))

    except Exception as exc:
        return jsonify({
            "success": False,
            "error": str(exc),
        }), 500


@shell_scripting_bp.get("/api/shell_scripting/status")
def shell_scripting_status():
    try:
        return jsonify(ansible.lab_status("shell_scripting"))
    except Exception as exc:
        return jsonify({
            "success": False,
            "error": str(exc),
        }), 500


@shell_scripting_bp.post("/api/shell_scripting/create")
def shell_scripting_create():
    return ansible.start_lab_creation("shell_scripting")


@shell_scripting_bp.post("/api/shell_scripting/stop")
def shell_scripting_stop():
    return ansible.stop_lab("shell_scripting")


@shell_scripting_bp.post("/api/shell_scripting/destroy")
def shell_scripting_destroy():
    return ansible.destroy_lab_route_for("shell_scripting")


@shell_scripting_bp.post(
    "/api/shell_scripting/containers/<container>/start"
)
def shell_scripting_container_start(container):
    if container != "shell-scripting-server":
        return jsonify({
            "success": False,
            "error": "Invalid Shell Scripting host.",
        }), 404

    return ansible.container_action(
        "shell_scripting",
        container,
        "start",
    )


@shell_scripting_bp.post(
    "/api/shell_scripting/containers/<container>/stop"
)
def shell_scripting_container_stop(container):
    if container != "shell-scripting-server":
        return jsonify({
            "success": False,
            "error": "Invalid Shell Scripting host.",
        }), 404

    return ansible.container_action(
        "shell_scripting",
        container,
        "stop",
    )


@shell_scripting_bp.delete(
    "/api/shell_scripting/containers/<container>"
)
def shell_scripting_container_delete(container):
    if container != "shell-scripting-server":
        return jsonify({
            "success": False,
            "error": "Invalid Shell Scripting host.",
        }), 404

    return ansible.container_action(
        "shell_scripting",
        container,
        "delete",
    )


@shell_scripting_bp.post("/api/shell_scripting/terminal/open")
def shell_scripting_terminal_open():
    return ansible.terminal_open_for_lab("shell_scripting")


ansible.app.register_blueprint(shell_scripting_bp)
