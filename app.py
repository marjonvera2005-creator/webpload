import os
import json
from flask import Flask, request, render_template, send_from_directory, jsonify
from werkzeug.utils import secure_filename
import yt_dlp

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['MAX_CONTENT_LENGTH'] = 500 * 1024 * 1024  # 500MB

os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
YT_LINKS_FILE = 'yt_links.json'

def load_yt_links():
    if os.path.exists(YT_LINKS_FILE):
        with open(YT_LINKS_FILE) as f:
            return json.load(f)
    return []

def save_yt_links(links):
    with open(YT_LINKS_FILE, 'w') as f:
        json.dump(links, f)


@app.route('/')
def index():
    files = os.listdir(app.config['UPLOAD_FOLDER'])
    yt_links = load_yt_links()
    return render_template('index.html', files=files, yt_links=yt_links)


@app.route('/upload', methods=['POST'])
def upload():
    file = request.files.get('file')
    if not file or file.filename == '':
        return jsonify({'error': 'No file selected'}), 400
    filename = secure_filename(file.filename)
    file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
    return jsonify({'success': True, 'filename': filename})


@app.route('/download/<filename>')
def download(filename):
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename, as_attachment=True)


@app.route('/delete/<filename>', methods=['DELETE'])
def delete(filename):
    path = os.path.join(app.config['UPLOAD_FOLDER'], secure_filename(filename))
    if os.path.exists(path):
        os.remove(path)
        return jsonify({'success': True})
    return jsonify({'error': 'File not found'}), 404


@app.route('/youtube/info', methods=['POST'])
def youtube_info():
    url = request.json.get('url', '').strip()
    if not url:
        return jsonify({'error': 'No URL provided'}), 400
    try:
        with yt_dlp.YoutubeDL({'quiet': True, 'skip_download': True}) as ydl:
            info = ydl.extract_info(url, download=False)
            video_id = info.get('id', '')
            data = {
                'id': video_id,
                'title': info.get('title', 'Unknown'),
                'channel': info.get('uploader', 'Unknown'),
                'thumbnail': f'https://img.youtube.com/vi/{video_id}/hqdefault.jpg',
                'duration': info.get('duration_string', ''),
                'url': f'https://www.youtube.com/watch?v={video_id}'
            }
            links = load_yt_links()
            if not any(l['id'] == video_id for l in links):
                links.insert(0, data)
                save_yt_links(links)
            return jsonify({'success': True, 'video': data})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/youtube/delete/<video_id>', methods=['DELETE'])
def youtube_delete(video_id):
    links = load_yt_links()
    links = [l for l in links if l['id'] != video_id]
    save_yt_links(links)
    return jsonify({'success': True})


if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port)
