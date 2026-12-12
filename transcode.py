import codecs
from socketserver import StreamRequestHandler, ThreadingTCPServer
from threading import Lock


class Stream:
    def __init__(self):
        self.pending = b''
        self.owner = None

    def feed(self, payload, policy):
        pending, owner = self.pending, self.owner
        output = []
        for byte in payload:
            if not pending:
                owner = policy
            generation, encoding = owner
            decoder = codecs.getincrementaldecoder(encoding)()
            text = decoder.decode(pending + bytes([byte]))
            pending = decoder.getstate()[0]
            if text:
                output.append((generation, text))
        self.pending, self.owner = pending, owner
        return output


class Relay(ThreadingTCPServer):
    daemon_threads = True

    def __init__(self, port=0):
        self.policy = (0, 'utf-8')
        self.guard = Lock()
        super().__init__(('127.0.0.1', port), Session)

    def switch(self, expected, encoding):
        if encoding not in ('utf-8', 'utf-16-le', 'latin-1'):
            raise ValueError('encoding')
        with self.guard:
            if expected != self.policy[0]:
                raise ValueError('stale')
            self.policy = (expected + 1, encoding)
            return f'OK {expected + 1}'


class Session(StreamRequestHandler):
    def handle(self):
        stream = Stream()
        while line := self.rfile.readline(8193):
            if len(line) > 8192 or not line.endswith(b'\n'):
                self.wfile.write(b'ERR frame\n')
                return
            try:
                match line.decode('ascii').split():
                    case ['SWITCH', revision, encoding]:
                        reply = self.server.switch(int(revision), encoding)
                    case ['FEED', raw]:
                        with self.server.guard:
                            policy = self.server.policy
                        result = stream.feed(bytes.fromhex(raw), policy)
                        tokens = [f'{generation}/{ord(char):04X}' for generation, char in result]
                        reply = ' '.join(['OK', str(len(stream.pending)), *tokens])
                    case ['END']:
                        reply = 'ERR incomplete' if stream.pending else 'OK'
                    case _:
                        reply = 'ERR command'
            except UnicodeError:
                reply = 'ERR encoding'
            except ValueError:
                reply = 'ERR argument'
            self.wfile.write(reply.encode('ascii') + b'\n')


if __name__ == '__main__':
    with Relay(7700) as relay:
        relay.serve_forever()
