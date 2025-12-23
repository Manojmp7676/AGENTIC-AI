import torch 
from flask import Flask, render_template, request, redirect, url_for, send_file, session, g
from TTS.api import TTS
import os
import mysql.connector
import uuid
from werkzeug.security import generate_password_hash, check_password_hash
from TTS.tts.configs.xtts_config import XttsConfig 
torch.serialization.add_safe_globals([XttsConfig])
os.environ["TORCH_ALLOW_TF32_CUBLAS_OVERRIDE"] = "1"

original_load = torch.load
def patched_load(*args, **kwargs):
    kwargs['weights_only'] = False
    return original_load(*args, **kwargs)
torch.load = patched_load

# Define the device
device = "cuda" if torch.cuda.is_available() else "cpu"

# Initialize the TTS model (load once)
try:
    tts = TTS(model_name="tts_models/multilingual/multi-dataset/xtts_v2", progress_bar=True).to(device)
except Exception as e:
    print(f"Error loading TTS model: {e}")
    tts = None # Handle case where model loading fails

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['OUTPUT_FOLDER'] = 'outputs'
app.config['SECRET_KEY'] = 'your_secret_key_here' # Change this to a strong, random key!

# Database configuration (replace with your MySQL credentials)
app.config['MYSQL_HOST'] = 'localhost'
app.config['MYSQL_USER'] = 'root'
app.config['MYSQL_PASSWORD'] = ''
app.config['MYSQL_DB'] = 'voicecloning_2025'

def get_db():
    """Establishes a database connection."""
    if 'db' not in g:
        g.db = mysql.connector.connect(
            host=app.config['MYSQL_HOST'],
            user=app.config['MYSQL_USER'],
            password=app.config['MYSQL_PASSWORD'],
            database=app.config['MYSQL_DB']
        )
    return g.db

@app.teardown_appcontext
def close_db(error):
    """Closes the database connection at the end of the request."""
    db = g.pop('db', None)
    if db is not None:
        db.close()

# Ensure upload and output folders exist
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
os.makedirs(app.config['OUTPUT_FOLDER'], exist_ok=True)

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        db = get_db()
        cursor = db.cursor(dictionary=True)
        cursor.execute("SELECT * FROM voicecloning_2025_user WHERE email = %s", (email,))
        user = cursor.fetchone()
        cursor.close()

        if user and check_password_hash(user['password'], password):
            session['logged_in'] = True
            session['user_id'] = user['id']
            session['username'] = user['username']
            return redirect(url_for('upload'))
        else:
            return render_template('login.html', error="Invalid email or password")

    return render_template('login.html')

@app.route('/logout')
def logout():
    session.pop('logged_in', None)
    session.pop('user_id', None)
    session.pop('username', None)
    return redirect(url_for('index'))

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username')
        email = request.form.get('email')
        password = request.form.get('password')
        confirm_password = request.form.get('confirm_password')

        if password != confirm_password:
            return render_template('register.html', error="Passwords do not match.")

        hashed_password = generate_password_hash(password)

        db = get_db()
        cursor = db.cursor()
        try:
            cursor.execute("INSERT INTO voicecloning_2025_user (username, email, password) VALUES (%s, %s, %s)", (username, email, hashed_password))
            db.commit()
            cursor.close()
            return redirect(url_for('login'))
        except mysql.connector.IntegrityError:
            cursor.close()
            return render_template('register.html', error="Username or Email already exists.")
        except Exception as e:
            cursor.close()
            return render_template('register.html', error=f"An error occurred: {e}")

    return render_template('register.html')

@app.route('/upload', methods=['GET', 'POST'])
def upload():
    # Check if user is logged in
    if not session.get('logged_in'):
        return redirect(url_for('login'))

    output_filename = None
    if request.method == 'POST':
        if 'audio_file' not in request.files or 'text_to_clone' not in request.form:
            return render_template('upload.html', error="Missing audio file or text.")

        audio_file = request.files['audio_file']
        text_to_clone = request.form['text_to_clone']
        user_id = session.get('user_id')

        if audio_file.filename == '':
            return render_template('upload.html', error="No selected audio file.")

        if audio_file and text_to_clone and tts and user_id:
            try:
                # Generate a unique ID for this process
                process_uid = str(uuid.uuid4())
                process_dir = os.path.join(app.config['UPLOAD_FOLDER'], process_uid)
                os.makedirs(process_dir, exist_ok=True)

                # Securely save the uploaded file in the process directory
                audio_filename = os.path.join(process_dir, audio_file.filename)
                audio_file.save(audio_filename)

                # Define output path in the process directory
                output_filename = f"cloned_audio_{os.path.basename(audio_file.filename)}_{len(text_to_clone)}.wav"
                output_path = os.path.join(app.config['OUTPUT_FOLDER'], process_uid, output_filename)
                os.makedirs(os.path.join(app.config['OUTPUT_FOLDER'], process_uid), exist_ok=True)


                # Perform voice cloning
                tts.tts_to_file(text=text_to_clone, speaker_wav=audio_filename, language="en", file_path=output_path)

                # Record history in the database
                db = get_db()
                cursor = db.cursor()
                cursor.execute(
                    "INSERT INTO voicecloning_2025_history (uid, user_id, input_audio_path, text_to_convert, output_audio_path) VALUES (%s, %s, %s, %s, %s)",
                    (process_uid, user_id, audio_filename, text_to_clone, output_path)
                )
                db.commit()
                cursor.close()

                # Redirect to GET request with output filename (relative to output folder)
                relative_output_path = os.path.join(process_uid, output_filename)
                return redirect(url_for('upload', output=relative_output_path))

            except Exception as e:
                # Handle errors during cloning or database insertion
                print(f"Error during voice cloning or database operation: {e}")
                return render_template('upload.html', error=f"Error during processing: {e}")
        elif not tts:
             return render_template('upload.html', error="TTS model not loaded.")
        elif not user_id:
             return redirect(url_for('login')) # Should not happen due to initial check, but good practice

    # For GET requests or after POST redirect
    output_filename = request.args.get('output')
    return render_template('upload.html', output_filename=output_filename)

@app.route('/history')
def history():
    # Check if user is logged in
    if not session.get('logged_in'):
        return redirect(url_for('login'))

    user_id = session.get('user_id')
    db = get_db()
    cursor = db.cursor(dictionary=True)
    cursor.execute("SELECT * FROM voicecloning_2025_history WHERE user_id = %s ORDER BY created_at DESC", (user_id,))
    history_records = cursor.fetchall()
    cursor.close()

    # Calculate relative paths for input and output files
    for record in history_records:
        # Assuming input_audio_path is like 'uploads/uid/filename.wav'
        record['relative_input_path'] = record['input_audio_path'].replace(app.config['UPLOAD_FOLDER'] + os.sep, '', 1)
        # Assuming output_audio_path is like 'outputs/uid/filename.wav'
        record['relative_output_path'] = record['output_audio_path'].replace(app.config['OUTPUT_FOLDER'] + os.sep, '', 1)


    return render_template('history.html', history=history_records)


# Route to serve the generated audio file
@app.route('/output/<path:filename>') # Use path converter to handle subdirectories
def serve_output_audio(filename):
    # Optional: Add authentication check here if output files should only be accessible to logged-in users
    # For now, assuming anyone with the link can access if they know the path
    output_path = os.path.join(app.config['OUTPUT_FOLDER'], filename)
    if os.path.exists(output_path):
        return send_file(output_path, as_attachment=False) # Serve inline for audio player
    else:
        return "File not found", 404


# Route to serve the uploaded input audio file
@app.route('/input/<path:filename>') # Use path converter to handle subdirectories
def serve_input_audio(filename):
    # Optional: Add authentication check here if input files should only be accessible to logged-in users
    # For now, assuming anyone with the link can access if they know the path
    input_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
    if os.path.exists(input_path):
        return send_file(input_path, as_attachment=False) # Serve inline or as attachment
    else:
        return "File not found", 404


if __name__ == '__main__':
    # In a real application, use a production-ready WSGI server like Gunicorn or uWSGI
    app.run(debug=True)