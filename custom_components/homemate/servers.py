"""Read-only server and download statistics. Never expose the upstream session."""
import asyncio
import json

import aiohttp

SERVERS = ("proxmox", "portainer", "bazarr", "jellyfin", "qbittorrent", "transmission", "deluge", "unraid", "truenas", "truenas_rest", "sabnzbd")


def rates(down, up):
    return f"↓ {down / 1048576:.2f} MiB/s · ↑ {up / 1048576:.2f} MiB/s"


def pools(rows):
    if not rows:
        return "Ingen lagerpuljer"
    online = sum(row["status"] == "ONLINE" for row in rows)
    free = sum(int(row.get("free") or 0) for row in rows)
    return f"{online}/{len(rows)} puljer online" + (f" · {free / 1073741824:.1f} GiB fri" if free else "")


async def truenas(session, url, key):
    # JSON-RPC is used by current TrueNAS releases. Authenticate only after
    # verifying that the websocket handshake stayed on the configured host.
    async with session.ws_connect(url + "/api/current", max_msg_size=4000000) as socket:
        if socket._response.history:
            raise ValueError("redirect")

        async def rpc(index, method, params):
            await socket.send_json({"jsonrpc": "2.0", "id": index, "method": method, "params": params})
            while True:
                answer = await socket.receive_json()
                if answer.get("id") == index:
                    return answer["result"]

        if await rpc(1, "auth.login_with_api_key", [key]) is not True:
            raise PermissionError
        return pools(await rpc(2, "pool.query", []))


async def read(session, name, url, user, key):
    async def call(path, **args):
        method = "POST" if "data" in args or "json" in args else "GET"
        async with session.request(method, url + path, allow_redirects=False, **args) as response:
            if response.status == 409 and name == "transmission":
                return None, response.headers["X-Transmission-Session-Id"]
            if response.status in (401, 403):
                raise PermissionError
            if response.status != 200:
                raise ValueError
            body = bytearray()
            async for chunk in response.content.iter_chunked(65536):
                body.extend(chunk)
                if len(body) > 4000000:
                    raise ValueError
            cookie = {k: v.value for k, v in response.cookies.items()}
            if path == "/api/v2/auth/login":
                if body.strip() != b"Ok." or not cookie:
                    raise PermissionError
                return None, cookie
            return json.loads(body), cookie

    if name == "proxmox":
        rows, _ = await call("/api2/json/cluster/resources",
                             headers={"Authorization": "PVEAPIToken=" + key})
        nodes = [r for r in rows["data"] if r["type"] == "node"]
        guests = [r for r in rows["data"] if r["type"] in ("qemu", "lxc")]
        return (f"{sum(n['status']=='online' for n in nodes)}/{len(nodes)} noder online · "
                f"{sum(g['status']=='running' for g in guests)}/{len(guests)} VM/LXC kører")
    if name == "portainer":
        rows, _ = await call("/api/endpoints", headers={"X-API-Key": key})
        snapshots = [r["Snapshots"][0] for r in rows if r.get("Snapshots")]
        count = sum(int(s.get("RunningContainerCount", 0)) for s in snapshots)
        return f"{sum(r['Status']==1 for r in rows)}/{len(rows)} miljøer online" + (
            f" · {count} containere kører" if snapshots else "")
    if name == "bazarr":
        missing = []
        for kind in ("movies", "episodes"):
            data, _ = await call(f"/api/{kind}/wanted", params={"length": 1},
                                 headers={"X-API-KEY": key})
            missing.append(int(data["total"]))
        return f"{missing[0]} film og {missing[1]} afsnit mangler undertekster"
    if name == "truenas":
        return await truenas(session, url, key)
    if name == "truenas_rest":
        data, _ = await call("/api/v2.0/pool", headers={"Authorization": "Bearer " + key})
        return pools(data)
    if name == "unraid":
        data, _ = await call("/graphql", headers={"x-api-key": key},
                             json={"query": "{ array { state capacity { kilobytes { free total } } } }"})
        array = data["data"]["array"]
        size = array["capacity"]["kilobytes"]
        return f"{array['state']} · {int(size['free']) / 1048576:.1f} af {int(size['total']) / 1048576:.1f} GiB fri"
    if name == "jellyfin":
        headers = {"X-Emby-Token": key}
        data, _ = await call("/Sessions", headers=headers)
        current = [s for s in data if s.get("NowPlayingItem") and not (s.get("PlayState") or {}).get("IsPaused")]
        return f"{len(current)} aktive afspilninger · {len(data)} sessioner"
    if name == "qbittorrent":
        _, cookies = await call("/api/v2/auth/login", data={"username": user, "password": key},
                                headers={"Referer": url + "/"})
        info, _ = await call("/api/v2/transfer/info", cookies=cookies)
        queue, _ = await call("/api/v2/torrents/info", params={"filter": "downloading"}, cookies=cookies)
        return f"{len(queue)} i downloadkøen · " + rates(info["dl_info_speed"], info["up_info_speed"])
    if name == "transmission":
        auth = aiohttp.BasicAuth(user, key)
        headers = {}
        for _ in range(2):
            data, token = await call("/transmission/rpc", auth=auth, headers=headers,
                                     json={"method": "session-stats"})
            if data is not None:
                break
            headers["X-Transmission-Session-Id"] = token
        stats = data["arguments"]
        return f"{stats['activeTorrentCount']} aktive · " + rates(stats["downloadSpeed"], stats["uploadSpeed"])
    if name == "deluge":
        login, cookies = await call("/json", json={"id": 1, "method": "auth.login", "params": [key]})
        if not login.get("result") or not cookies:
            raise PermissionError
        data, _ = await call("/json", cookies=cookies, json={
            "id": 2, "method": "web.update_ui", "params": [["state"], {}]})
        stats = data["result"]["stats"]
        return f"{len(data['result']['torrents'])} torrents · " + rates(stats["download_rate"], stats["upload_rate"])
    if name == "sabnzbd":
        data, _ = await call("/api", data={"mode": "queue", "output": "json", "apikey": key})
        queue = data["queue"]
        return f"{queue['noofslots']} i kø · {queue['speed']} · {queue['timeleft']} tilbage"
    raise ValueError


async def server_status(name, config):
    try:
        # Keep login cookies and authentication separate between applications.
        async with asyncio.timeout(12), aiohttp.ClientSession(cookie_jar=aiohttp.DummyCookieJar()) as session:
            text = await read(session, name, config["url"], config.get("username", ""), config["key"])
            return True, text
    except PermissionError:
        return False, "Adgang afvist. Kontrollér login."
    except (TimeoutError, aiohttp.ClientError, OSError, TypeError, ValueError, KeyError, AttributeError):
        return False, "Kan ikke hente status. Kontrollér adresse, API-version og adgang."
