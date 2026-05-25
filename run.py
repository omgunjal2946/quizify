import os
from app import create_app, socketio

app = create_app()

if __name__ == '__main__':
    # Bind to host 0.0.0.0 and dynamically read port (defaults to 5000 locally, 8080 on Clever Cloud)
    port = int(os.environ.get('PORT', 5000))
    debug = 'PORT' not in os.environ
    socketio.run(app, debug=debug, host='0.0.0.0', port=port, allow_unsafe_werkzeug=True)
