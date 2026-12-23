import asyncio
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from anyio import create_tcp_listener
from anyio.abc import SocketAttribute

ENCRYPTION_REQUEST_LENGTH = 8
DECLINE_ENCRYPTION = b"N"
AUTHENTICATION_OK = b"R\x00\x00\x00\x08\x00\x00\x00\x00"
BACKEND_KEY_DATA = b"K\x00\x00\x00\x0c\x00\x00\x00\x01\x00\x00\x00\x01"
READY_FOR_QUERY = b"Z\x00\x00\x00\x05I"


@asynccontextmanager
async def postgres_that_never_accepts() -> AsyncGenerator[int]:
    async with await create_tcp_listener(local_host="127.0.0.1") as listener:
        yield listener.extra(SocketAttribute.local_port)


@asynccontextmanager
async def postgres_that_freezes_after_connecting() -> AsyncGenerator[int]:
    released = asyncio.Event()

    async def handle(reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        try:
            while int.from_bytes(await reader.readexactly(4)) == ENCRYPTION_REQUEST_LENGTH:
                await reader.readexactly(4)
                writer.write(DECLINE_ENCRYPTION)
            writer.write(AUTHENTICATION_OK + BACKEND_KEY_DATA + READY_FOR_QUERY)
            await released.wait()
        except asyncio.IncompleteReadError:
            pass
        finally:
            writer.close()

    async with await create_tcp_listener(local_host="127.0.0.1") as listener:
        port = listener.extra(SocketAttribute.local_port)
    server = await asyncio.start_server(handle, "127.0.0.1", port)
    try:
        yield port
    finally:
        released.set()
        server.close()
        await server.wait_closed()
