"""Remote TV lewat web: server kecil yang menjembatani HP/iPad dengan Android TV.

Jalankan:  .venv\\Scripts\\python.exe server.py   (atau klik dua kali jalankan.bat)
Buka:      http://<IP-PC>:8765 dari HP/iPad di jaringan yang sama.

Alur: browser <-WebSocket-> server ini <-TLS, protokol remote Android TV v2-> TV.
"""
from __future__ import annotations

import asyncio
import functools
import ipaddress
import json
import logging
import math
import platform
import re
import socket
import struct
import sys
import time
import zlib
from datetime import date
from pathlib import Path
from urllib.parse import urlparse

from aiohttp import ClientSession, ClientTimeout, WSMsgType, web
from androidtvremote2 import AndroidTVRemote, CannotConnect, ConnectionClosed, InvalidAuth
from androidtvremote2.remotemessage_pb2 import RemoteKeyCode

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"
STATIC = HERE / "static"
CERT = DATA / "cert.pem"
KEY = DATA / "key.pem"
CONFIG = DATA / "config.json"
STATISTIK = DATA / "statistik.json"

VERSI = "1.1.0"
ALAMAT_STATISTIK = "https://api.kodokapp.com/api/events"
ALAMAT_VERSI = "https://kodokapp.com/downloads/versi.json"

CLIENT_NAME = "Remote PC"
DEFAULT_PORT = 8765
PAIR_PORT = 6467
RELOCATE_AFTER_S = 45

_WANTED_KEYS = [
    "DPAD_UP", "DPAD_DOWN", "DPAD_LEFT", "DPAD_RIGHT", "DPAD_CENTER",
    "BACK", "HOME", "MENU", "SETTINGS", "TV_INPUT", "POWER",
    "VOLUME_UP", "VOLUME_DOWN", "VOLUME_MUTE", "CHANNEL_UP", "CHANNEL_DOWN",
    "MEDIA_PLAY_PAUSE", "MEDIA_REWIND", "MEDIA_FAST_FORWARD", "MEDIA_NEXT",
    "MEDIA_PREVIOUS", "MEDIA_STOP", "DEL", "ENTER", "SEARCH", "INFO", "GUIDE",
    "CAPTIONS", *[str(i) for i in range(10)],
]
KEYS = frozenset(k for k in _WANTED_KEYS if f"KEYCODE_{k}" in RemoteKeyCode.keys())


def _reg(kunci: str, nama: str) -> str:
    """Nilai registry pengguna ini; kosong kalau bukan Windows atau nilainya nggak ada."""
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, rf"Control Panel\International{kunci}") as k:
            return str(winreg.QueryValueEx(k, nama)[0])
    except (ImportError, OSError):
        return ""


# Bahasa teks konsol: culture id-* atau region Indonesia (GeoId 111). Sama dengan jalankan.bat dan autostart.ps1.
INDONESIA = _reg("", "LocaleName").lower().startswith("id-") or _reg(r"\Geo", "Nation") == "111"


def t(id: str, en: str) -> str:
    return id if INDONESIA else en


def dua(id: str, en: str) -> dict:
    """Pesan buat halaman, dua bahasa sekaligus: HP yang membukanya yang memilih."""
    return {"message": id, "message_en": en}

# "link" berupa URL (deep link) atau nama paket Android (dibuka lewat market://launch).
DEFAULT_APPS = [
    {"id": "youtube", "name": "YouTube", "link": "https://www.youtube.com"},
    {"id": "netflix", "name": "Netflix", "link": "https://www.netflix.com/title"},
    {"id": "prime", "name": "Prime Video", "link": "https://app.primevideo.com"},
    {"id": "spotify", "name": "Spotify", "link": "com.spotify.tv.android"},
]

if sys.stdout is None or sys.stderr is None:  # dijalankan lewat pythonw (autostart): log ke file
    DATA.mkdir(exist_ok=True)
    _log_path = DATA / "server.log"
    if _log_path.exists() and _log_path.stat().st_size > 1_000_000:
        _log_path.replace(DATA / "server.log.1")
    sys.stdout = sys.stderr = open(_log_path, "a", encoding="utf-8", buffering=1)

logging.basicConfig(level=logging.INFO, format="[%(asctime)s] %(message)s", datefmt="%H:%M:%S")
log = logging.getLogger("tvremote")


def load_config() -> dict:
    try:
        return json.loads(CONFIG.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}
    except ValueError:
        log.warning("data/config.json tidak valid, diabaikan")
        return {}


def save_config(cfg: dict) -> None:
    DATA.mkdir(exist_ok=True)
    CONFIG.write_text(json.dumps(cfg, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


# ---------- jaringan ----------

_CGNAT = ipaddress.ip_network("100.64.0.0/10")  # Tailscale & sejenisnya


def local_ipv4s() -> list[str]:
    ips: set[str] = set()
    try:
        for info in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
            ips.add(info[4][0])
    except OSError:
        pass
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("192.0.2.1", 9))  # tidak mengirim paket; hanya memilih antarmuka utama
            ips.add(s.getsockname()[0])
    except OSError:
        pass
    return sorted(ip for ip in ips if not ip.startswith(("127.", "169.254.")))


def lan_subnets(known_host: str | None) -> list[ipaddress.IPv4Network]:
    nets: list[ipaddress.IPv4Network] = []
    for ip in ([known_host] if known_host else []) + local_ipv4s():
        addr = ipaddress.ip_address(ip)
        if not addr.is_private or addr in _CGNAT:
            continue
        net = ipaddress.ip_network(f"{ip}/24", strict=False)
        if net not in nets:
            nets.append(net)
    return nets[:3]


async def scan_port(nets: list[ipaddress.IPv4Network], port: int = PAIR_PORT) -> list[str]:
    sem = asyncio.Semaphore(64)

    async def probe(ip: str) -> str | None:
        async with sem:
            try:
                _, writer = await asyncio.wait_for(asyncio.open_connection(ip, port), 0.8)
            except (OSError, asyncio.TimeoutError):
                return None
            writer.close()
            return ip

    hosts = [str(h) for net in nets for h in net.hosts()]
    return [ip for ip in await asyncio.gather(*map(probe, hosts)) if ip]


# ---------- koneksi TV ----------

class TV:
    def __init__(self) -> None:
        self.cfg = load_config()
        self.apps: list[dict] = self.cfg.get("apps") or DEFAULT_APPS
        self.remote: AndroidTVRemote | None = None
        self.clients: set[web.WebSocketResponse] = set()
        self.state: dict = {
            "status": "starting",
            "name": self.cfg.get("name"),
            "host": self.cfg.get("host"),
            "model": None,
            "on": None,
            "app": None,
            "volume": None,
            "versi": VERSI,
            "baru": None,  # versi lebih baru yang tersedia, diisi cek_versi
        }
        self._lock = asyncio.Lock()
        self._since = time.monotonic()
        self._fails = 0
        self._task: asyncio.Task | None = None

    # --- status & siaran ke browser ---

    def snapshot(self) -> dict:
        return {"type": "state", **self.state, "apps": [{"id": a["id"], "name": a["name"]} for a in self.apps]}

    def update(self, **changes) -> None:
        status = changes.get("status")
        if status and status != self.state["status"]:
            self._since = time.monotonic()
            log.info("status: %s", status)
        self.state.update(changes)
        self.broadcast(self.snapshot())

    def broadcast(self, msg: dict) -> None:
        for ws in list(self.clients):
            if ws.closed:
                self.clients.discard(ws)
            else:
                asyncio.create_task(_safe_send(ws, msg))

    # --- siklus hidup ---

    async def start(self) -> None:
        self._task = asyncio.create_task(self._supervise())

    async def stop(self) -> None:
        if self._task:
            self._task.cancel()
        if self.remote:
            self.remote.disconnect()

    def _make_remote(self, host: str) -> AndroidTVRemote:
        r = AndroidTVRemote(CLIENT_NAME, str(CERT), str(KEY), host)
        r.add_is_on_updated_callback(lambda on: self.update(on=on))
        r.add_current_app_updated_callback(lambda app: self.update(app=app or None))
        r.add_volume_info_updated_callback(lambda v: self.update(volume=dict(v)))
        r.add_is_available_updated_callback(
            lambda ok: self.update(status="connected" if ok else "reconnecting")
        )
        return r

    async def _ensure_remote(self) -> bool:
        if self.remote:
            return True
        if not self.state["host"] and not await self.relocate():
            return False
        self.remote = self._make_remote(self.state["host"])
        if await self.remote.async_generate_cert_if_missing():
            log.info("sertifikat klien baru dibuat di %s", DATA)
        return True

    async def _supervise(self) -> None:
        while True:
            try:
                status = self.state["status"]
                if status in ("starting", "offline"):
                    await self.connect()
                elif status == "reconnecting" and time.monotonic() - self._since > RELOCATE_AFTER_S:
                    self._since = time.monotonic()
                    await self.relocate()  # mungkin IP TV berubah; pustaka memakai host baru saat mencoba lagi
            except asyncio.CancelledError:
                raise
            except Exception:
                log.exception("kesalahan tak terduga")
            await asyncio.sleep(10 if self.state["status"] == "offline" else 3)

    async def connect(self) -> None:
        async with self._lock:
            if not await self._ensure_remote():
                self.update(status="offline")
                return
            self.update(status="connecting")
            try:
                await self.remote.async_connect()
            except InvalidAuth:
                self.update(status="unpaired")
                return
            except (CannotConnect, ConnectionClosed) as exc:
                log.info("TV tidak terjangkau di %s (%s)", self.remote.host, exc)
                self._fails += 1
                if self._fails % 3 == 0:
                    await self.relocate()
                self.update(status="offline")
                return
            self._fails = 0
            r = self.remote
            info = r.device_info or {}
            model = f"{info.get('manufacturer', '')} {info.get('model', '')}".strip() or None
            self.update(
                status="connected",
                model=model,
                on=r.is_on,
                app=r.current_app or None,
                volume=dict(r.volume_info) if r.volume_info else None,
            )
            r.keep_reconnecting(lambda: self.update(status="unpaired"))

    async def relocate(self) -> bool:
        """Cari TV di LAN (port 6467). Bila MAC TV sudah dikenal, hanya TV itu yang diterima."""
        nets = lan_subnets(self.state["host"])
        if not nets:
            return False
        log.info("mencari TV di %s ...", ", ".join(map(str, nets)))
        want = (self.cfg.get("mac") or "").upper()
        for ip in await scan_port(nets):
            probe = AndroidTVRemote(CLIENT_NAME, str(CERT), str(KEY), ip)
            try:
                await probe.async_generate_cert_if_missing()
                name, mac = await asyncio.wait_for(probe.async_get_name_and_mac(), 5)
            except Exception:
                continue
            if want and mac.upper() != want:
                continue
            if ip == self.state["host"] and want:
                return False
            log.info("TV ditemukan: %s (%s) di %s", name, mac, ip)
            self.cfg.update(host=ip, mac=mac, name=name)
            save_config(self.cfg)
            if self.remote:
                self.remote.host = ip
            self.update(host=ip, name=name)
            return True
        log.info("TV tidak ditemukan")
        return False

    # --- perintah dari browser ---

    async def handle(self, data: dict) -> dict | None:
        if "key" in data:
            key = str(data["key"]).upper().removeprefix("KEYCODE_")
            if key not in KEYS:
                return dua("Tombolnya nggak dikenal.", "Unknown button.")
            direction = data.get("dir", "SHORT")
            if direction not in ("SHORT", "START_LONG", "END_LONG"):
                direction = "SHORT"
            return self._do(lambda r: r.send_key_command(f"KEYCODE_{key}", direction))
        if "app" in data:
            app = next((a for a in self.apps if a["id"] == data["app"]), None)
            if not app:
                return dua("Aplikasinya nggak dikenal.", "Unknown app.")
            return self._do(lambda r: r.send_launch_app_command(app["link"]))
        if "text" in data:
            text = str(data["text"])[:300]
            return self._do(lambda r: r.send_text(text)) if text else None
        cmd = data.get("cmd")
        if cmd == "pair_start":
            return await self.pair_start()
        if cmd == "pair_finish":
            return await self.pair_finish(str(data.get("pin", "")))
        if cmd == "pair_cancel":
            if self.state["status"] == "pairing" and self.remote:
                self.remote.disconnect()
                self.update(status="starting")
            return None
        return dua("Perintahnya nggak dikenal.", "Unknown command.")

    def _do(self, fn) -> dict | None:
        if self.state["status"] != "connected" or not self.remote:
            return dua("TV belum nyambung.", "The TV isn't connected yet.")
        try:
            fn(self.remote)
        except ConnectionClosed:
            return dua("Koneksi ke TV putus. Lagi nyambung ulang.", "Lost the connection to the TV. Reconnecting.")
        except ValueError as exc:
            return dua(f"Perintahnya ditolak: {exc}", f"Command rejected: {exc}")
        return None

    async def pair_start(self) -> dict | None:
        async with self._lock:
            if not await self._ensure_remote():
                return dua("TV nggak ketemu. Cek TV dan PC ada di Wi-Fi yang sama.",
                           "Can't find the TV. Check that the TV and PC are on the same Wi-Fi.")
            try:
                await self.remote.async_start_pairing()
            except (CannotConnect, ConnectionClosed):
                self.update(status="offline")
                return dua("TV nggak bisa dihubungi. Cek TV sudah nyala.", "Can't reach the TV. Check that it's on.")
            self.update(status="pairing")
            return None

    async def pair_finish(self, pin: str) -> dict | None:
        pin = re.sub(r"[^0-9A-Fa-f]", "", pin).upper()
        if len(pin) != 6:
            return dua("PIN-nya 6 karakter: angka 0-9 dan huruf A-F.", "The PIN is 6 characters: digits 0-9 and letters A-F.")
        if self.state["status"] != "pairing" or not self.remote:
            return dua("Minta PIN dulu.", "Request a PIN first.")
        try:
            await self.remote.async_finish_pairing(pin)
        except InvalidAuth:
            self.update(status="unpaired")
            return dua("PIN-nya salah. Minta PIN baru ya.", "Wrong PIN. Request a new one.")
        except ConnectionClosed:
            self.update(status="unpaired")
            return dua("Kotak PIN di TV sudah tertutup. Minta PIN baru ya.",
                       "The PIN box on the TV has closed. Request a new one.")
        log.info("pairing berhasil")
        try:
            name, mac = await self.remote.async_get_name_and_mac()
            self.cfg.update(host=self.remote.host, mac=mac, name=name)
            save_config(self.cfg)
            self.update(name=name)
        except Exception:
            pass
        self.broadcast({"type": "info", **dua("Sudah nyambung ke TV.", "Connected to the TV.")})
        await self.connect()
        return None


async def _safe_send(ws: web.WebSocketResponse, msg: dict) -> None:
    try:
        await ws.send_json(msg)
    except (ConnectionError, RuntimeError):
        pass


# ---------- ikon aplikasi (PNG dibuat tanpa pustaka gambar) ----------

@functools.lru_cache(maxsize=4)
def icon_png(size: int) -> bytes:
    bg, ring, dot = (0x11, 0x13, 0x18), (0x2C, 0x31, 0x3C), (0x3E, 0xA6, 0xFF)
    c = (size - 1) / 2
    r_out, r_in, r_dot = size * 0.34, size * 0.22, size * 0.12

    def mix(a, b, t):
        return bytes(round(x + (y - x) * t) for x, y in zip(a, b))

    raw = bytearray()
    for y in range(size):
        raw.append(0)
        for x in range(size):
            d = math.hypot(x - c, y - c)
            px = mix(bg, ring, max(0.0, min(1.0, r_out - d + 0.5, d - r_in + 0.5)))
            raw += mix(px, dot, max(0.0, min(1.0, r_dot - d + 0.5)))

    def chunk(tag: bytes, body: bytes) -> bytes:
        return struct.pack(">I", len(body)) + tag + body + struct.pack(">I", zlib.crc32(tag + body) & 0xFFFFFFFF)

    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack(">IIBBBBB", size, size, 8, 2, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
        + chunk(b"IEND", b"")
    )


# ---------- hitungan pemakaian ----------
# Tanpa identitas: pasang dan tetap sekali seumur pemasangan, aktif per hari, bulan per bulan.
# Penandanya hanya disimpan di data/statistik.json.

def perlu_dikirim(tanda: dict, hari_ini: date) -> list[str]:
    hasil = []
    if not tanda.get("mulai"):
        hasil.append("pasang")
    if tanda.get("aktif") != hari_ini.isoformat():
        hasil.append("aktif")
    if tanda.get("bulan") != hari_ini.isoformat()[:7]:
        hasil.append("bulan")
    if tanda.get("mulai") and not tanda.get("tetap") and (hari_ini - date.fromisoformat(tanda["mulai"])).days >= 7:
        hasil.append("tetap")
    return hasil


async def catat_pakai() -> None:
    try:
        try:
            tanda = json.loads(STATISTIK.read_text(encoding="utf-8"))
        except (FileNotFoundError, ValueError):
            tanda = {}
        hari_ini = date.today()
        jenis_perlu = perlu_dikirim(tanda, hari_ini)
        if not jenis_perlu:
            return
        baru = {
            "pasang": ("mulai", hari_ini.isoformat()),
            "aktif": ("aktif", hari_ini.isoformat()),
            "bulan": ("bulan", hari_ini.isoformat()[:7]),
            "tetap": ("tetap", True),
        }
        async with ClientSession(timeout=ClientTimeout(total=10)) as sesi:
            for jenis in jenis_perlu:
                isi = {"event": f"{jenis}_remote_tv", "brand": platform.system().lower(),
                       "android": "", "appVersion": VERSI}
                async with sesi.post(ALAMAT_STATISTIK, data=json.dumps(isi),
                                     headers={"Content-Type": "text/plain"}) as jawab:
                    if 200 <= jawab.status < 300:
                        kunci, nilai = baru[jenis]
                        tanda[kunci] = nilai
                        DATA.mkdir(exist_ok=True)
                        STATISTIK.write_text(json.dumps(tanda), encoding="utf-8")
    except Exception as exc:  # gagal mengirim tidak boleh mengganggu remote
        log.debug("statistik belum terkirim: %s", exc)


_tugas_statistik: asyncio.Task | None = None


def catat_di_latar() -> None:
    """Satu pengiriman pada satu waktu, supaya dua HP yang tersambung bersamaan tidak mengirim dobel."""
    global _tugas_statistik
    if _tugas_statistik is None or _tugas_statistik.done():
        _tugas_statistik = asyncio.create_task(catat_pakai())


# ---------- kabar versi baru ----------

def versi_baru(isi) -> str | None:
    """Versi Remote TV di versi.json bila lebih tinggi dari yang terpasang."""
    v = isi.get("remote_tv") if isinstance(isi, dict) else None
    if not isinstance(v, str) or not re.fullmatch(r"[0-9]{1,6}(\.[0-9]{1,6}){0,3}", v):
        return None
    angka = lambda s: [int(x) for x in s.split(".")]
    return v if angka(v) > angka(VERSI) else None


async def cek_versi(tv: TV) -> None:
    try:
        async with ClientSession(timeout=ClientTimeout(total=8)) as sesi:
            async with sesi.get(ALAMAT_VERSI) as jawab:
                if jawab.status != 200:
                    return
                isi = await jawab.json(content_type=None)
        tv.update(baru=versi_baru(isi))
    except Exception as exc:  # tanpa internet atau isi rusak: diam
        log.debug("versi belum bisa dicek: %s", exc)


_tgl_cek_versi: date | None = None
_tugas_versi: asyncio.Task | None = None


def cek_versi_di_latar(tv: TV) -> None:
    """Paling banyak sekali per hari; hasilnya disimpan di memori."""
    global _tgl_cek_versi, _tugas_versi
    if _tgl_cek_versi != date.today():
        _tgl_cek_versi = date.today()
        _tugas_versi = asyncio.create_task(cek_versi(tv))


# ---------- web ----------

TV_KEY = web.AppKey("tv", TV)
ICON_SIZES = {180, 192, 512}


async def index(_: web.Request) -> web.StreamResponse:
    return web.FileResponse(STATIC / "index.html", headers={"Cache-Control": "no-cache"})


async def icon(request: web.Request) -> web.Response:
    size = int(request.match_info["size"])
    if size not in ICON_SIZES:
        raise web.HTTPNotFound()
    return web.Response(body=icon_png(size), content_type="image/png",
                        headers={"Cache-Control": "max-age=86400"})


async def manifest(_: web.Request) -> web.Response:
    body = {
        "name": "Remote TV",
        "short_name": "Remote TV",
        "start_url": "/",
        "display": "standalone",
        "background_color": "#111318",
        "theme_color": "#111318",
        "icons": [{"src": f"/icon-{s}.png", "sizes": f"{s}x{s}", "type": "image/png"} for s in (192, 512)],
    }
    return web.json_response(body, content_type="application/manifest+json")


async def ws_handler(request: web.Request) -> web.StreamResponse:
    origin = request.headers.get("Origin")
    if origin and urlparse(origin).netloc != request.host:
        raise web.HTTPForbidden(text="origin tidak diizinkan")  # cegah situs lain mengendalikan TV
    tv = request.app[TV_KEY]
    ws = web.WebSocketResponse(heartbeat=25)
    await ws.prepare(request)
    tv.clients.add(ws)
    catat_di_latar()
    cek_versi_di_latar(tv)
    await ws.send_json(tv.snapshot())
    try:
        async for msg in ws:
            if msg.type != WSMsgType.TEXT:
                continue
            try:
                data = json.loads(msg.data)
            except ValueError:
                continue
            if not isinstance(data, dict):
                continue
            error = await tv.handle(data)
            if error:
                await ws.send_json({"type": "error", **error})
    finally:
        tv.clients.discard(ws)
    return ws


def build_app() -> web.Application:
    tv = TV()
    app = web.Application()
    app[TV_KEY] = tv
    app.router.add_get("/", index)
    app.router.add_get("/ws", ws_handler)
    app.router.add_get(r"/icon-{size:\d+}.png", icon)
    app.router.add_get("/manifest.webmanifest", manifest)

    async def on_startup(_: web.Application) -> None:
        await tv.start()

    async def on_cleanup(_: web.Application) -> None:
        await tv.stop()

    app.on_startup.append(on_startup)
    app.on_cleanup.append(on_cleanup)
    return app


def main() -> None:
    port = int(load_config().get("port", DEFAULT_PORT))
    app = build_app()
    print(t("\n  Remote TV sudah jalan. Buka salah satu alamat ini di HP/iPad:",
            "\n  Remote TV is running. Open one of these addresses on your phone or iPad:"))
    for ip in local_ipv4s():
        note = t("  (lewat Tailscale)", "  (via Tailscale)") if ipaddress.ip_address(ip) in _CGNAT else ""
        print(f"    http://{ip}:{port}{note}")
    print(t("  Mau berhenti? Tutup aja jendela ini (atau Ctrl+C).\n",
            "  To stop, close this window (or press Ctrl+C).\n"), flush=True)
    web.run_app(app, host="0.0.0.0", port=port, print=None, access_log=None)


if __name__ == "__main__":
    main()
