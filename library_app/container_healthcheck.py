"""Readiness checks, without creating users or issuing books."""
import sys
import urllib.request


def main():
    role = sys.argv[1]
    if role == 'grpc':
        import grpc
        with grpc.insecure_channel('127.0.0.1:50051') as channel:
            grpc.channel_ready_future(channel).result(timeout=3)
    else:
        port = {'api': 8000, 'notification': 8001}[role]
        with urllib.request.urlopen(f'http://127.0.0.1:{port}/openapi.json', timeout=3) as response:
            if response.status != 200:
                raise SystemExit(1)


if __name__ == '__main__':
    main()
