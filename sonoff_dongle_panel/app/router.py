"""The separate app Remote Router Mirror: unlocked by the donation code, then installed and started here.

Only that app, whose name and repository are written in supervisor.py: no page can choose another one. The code itself
is given only to it, on the network that Home Assistant keeps between its apps.
"""

import asyncio
import logging
import shutil
import socket
import time
from pathlib import Path

import aiohttp
from aiohttp import web

import pages
import router_page
import supervisor

LOG = logging.getLogger("panel")

HOST = supervisor.ROUTER.replace("_", "-")  # its name on the network of the apps
NEEDED_GB = 2.5  # while it is being prepared; afterwards it takes about 0.73
LEFT_GB = 1  # with less than this after a failure, the space is the reason
START_SECONDS = 60
POLL_SECONDS = 2
AFTER = ("start", "failed", "no_answer", "refused")  # errors that may come once it is installed
REGISTRY = "https://ghcr.io"  # where the ready image is, for everybody
IMAGE = "edisonacdc/remote-router-mirror"
OK = {"Cache-Control": "no-store"}


class Router:
    def __init__(self, keeper, reader: supervisor.Reader | None, folder: Path | None,
                 session: aiohttp.ClientSession) -> None:
        self._keeper, self._reader, self._folder, self._session = keeper, reader, folder, session
        self._task: asyncio.Task | None = None
        self._phase = self._error = ""  # installing or starting; why the last time failed
        self._began = 0.0
        self._last = "unknown"  # for the button of the list, that must not wait

    def routes(self, app: web.Application) -> None:
        app.router.add_get("/router", self.handle_page)
        app.router.add_post("/router/{what:install|start}", self.handle_go)
        app.router.add_get("/unlock", self.handle_unlock)

    @property
    def unlocked(self) -> bool:
        return self._keeper.has("router")

    # ------------------------------------------------------------------------- state

    async def _look(self) -> str:
        """missing, stopped, ready or unknown."""
        try:
            if not self._reader:
                return "unknown"
            app = next((a for a in await self._reader.apps() if a["slug"] == supervisor.ROUTER), None)
        except (supervisor.Refused, supervisor.Unavailable):
            return "unknown"
        self._last = "missing" if not app else "ready" if app["state"] == "started" else "stopped"
        return self._last

    async def state(self, seconds: float = 10) -> dict:
        """What the box under the dongles shows: locked, missing, installing, starting, stopped,
        ready or unknown; why the last time failed; for how long it has been working."""
        if not self.unlocked:
            return {"state": "locked", "error": "", "seconds": 0}
        if self._phase:
            state = self._phase
        else:
            try:
                state = await asyncio.wait_for(self._look(), seconds)
            except TimeoutError:
                state = self._last
            if self._phase:  # it began meanwhile
                state = self._phase
        # Settled by itself, or by hand: the old error is no longer true.
        if state == "ready" or (state == "stopped" and self._error not in ("", *AFTER)):
            self._error = ""
        return {"state": state, "error": self._error,
                "seconds": int(time.monotonic() - self._began) if self._phase else 0}

    # ----------------------------------------------------------------------- install

    def begin(self, install: bool) -> None:
        """install: an administrator has read the warning. Without it, it is only started."""
        if self._task and not self._task.done():
            return  # once at a time
        self._error, self._phase = "", "installing" if install else "starting"
        self._began = time.monotonic()
        self._task = asyncio.create_task(self._work(install))

    async def _work(self, install: bool) -> None:
        try:
            self._error = await self._go(install)
        except supervisor.Refused:
            self._error = "refused"
        except supervisor.Unavailable:
            self._error = "no_answer"
        except Exception as err:  # the page must always know how it ended
            LOG.error("Remote Router Mirror: %s", type(err).__name__)
            self._error = "failed"
        finally:
            self._phase = ""
        LOG.info("Remote Router Mirror: %s", self._error or "installed and started")

    async def _go(self, install: bool) -> str:
        state = await self._look()
        if state == "unknown":
            return "no_answer"
        if state == "missing":
            if not install:
                return "gone"
            if self._free() < NEEDED_GB:
                return "space"
            if why := await self._reader.act("repository"):
                return why
            try:
                why = await self._reader.act("install")
            except supervisor.Unavailable:
                why = "no_answer"
            # Somebody else may have installed it meanwhile, or only the answer was lost.
            if why and await self._look() == "missing":
                return await self._reason() if why == "failed" else why
        self._phase = "starting"
        if await self._look() != "ready" and (why := await self._reader.act("start")):
            return why if why != "failed" else "start"
        end = time.monotonic() + START_SECONDS
        while await self._look() != "ready":
            if time.monotonic() > end:
                return "start"
            await asyncio.sleep(POLL_SECONDS)
        return ""

    async def _reason(self) -> str:
        """The Supervisor only says "unknown error" if it cannot download the image. Without sending
        anything, ask as it does: is there space, does the registry answer, does it give the image?"""
        if self._free() < LEFT_GB:
            return "space"
        limit = aiohttp.ClientTimeout(total=15)
        try:
            async with self._session.get(f"{REGISTRY}/token?scope=repository:{IMAGE}:pull", timeout=limit) as answer:
                token = (await answer.json(content_type=None)).get("token") if answer.status == 200 else None
            if token:
                async with self._session.get(f"{REGISTRY}/v2/{IMAGE}/tags/list", timeout=limit,
                                             headers={"Authorization": f"Bearer {token}"}) as answer:
                    if answer.status == 200:
                        return "failed"
        except (aiohttp.ClientError, OSError, TimeoutError):
            return "network"
        except (ValueError, AttributeError):
            pass
        return "image"

    def _free(self) -> float:
        """GB available where Home Assistant keeps the apps: our own folder is on the same disk."""
        try:
            return shutil.disk_usage(self._folder).free / 1e9
        except (OSError, TypeError):
            return float("inf")  # the Supervisor checks it too

    async def close(self) -> None:
        if self._task:
            self._task.cancel()
            await asyncio.wait([self._task])

    # ------------------------------------------------------------------------- pages

    @staticmethod
    def is_admin(request: web.Request) -> bool:
        """Stricter than the console: without the groups, nobody enters."""
        return "system-admin" in request.headers.get("X-Remote-User-Groups", "").split(",")

    def _admins_only(self, request: web.Request, writes: bool = False) -> None:
        if not self.is_admin(request):
            raise web.HTTPForbidden
        site = request.headers.get("Sec-Fetch-Site", "same-origin")
        if writes and (request.headers.get("X-Panel-Router") != "1" or site != "same-origin"):
            raise web.HTTPForbidden  # another site: it cannot add this header

    async def handle_page(self, request: web.Request) -> web.Response:
        """What the app does, for who has not unlocked it yet."""
        self._admins_only(request)
        base = request.headers["X-Ingress-Path"]
        if self.unlocked:
            raise web.HTTPFound(f"{base}/")
        lang = pages.language(request.headers.get("Accept-Language", ""))
        return web.Response(text=router_page.page(lang, base, self._keeper.key is not None), content_type="text/html", headers={
            **OK, "Referrer-Policy": "no-referrer", "X-Content-Type-Options": "nosniff"})

    async def handle_go(self, request: web.Request) -> web.Response:
        """No parameter: there is only one app that can be installed or started."""
        self._admins_only(request, writes=True)
        if not self.unlocked:
            raise web.HTTPForbidden
        self.begin(request.match_info["what"] == "install")
        return web.json_response(await self.state(), headers=OK)

    async def handle_unlock(self, request: web.Request) -> web.Response:
        """The code, only for Remote Router Mirror: nginx tells who asks."""
        peer = request.headers.get("X-Panel-Peer", "")
        try:
            found = await asyncio.get_running_loop().getaddrinfo(HOST, None, family=socket.AF_INET)
        except OSError:
            found = []
        if not peer or peer not in {f[4][0] for f in found}:
            raise web.HTTPForbidden
        key = self._keeper.kept if self.unlocked else ""
        return web.json_response({"instance": self._keeper.code, "key": key}, headers=OK)
