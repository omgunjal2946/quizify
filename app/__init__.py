import os
from flask import Flask, session
from flask_sqlalchemy import SQLAlchemy
from flask_socketio import SocketIO, emit, join_room

db = SQLAlchemy()
socketio = SocketIO()

def create_app():
    # To handle paths correctly if executed from out of app directory
    app = Flask(__name__, template_folder='../templates', static_folder='../static')
    
    # Load config
    app.config.from_object('config.Config')

    db.init_app(app)
    socketio.init_app(app, cors_allowed_origins="*")

    # Create upload folders if they don't exist
    upload_dir = os.path.join(app.root_path, 'static/uploads')
    os.makedirs(os.path.join(upload_dir, 'assignments'), exist_ok=True)
    os.makedirs(os.path.join(upload_dir, 'submissions'), exist_ok=True)

    with app.app_context():
        from .routes import auth, student, teacher, admin
        
        # Register blueprints
        app.register_blueprint(auth.bp)
        app.register_blueprint(student.bp, url_prefix='/student')
        app.register_blueprint(teacher.bp, url_prefix='/teacher')
        app.register_blueprint(admin.bp, url_prefix='/admin')
        
        @app.route('/')
        def index():
            from flask import render_template
            return render_template('index.html')
            
    return app


# SocketIO Event Handlers
@socketio.on('connect')
def handle_connect():
    if 'user_id' in session:
        room = f"user_{session['user_id']}"
        join_room(room)
        print(f"User {session['user_id']} connected and joined room {room}")

@socketio.on('join_chat')
def handle_join_chat():
    if 'user_id' in session:
        room = f"user_{session['user_id']}"
        join_room(room)

@socketio.on('send_message')
def handle_send_message(data):
    sender_id = session.get('user_id')
    if not sender_id:
        return
    recipient_id = data.get('recipient_id')
    content = data.get('content')
    if not recipient_id or not content:
        return

    # Store message in DB
    from .models import Message
    msg = Message(sender_id=sender_id, recipient_id=recipient_id, content=content)
    db.session.add(msg)
    db.session.commit()

    msg_data = {
        'id': msg.id,
        'sender_id': sender_id,
        'recipient_id': recipient_id,
        'content': content,
        'timestamp': msg.timestamp.strftime('%Y-%m-%d %H:%M:%S')
    }

    # Emit message to the recipient and sender rooms
    emit('receive_message', msg_data, room=f"user_{recipient_id}")
    emit('receive_message', msg_data, room=f"user_{sender_id}")
