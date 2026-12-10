"""Direct Python connection to Blender MCP server on port 9876."""
import socket
import json
import sys
import time


def send_command(host, port, command_type, params=None, timeout=60.0):
    """Send a command to Blender's MCP server and return the response."""
    cmd = {"type": command_type, "params": params or {}}
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.settimeout(timeout)
    s.connect((host, port))
    s.sendall(json.dumps(cmd).encode("utf-8"))
    
    chunks = []
    while True:
        try:
            chunk = s.recv(8192)
            if not chunk:
                break
            chunks.append(chunk)
            data = b"".join(chunks)
            try:
                json.loads(data.decode("utf-8"))
                break
            except json.JSONDecodeError:
                continue
        except socket.timeout:
            break
    
    s.close()
    raw = b"".join(chunks)
    return json.loads(raw.decode("utf-8"))


def get_scene():
    return send_command("localhost", 9876, "get_scene_info", {})


def execute_code(code):
    return send_command("localhost", 9876, "execute_code", {"code": code}, timeout=120.0)


def save_scene():
    return execute_code('import bpy; bpy.ops.wm.save_as_mainfile()')


def get_viewport_screenshot():
    return send_command("localhost", 9876, "get_viewport_screenshot", {})


if __name__ == "__main__":
    action = sys.argv[1] if len(sys.argv) > 1 else "scene"
    
    if action == "scene":
        result = get_scene()
    elif action == "save":
        result = save_scene()
    elif action == "screenshot":
        result = get_viewport_screenshot()
    elif action == "exec" and len(sys.argv) > 2:
        code = sys.argv[2]
        result = execute_code(code)
    else:
        print("Usage: blender_connect.py [scene|save|screenshot|exec <code>]")
        sys.exit(1)
    
    print(json.dumps(result, indent=2))
