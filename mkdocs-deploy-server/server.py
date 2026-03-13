import os
import sys
import tarfile
import tempfile
import shutil
from flask import Flask, request, jsonify
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)

DEPLOY_TOKEN = os.getenv('DEPLOY_TOKEN', 'change-this-token')
TARGET_DIR = os.getenv('TARGET_DIR', '/var/www/html/docs')
MAX_CONTENT_LENGTH = int(os.getenv('MAX_CONTENT_LENGTH', '104857600'))

app.config['MAX_CONTENT_LENGTH'] = MAX_CONTENT_LENGTH

TEMP_DIR = tempfile.mkdtemp(prefix='mkdocs_deploy_')


def extract_tar(tar_path, extract_to):
    with tarfile.open(tar_path, 'r:gz') as tar:
        for member in tar.getmembers():
            member_path = os.path.join(extract_to, member.name)
            if not os.path.realpath(member_path).startswith(os.path.realpath(extract_to)):
                raise Exception("Attempted Path Traversal in Tar File")
        tar.extractall(extract_to)


def clear_directory(directory):
    if os.path.exists(directory):
        for item in os.listdir(directory):
            item_path = os.path.join(directory, item)
            if os.path.isfile(item_path) or os.path.islink(item_path):
                os.unlink(item_path)
            elif os.path.isdir(item_path):
                shutil.rmtree(item_path)
    else:
        os.makedirs(directory, exist_ok=True)


def verify_token(auth_header):
    if not auth_header:
        return False
    parts = auth_header.split()
    if len(parts) != 2 or parts[0].lower() != 'bearer':
        return False
    return parts[1] == DEPLOY_TOKEN


@app.route('/deploy', methods=['POST'])
def deploy():
    auth_header = request.headers.get('Authorization')
    if not verify_token(auth_header):
        return jsonify({'error': 'Invalid token'}), 401

    if 'file' not in request.files:
        return jsonify({'error': 'No file part'}), 400

    file = request.files['file']
    filename = file.filename
    if not filename or filename == '':
        return jsonify({'error': 'No file selected'}), 400

    if not filename.endswith('.tar.gz'):
        return jsonify({'error': 'Invalid file format, must be .tar.gz'}), 400

    temp_tar_path = None
    try:
        temp_tar_path = os.path.join(TEMP_DIR, 'site.tar.gz')
        file.save(temp_tar_path)

        clear_directory(TARGET_DIR)

        extract_tar(temp_tar_path, TARGET_DIR)

        os.unlink(temp_tar_path)

        return jsonify({
            'message': 'Deployment successful',
            'path': TARGET_DIR
        }), 200

    except tarfile.TarError as e:
        return jsonify({'error': f'Extraction failed: {str(e)}'}), 500
    except Exception as e:
        return jsonify({'error': f'Deployment failed: {str(e)}'}), 500


@app.route('/health', methods=['GET'])
def health():
    return jsonify({'status': 'ok'}), 200


@app.errorhandler(413)
def request_entity_too_large(error):
    return jsonify({'error': 'File too large'}), 413


@app.errorhandler(500)
def internal_error(error):
    return jsonify({'error': 'Internal server error'}), 500


if __name__ == '__main__':
    os.makedirs(TARGET_DIR, exist_ok=True)
    print(f"Starting MkDocs Deploy Server")
    print(f"Target directory: {TARGET_DIR}")
    print(f"Max upload size: {MAX_CONTENT_LENGTH} bytes")
    app.run(host='0.0.0.0', port=5000, debug=False)
