from contextlib import contextmanager, ExitStack
from socket import create_connection
from threading import Thread
from transcode import Relay


def request(channel, command):
    channel.write(command.encode('ascii') + b'\n')
    channel.flush()
    return channel.readline().decode('ascii').strip()


@contextmanager
def pair():
    with Relay() as relay, ExitStack() as clients:
        task = Thread(target=relay.serve_forever, args=(0.02,))
        task.start()
        try:
            channels = []
            for _ in range(2):
                connection = clients.enter_context(create_connection(relay.server_address, timeout=3))
                channels.append(clients.enter_context(connection.makefile('rwb')))
            yield channels
        finally:
            relay.shutdown()
            task.join()


if __name__ == '__main__':
    with pair() as (device, admin):
        print(request(device, 'FEED e282'))
        print(request(admin, 'SWITCH 0 latin-1'))
        print(request(device, 'FEED ff'))
        print(request(device, 'FEED ace9'))
        print(request(device, 'END'))
