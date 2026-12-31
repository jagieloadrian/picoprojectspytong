import sys


class Stub:
    def __init__(self, *args, **kwargs):
        pass

    def __getattr__(self, name):
        return lambda *args, **kwargs: None


def install(name, **attributes):
    module = Stub()
    for key, value in attributes.items():
        setattr(module, key, value)
    sys.modules[name] = module
    return module


class WLAN:
    connected = True
    calls = []

    def __init__(self, interface):
        pass

    def active(self, *args):
        return False

    def connect(self, *args, **kwargs):
        WLAN.calls.append((args, kwargs))

    def disconnect(self):
        pass

    def isconnected(self):
        return WLAN.connected

    def status(self):
        return 0

    def ifconfig(self):
        return ('10.0.0.2',)

    def config(self, **kwargs):
        pass


sys.path.insert(0, '.')
install('machine', Pin=Stub, SPI=Stub, I2C=Stub)
install('network', WLAN=WLAN, STA_IF=0, AP_IF=1)
install('ntptime')
