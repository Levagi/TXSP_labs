"""Container startup: preserve existing application entry points."""
import os
import sys


def main():
    role = sys.argv[1] if len(sys.argv) > 1 else 'api'
    if role == 'api':
        # Only API initializes schema, before its HTTP listener starts.
        from .init_db import main as init_db
        init_db()
        command = [sys.executable, '-m', 'uvicorn', 'library_app.app:app',
                   '--host', '0.0.0.0', '--port', '8000', '--log-level', 'info']
    elif role == 'grpc':
        command = [sys.executable, '-m', 'library_app.grpc_server']
    elif role == 'notification':
        command = [sys.executable, '-m', 'library_app.notification_service']
    else:
        raise SystemExit(f'Unknown service role: {role}')
    os.execvp(command[0], command)


if __name__ == '__main__':
    main()
