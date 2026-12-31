import json
import socket
import time

import network
from machine import reset

from modules.devicetype import AP_TITLE, DEVICE_NAME, IS_ESP32

AP_PASSWORD = "haslo1234"
MAX_REQUEST = 4096


def escapeHtml(text):
    return text.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;').replace('"', '&quot;')


def unquote(text):
    first, *rest = text.replace('+', ' ').encode().split(b'%')
    return (first + b''.join(bytes([int(part[:2].decode(), 16)]) + part[2:] for part in rest)).decode()


def parseForm(body):
    params = {}
    for part in body.decode().split('&'):
        key, _, value = part.partition('=')
        params[key] = unquote(value)
    return params


def scanNetworks():
    wlan = network.WLAN(network.STA_IF)
    wlan.active(True)
    time.sleep(2)
    networks = wlan.scan()
    wlan.active(False)
    time.sleep(0.5)

    seen = set()
    unique_networks = []
    for net in networks:
        ssid = net[0].decode('utf-8').strip()
        if ssid and ssid not in seen:
            seen.add(ssid)
            secured = "🔓" if net[4] == 0 else "🔒"
            unique_networks.append((ssid, secured))

    unique_networks.sort(key=lambda x: x[0].lower())
    return unique_networks


def generateHtml(networks):
    options = '<option value="">-- Choose network --</option>'
    options += '<option value="manual">📝 Enter your network</option>'
    for ssid, icon in networks:
        safe_ssid = escapeHtml(ssid)
        options += f'<option value="{safe_ssid}">{icon} {safe_ssid}</option>'

    return f"""
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="utf-8">
            <title>Epidemic - WiFi Setup</title>
            <meta name="viewport" content="width=device-width, initial-scale=1">
            <style>
                body {{ font-family: Arial, sans-serif; text-align: center; margin: 40px; background: #f4f4f9; }}
                h1 {{ color: #333; }}
                .container {{ max-width: 360px; margin: 0 auto; background: white; padding: 25px; border-radius: 12px; box-shadow: 0 4px 20px rgba(0,0,0,0.1); }}
                select, input[type=text], input[type=password] {{ width: 100%; padding: 12px; margin: 12px 0; border: 1px solid #ccc; border-radius: 6px; box-sizing: border-box; font-size: 16px; }}
                input[type=submit] {{ background: #4CAF50; color: white; padding: 14px; border: none; border-radius: 6px; cursor: pointer; font-size: 18px; margin-top: 20px; }}
                input[type=submit]:hover {{ background: #45a049; }}
                .manual {{ display: none; }}
                small {{ color: #666; }}
            </style>
        </head>
        <body>
            <div class="container">
                <h1>Epidemic</h1>
                <p>Choose WiFI network or enter your own</p>
                <form action="/" method="post">
                    <select name="ssid" onchange="toggleManual(this)">
                        {options}
                    </select>
                    
                    <div id="manual-input" class="manual">
                        <input type="text" name="manual_ssid" placeholder="Network name (SSID)" autocomplete="off">
                    </div>
                    
                    <input type="password" name="password" placeholder="Password WiFi" required>
                    
                    <input type="submit" value="Save and connect">
                </form>
                <p><small>After saving {DEVICE_NAME} will restart.</small></p>
            </div>
            <script>
                function toggleManual(select) {{
                    document.getElementById('manual-input').style.display =
                        select.value === 'manual' ? 'block' : 'none';
                }}
            </script>
        </body>
        </html>"""


def startPortal():
    ap = network.WLAN(network.AP_IF)
    if IS_ESP32:
        sta = network.WLAN(network.STA_IF)
        if sta.active():
            sta.disconnect()
            sta.active(False)
        if ap.active():
            ap.active(False)
        time.sleep(3)
        ap.active(True)
        ap.config(essid=AP_TITLE, password=AP_PASSWORD, channel=6, authmode=network.AUTH_WPA_WPA2_PSK)
        time.sleep(2)
    else:
        ap.active(True)
        ap.config(essid=AP_TITLE, password=AP_PASSWORD)
    print(f"AP started: {AP_TITLE}")

    networks = scanNetworks()
    print(f"Found {len(networks)} networks.")
    runHttpServer(generateHtml(networks))


def readRequest(client):
    request = b""
    while b"\r\n\r\n" not in request and len(request) <= MAX_REQUEST:
        chunk = client.recv(512)
        if not chunk:
            break
        request += chunk
    head, _, body = request.partition(b"\r\n\r\n")
    length = 0
    for line in head.split(b"\r\n"):
        if line.lower().startswith(b"content-length:"):
            length = min(int(line.split(b":")[1].decode().strip()), MAX_REQUEST)
    while len(body) < length:
        chunk = client.recv(512)
        if not chunk:
            break
        body += chunk
    return head, body


def respond(client, status, body):
    client.sendall(f"HTTP/1.0 {status}\r\nContent-Type: text/html; charset=utf-8\r\n\r\n{body}".encode())


def handleClient(client, htmlPage):
    head, body = readRequest(client)
    if not head.startswith(b"POST"):
        respond(client, "200 OK", htmlPage)
        return False

    params = parseForm(body)
    ssid = params.get('ssid', '')
    if ssid == 'manual':
        ssid = params.get('manual_ssid', '').strip()
    if not ssid:
        respond(client, "400 Bad Request", "Missing SSID")
        return False

    saveWifi(ssid, params.get('password', ''))
    respond(client, "200 OK", f"""
        <html><head><meta charset="utf-8"></head>
        <body style="font-family:Arial;text-align:center;padding:50px;">
        <h1>✅ Saved!</h1>
        <p>Connecting to: <b>{escapeHtml(ssid)}</b></p>
        <p>Restarting...</p>
        </body></html>""")
    return True


def runHttpServer(htmlPage):
    s = socket.socket()
    s.bind(socket.getaddrinfo('0.0.0.0', 80)[0][-1])
    s.listen(1)
    print(f"Configuration portal running - connect to {AP_TITLE} and open browser")

    while True:
        client, addr = s.accept()
        print("Client connected from:", addr)
        saved = False
        try:
            client.settimeout(8.0)
            saved = handleClient(client, htmlPage)
        except Exception as e:
            print("Error handling client:", e)
        finally:
            client.close()
        if saved:
            time.sleep(3)
            print("Restarting device...")
            reset()


def saveWifi(ssid, password):
    try:
        with open('env.json') as f:
            config = json.load(f)
    except (OSError, ValueError):
        config = {}
    config.update({'ssid': ssid, 'password': password, 'bssid': ''})
    with open('env.json', 'w') as f:
        json.dump(config, f)
    print(f"Saved WiFi credentials for network: {ssid}")
