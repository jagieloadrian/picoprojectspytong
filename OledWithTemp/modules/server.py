import asyncio
import json

from modules.sender import getPayload


def respond(requestLine, getStats):
    method, _, rest = requestLine.partition(b' ')
    path = rest.split(b' ')[0].split(b'?')[0]
    status, contentType, body = '404 Not Found', 'text/plain', 'Not Found'
    if method == b'GET' and path == b'/stats':
        status, contentType, body = '200 OK', 'application/json', json.dumps(getStats())
    elif method == b'GET' and path == b'/health':
        status, body = '200 OK', 'OK'
    elif method == b'GET' and path == b'/':
        status, body = '200 OK', 'OledWithTemp is running. Use /stats or /health'
    return 'HTTP/1.0 %s\r\nContent-Type: %s\r\n\r\n%s' % (status, contentType, body)


async def runServer(aht, deviceId):
    async def serveClient(reader, writer):
        try:
            requestLine = await reader.readline()
            while await reader.readline() not in (b'\r\n', b''):
                pass
            print("Request line:", requestLine)
            writer.write(respond(requestLine, lambda: getPayload(aht, deviceId)).encode())
            await writer.drain()
        except OSError as e:
            print("Client error:", e)
        finally:
            writer.close()
            await writer.wait_closed()

    server = await asyncio.start_server(serveClient, "0.0.0.0", 80)
    print("Server HTTP running on port 80")
    await server.wait_closed()
