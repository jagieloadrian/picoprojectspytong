import json
import socket

from modules.config import getISO8601Time, loadConfig

TIMEOUT_S = 10
DEFAULT_PORT = 4222
SUBJECT = 'stats.ingest.oled-with-temp'
INBOX = '_INBOX_oled_with_temp.ack'


def publish(payload, config):
    host, _, port = config['natsHost'].partition(':')
    body = json.dumps(payload).encode()
    headers = ('NATS/1.0\r\nAuthorization: Bearer %s\r\n\r\n' % config['sourceToken']).encode()
    login = json.dumps({'verbose': False, 'pedantic': False, 'headers': True, 'lang': 'micropython', 'version': '1',
                         'name': config['deviceId'], 'user': config['natsUser'], 'pass': config['natsPassword']})
    s = socket.socket()
    try:
        s.settimeout(TIMEOUT_S)
        s.connect(socket.getaddrinfo(host, int(port or DEFAULT_PORT))[0][-1])
        readLine(s)
        s.sendall(('CONNECT %s\r\nSUB %s 1\r\nHPUB %s %s %d %d\r\n' % (
            login, INBOX, SUBJECT, INBOX, len(headers), len(headers) + len(body))).encode() + headers + body + b'\r\n')
        return readAck(s)
    finally:
        s.close()


def readLine(s):
    line = b''
    while not line.endswith(b'\r\n'):
        part = s.recv(1)
        if not part:
            raise OSError('queue closed the connection')
        line += part
    return line.decode().strip()


def readAck(s):
    while True:
        line = readLine(s)
        if line.startswith('-ERR'):
            raise OSError(line)
        if line == 'PING':
            s.sendall(b'PONG\r\n')
        if line.startswith(('MSG', 'HMSG')):
            if line.startswith('HMSG'):
                raise OSError('queue has no stream for ' + SUBJECT)
            ack = json.loads(readLine(s))
            if 'error' in ack:
                raise OSError(ack['error'])
            return ack['seq']


def sendStats(aht):
    config = loadConfig()
    if config is None:
        return
    try:
        payload = getPayload(aht, config['deviceId'])
        print(payload)
        print("Queued as", publish(payload, config))
    except Exception as e:
        print("Not queued:", e)


def getPayload(aht, deviceId):
    return {
        "timestamp": getISO8601Time(),
        "temperature": round(aht.temperature, 2),
        "humidity": round(aht.relative_humidity, 2),
        "status": "up",
        "deviceId": deviceId
    }
