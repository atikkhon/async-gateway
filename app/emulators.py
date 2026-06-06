import asyncio
import random
import socket

from aiohttp import web


def get_free_port():
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    return port


class ApiEmulator:
    def __init__(self, scenario):
        self.scenario = scenario
        self.port = get_free_port()
        self.runner = None

    async def start(self):
        app = web.Application()
        app.router.add_get("/api1", self.handle_api1)
        app.router.add_get("/api2", self.handle_api2)
        app.router.add_get("/api3", self.handle_api3)

        self.runner = web.AppRunner(app)
        await self.runner.setup()
        site = web.TCPSite(self.runner, "127.0.0.1", self.port)
        await site.start()

        return [
            f"http://127.0.0.1:{self.port}/api1",
            f"http://127.0.0.1:{self.port}/api2",
            f"http://127.0.0.1:{self.port}/api3",
        ]

    async def stop(self):
        await self.runner.cleanup()

    async def handle_api1(self, request):
        return await self.make_response("api1")

    async def handle_api2(self, request):
        return await self.make_response("api2")

    async def handle_api3(self, request):
        return await self.make_response("api3")

    async def make_response(self, api_name):
        if self.scenario == "A":
            await asyncio.sleep(random.uniform(0.05, 0.18))
            return web.json_response({"api": api_name, "scenario": "A", "message": "fast ok"})

        if self.scenario == "B":
            if api_name == "api2":
                await asyncio.sleep(random.uniform(3, 5))
            else:
                await asyncio.sleep(random.uniform(0.05, 0.18))
            return web.json_response({"api": api_name, "scenario": "B", "message": "slow case"})

        if self.scenario == "C":
            await asyncio.sleep(random.uniform(0.08, 0.5))
            error_chance = 0.0
            if api_name == "api2":
                error_chance = 0.40
            if api_name == "api3":
                error_chance = 0.50

            if random.random() < error_chance:
                status = random.choice([500, 503])
                return web.json_response(
                    {"api": api_name, "scenario": "C", "error": "emulated error"},
                    status=status,
                )

            return web.json_response({"api": api_name, "scenario": "C", "message": "unstable ok"})

        await asyncio.sleep(0.1)
        return web.json_response({"api": api_name, "message": "default"})
