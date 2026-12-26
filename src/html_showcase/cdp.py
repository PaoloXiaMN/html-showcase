"""Zero-dependency Chrome DevTools Protocol (CDP) client for fast single-session slide capture."""

import base64
import hashlib
import json
import os
import socket
import struct
import subprocess
import time
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional
from urllib.parse import urlparse


class _CDPWebSocket:
    """Minimal RFC-6455 WebSocket client over localhost using only Python stdlib."""

    def __init__(self, ws_url: str, timeout: float = 20.0) -> None:
        parsed = urlparse(ws_url)
        host = parsed.hostname or "127.0.0.1"
        port = parsed.port
        if not port:
            raise ValueError(f"Invalid CDP WebSocket URL: {ws_url}")
        path = parsed.path or "/"
        if parsed.query:
            path += "?" + parsed.query

        self._sock = socket.create_connection((host, port), timeout=timeout)
        self._sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        key = base64.b64encode(os.urandom(16)).decode("ascii")
        handshake = (
            f"GET {path} HTTP/1.1\r\n"
            f"Host: {host}:{port}\r\n"
            "Upgrade: websocket\r\n"
            "Connection: Upgrade\r\n"
            f"Sec-WebSocket-Key: {key}\r\n"
            "Sec-WebSocket-Version: 13\r\n\r\n"
        ).encode("ascii")
        self._sock.sendall(handshake)

        buf = b""
        while b"\r\n\r\n" not in buf:
            chunk = self._sock.recv(4096)
            if not chunk:
                self.close()
                raise RuntimeError("CDP WebSocket handshake closed prematurely")
            buf += chunk

        header_bytes, self._leftover = buf.split(b"\r\n\r\n", 1)
        header_text = header_bytes.decode("latin1", errors="replace")
        if " 101 " not in header_text.splitlines()[0]:
            self.close()
            raise RuntimeError(f"CDP WebSocket handshake rejected: {header_text[:200]}")
        expected = base64.b64encode(
            hashlib.sha1((key + "258EAFA5-E914-47DA-95CA-C5AB0DC85B11").encode("ascii")).digest()
        ).decode("ascii")
        if expected.lower() not in header_text.lower():
            self.close()
            raise RuntimeError("CDP WebSocket Sec-WebSocket-Accept mismatch")
        self._next_id = 0

    def close(self) -> None:
        try:
            self._sock.close()
        except Exception:
            pass

    def _read_exact(self, n: int) -> bytes:
        if len(self._leftover) >= n:
            out, self._leftover = self._leftover[:n], self._leftover[n:]
            return out
        chunks = [self._leftover]
        rem = n - len(self._leftover)
        self._leftover = b""
        while rem > 0:
            chunk = self._sock.recv(min(65536, max(4096, rem)))
            if not chunk:
                raise RuntimeError("CDP WebSocket unexpected EOF")
            if len(chunk) <= rem:
                chunks.append(chunk)
                rem -= len(chunk)
            else:
                chunks.append(chunk[:rem])
                self._leftover = chunk[rem:]
                rem = 0
        return b"".join(chunks)

    def _send_frame(self, payload: bytes, opcode: int = 0x1) -> None:
        mask_key = os.urandom(4)
        length = len(payload)
        header = bytearray([0x80 | opcode])
        if length < 126:
            header.append(0x80 | length)
        elif length < 65536:
            header.append(0x80 | 126)
            header.extend(struct.pack("!H", length))
        else:
            header.append(0x80 | 127)
            header.extend(struct.pack("!Q", length))
        header.extend(mask_key)
        # Fast XOR masking in 4-byte blocks via int.from_bytes
        pad = (4 - (length % 4)) % 4
        if pad:
            padded = payload + b"\x00" * pad
        else:
            padded = payload
        mask_int = int.from_bytes(mask_key * (len(padded) // 4), "big")
        masked = (int.from_bytes(padded, "big") ^ mask_int).to_bytes(len(padded), "big")
        if pad:
            masked = masked[:-pad]
        self._sock.sendall(bytes(header) + masked)

    def _recv_message(self) -> str:
        fragments: List[bytes] = []
        while True:
            b0, b1 = self._read_exact(2)
            fin = bool(b0 & 0x80)
            opcode = b0 & 0x0F
            masked = bool(b1 & 0x80)
            length = b1 & 0x7F
            if length == 126:
                length = struct.unpack("!H", self._read_exact(2))[0]
            elif length == 127:
                length = struct.unpack("!Q", self._read_exact(8))[0]
            mask_key = self._read_exact(4) if masked else b""
            data = self._read_exact(length) if length else b""
            if masked and data:
                data = bytes(b ^ mask_key[i & 3] for i, b in enumerate(data))

            if opcode == 0x8:  # Close
                raise RuntimeError("CDP WebSocket closed by browser")
            if opcode == 0x9:  # Ping -> Pong
                self._send_frame(data, opcode=0xA)
                continue
            if opcode == 0xA:  # Pong
                continue
            fragments.append(data)
            if fin:
                return b"".join(fragments).decode("utf-8")

    def call(self, method: str, params: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        self._next_id += 1
        req_id = self._next_id
        msg = json.dumps({"id": req_id, "method": method, "params": params or {}}).encode("utf-8")
        self._send_frame(msg)
        while True:
            raw = self._recv_message()
            resp = json.loads(raw)
            if resp.get("id") == req_id:
                if "error" in resp:
                    raise RuntimeError(f"CDP {method} error: {resp['error']}")
                return resp.get("result") or {}

    def wait_for_event(self, event_name: str, deadline: float) -> Dict[str, Any]:
        while time.monotonic() < deadline:
            raw = self._recv_message()
            msg = json.loads(raw)
            if msg.get("method") == event_name:
                return msg.get("params") or {}
        raise TimeoutError(f"Timed out waiting for CDP event {event_name}")


def _no_proxy_json(url: str, timeout: float = 5.0) -> Any:
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    with opener.open(url, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def capture_all_slides_cdp(
    chrome_args: List[str],
    user_data_dir: str,
    base_file_url: str,
    total_slides: int,
    out_dir: Path,
    stem: str,
    width: int,
    height: int,
    scale: float,
    timeout_sec: int = 45,
) -> Dict[str, Any]:
    """Capture all slides in a single headless Chrome instance via local CDP."""
    cmd = list(chrome_args) + [
        "--hide-scrollbars",
        "--remote-debugging-port=0",
        "--remote-allow-origins=*",
        f"--window-size={width},{height}",
        "about:blank",
    ]
    proc = subprocess.Popen(
        cmd,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
        text=True,
    )
    ws: Optional[_CDPWebSocket] = None
    try:
        port_file = Path(user_data_dir) / "DevToolsActivePort"
        port: Optional[int] = None
        deadline = time.monotonic() + min(8.0, float(timeout_sec))
        while time.monotonic() < deadline:
            if proc.poll() is not None:
                err = (proc.stderr.read() if proc.stderr else "").strip()
                raise RuntimeError(f"Chrome exited early ({proc.returncode}): {err[:300]}")
            if port_file.is_file():
                lines = port_file.read_text(encoding="utf-8", errors="ignore").splitlines()
                if lines and lines[0].strip().isdigit():
                    candidate = int(lines[0].strip())
                    if candidate > 0:
                        port = candidate
                        break
            time.sleep(0.04)

        if not port:
            raise RuntimeError("CDP DevToolsActivePort did not appear in time")

        targets: List[Dict[str, Any]] = []
        while time.monotonic() < deadline:
            try:
                targets = _no_proxy_json(f"http://127.0.0.1:{port}/json/list", timeout=2.0)
                if any(t.get("type") == "page" and t.get("webSocketDebuggerUrl") for t in targets):
                    break
            except Exception:
                pass
            time.sleep(0.04)

        page_target = next(
            (t for t in targets if t.get("type") == "page" and t.get("webSocketDebuggerUrl")),
            None,
        )
        if not page_target:
            raise RuntimeError("No inspectable CDP page target found")

        ws = _CDPWebSocket(page_target["webSocketDebuggerUrl"], timeout=float(timeout_sec))
        ws.call("Page.enable")
        ws.call(
            "Emulation.setDeviceMetricsOverride",
            {
                "width": int(width),
                "height": int(height),
                "deviceScaleFactor": float(scale),
                "mobile": False,
            },
        )
        ws.call("Page.navigate", {"url": f"{base_file_url}#1"})
        ws.wait_for_event("Page.loadEventFired", time.monotonic() + float(timeout_sec))
        ws.call(
            "Runtime.evaluate",
            {
                "expression": (
                    "(document.fonts && document.fonts.ready ? document.fonts.ready : Promise.resolve())"
                    ".then(() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r))))"
                ),
                "awaitPromise": True,
            },
        )

        exported_paths: List[str] = []
        total_bytes = 0
        for idx in range(1, total_slides + 1):
            if idx > 1:
                ws.call(
                    "Runtime.evaluate",
                    {
                        "expression": (
                            f"new Promise(r => {{ "
                            f"if (window.deckJump) window.deckJump({idx - 1}); "
                            f"else location.hash = '#{idx}'; "
                            f"requestAnimationFrame(() => requestAnimationFrame(r)); }})"
                        ),
                        "awaitPromise": True,
                    },
                )
            shot = ws.call(
                "Page.captureScreenshot",
                {"format": "png", "captureBeyondViewport": False},
            )
            png_bytes = base64.b64decode(shot["data"])
            slide_out = out_dir / f"{stem}-{idx:02d}.png"
            slide_out.write_bytes(png_bytes)
            exported_paths.append(str(slide_out))
            total_bytes += len(png_bytes)

        return {
            "exported_paths": exported_paths,
            "total_bytes": total_bytes,
            "engine": "cdp-single-session",
        }
    finally:
        if ws is not None:
            ws.close()
        if proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=3)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait(timeout=2)
        if proc.stderr:
            proc.stderr.close()
