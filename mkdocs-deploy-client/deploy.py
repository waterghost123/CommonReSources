#!/usr/bin/env python3
import os
import sys
import argparse
import tarfile
import subprocess
import requests
from dotenv import load_dotenv

load_dotenv()

SITE_DIR = 'site'
TARBALL_NAME = 'site.tar.gz'


def build():
    print("Building MkDocs site...")
    result = subprocess.run(
        ['mkdocs', 'build', '--strict'],
        capture_output=True,
        text=True
    )
    if result.returncode != 0:
        print(f"Build failed: {result.stderr}")
        sys.exit(1)
    print("Build successful.")


def create_tarball():
    tarball_path = os.path.join(os.getcwd(), TARBALL_NAME)
    if os.path.exists(tarball_path):
        os.remove(tarball_path)

    print(f"Creating tarball: {TARBALL_NAME}")
    with tarfile.open(tarball_path, 'w:gz') as tar:
        tar.add(SITE_DIR, arcname='')

    print(f"Tarball created: {tarball_path}")
    return tarball_path


def deploy(server_url, token, tarball_path, cleanup=True):
    url = f"{server_url.rstrip('/')}/deploy"
    headers = {'Authorization': f'Bearer {token}'}

    print(f"Uploading to {url}...")

    try:
        with open(tarball_path, 'rb') as f:
            files = {'file': (os.path.basename(tarball_path), f, 'application/gzip')}
            response = requests.post(
                url,
                files=files,
                headers=headers,
                timeout=300
            )

        response.raise_for_status()
        result = response.json()
        print(f"Deployment successful!")
        print(f"  Message: {result.get('message')}")
        print(f"  Path: {result.get('path')}")
        return True

    except requests.exceptions.HTTPError as e:
        error_msg = f"HTTP Error: {e.response.status_code}"
        try:
            error_data = e.response.json()
            error_msg += f" - {error_data.get('error', 'Unknown error')}"
        except:
            error_msg += f" - {e.response.text[:200]}"
        print(f"Deployment failed: {error_msg}")
        return False

    except requests.exceptions.ConnectionError:
        print("Deployment failed: Unable to connect to server")
        return False

    except requests.exceptions.Timeout:
        print("Deployment failed: Request timed out")
        return False

    except Exception as e:
        print(f"Deployment failed: {str(e)}")
        return False

    finally:
        if cleanup and os.path.exists(tarball_path):
            os.remove(tarball_path)
            print(f"Cleaned up: {tarball_path}")


def main():
    parser = argparse.ArgumentParser(description='Deploy MkDocs site to remote server')
    parser.add_argument(
        '--server', '-s',
        default=os.getenv('DEPLOY_SERVER'),
        help='Server URL (env: DEPLOY_SERVER)'
    )
    parser.add_argument(
        '--token', '-t',
        default=os.getenv('DEPLOY_TOKEN'),
        help='Deploy token (env: DEPLOY_TOKEN)'
    )
    parser.add_argument(
        '--skip-build',
        action='store_true',
        help='Skip mkdocs build step'
    )
    parser.add_argument(
        '--no-cleanup',
        action='store_true',
        help='Do not delete local tarball after deployment'
    )
    parser.add_argument(
        '--tarball', '-f',
        help='Use existing tarball instead of building'
    )

    args = parser.parse_args()

    if not args.server:
        print("Error: Server URL is required. Use --server or set DEPLOY_SERVER env variable")
        sys.exit(1)

    if not args.token:
        print("Error: Token is required. Use --token or set DEPLOY_TOKEN env variable")
        sys.exit(1)

    if args.tarball:
        tarball_path = args.tarball
        if not os.path.exists(tarball_path):
            print(f"Error: Tarball not found: {tarball_path}")
            sys.exit(1)
    else:
        if not args.skip_build:
            build()

        if not os.path.exists(SITE_DIR):
            print(f"Error: Site directory '{SITE_DIR}' not found. Run mkdocs build first or use --skip-build")
            sys.exit(1)

        tarball_path = create_tarball()

    success = deploy(args.server, args.token, tarball_path, cleanup=not args.no_cleanup)

    sys.exit(0 if success else 1)


if __name__ == '__main__':
    main()
