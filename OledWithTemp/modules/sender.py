import socket

import ujson

from modules.config import getISO8601Time, loadEnvVariablesForSender

TIMEOUT_S = 10
MAX_ANSWER = 1024


def sendPayload(payload, config, source):
    host, _, port = config['hostServer'].split('://')[-1].rstrip('/').partition(':')
    body = ujson.dumps(payload).encode()
    head = ('POST /api/v2/ingest/%s HTTP/1.1\r\nHost: %s\r\nAuthorization: Bearer %s\r\n'
            'Content-Type: application/json\r\nContent-Length: %d\r\nConnection: close\r\n\r\n'
            % (source, host, config['sourceToken'], len(body)))
    s = None
    try:
        address = socket.getaddrinfo(host, int(port or 80))[0][-1]
        s = socket.socket()
        s.settimeout(TIMEOUT_S)
        s.connect(address)
        s.sendall(head.encode() + body)
        answer = b''
        while len(answer) < MAX_ANSWER:
            part = s.recv(256)
            if not part:
                break
            answer += part
        head, _, text = answer.decode().partition('\r\n\r\n')
        print(head.split('\r\n')[0], text)
    except Exception as e:
        print(f"Fetched exception: {e}")
    finally:
        if s:
            s.close()


def sendStats(aht):
    config = loadEnvVariablesForSender()
    sendPayload(getPayload(aht, config['deviceId']), config, 'temperature')


def getPayload(aht,deviceId):
    return {
        "timestamp": getISO8601Time(),
        "temperature": round(aht.temperature, 2),
        "humidity": round(aht.relative_humidity, 2),
        "status": "up",
        "deviceId": deviceId
    }
