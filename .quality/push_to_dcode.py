#!/usr/bin/env python3

"""
Python script to upload project inputs to DCodeHub.
Replaces the bash script to avoid shell environment issues in CI.
"""

import sys
import os
import requests 

# Constants for CLI arguments
EXPECT_ARG_COUNT = 5
ARG_INDEX_PROJECT_ID = 1
ARG_INDEX_API_KEY = 2
ARG_INDEX_FILE_DIR = 3
ARG_INDEX_COMMIT_SHA = 4

def _collect_and_open_files(file_dir):
    file_paths = []
    for entry in os.listdir(file_dir):
        full_path = os.path.join(file_dir, entry)
        if os.path.isfile(full_path):
            file_paths.append(full_path)

    if not file_paths:
        return {}, []

    files_to_upload = {}
    open_files = []
    for i, file_path in enumerate(file_paths, 1):
        field_name = f"file{i}"
        file_handle = open(file_path, 'rb')
        open_files.append(file_handle)
        files_to_upload[field_name] = (os.path.basename(file_path), file_handle)
    return files_to_upload, open_files

def _execute_upload_request(url, headers, files_to_upload):
    try:
        response = requests.post(url, headers=headers, files=files_to_upload)
        response.raise_for_status()
        print("Upload successful.")
        print(f"Server response: {response.text}")
        return 0
    except requests.exceptions.HTTPError as e:
        print(f"Error: HTTP request failed with status code {e.response.status_code}.", file=sys.stderr)
        print(f"Server response (if any): {e.response.text}", file=sys.stderr)
        return 1
    except requests.exceptions.RequestException as e:
        print(f"Error: Request failed. Details: {e}", file=sys.stderr)
        return 1

def main():
    # --- ARGUMENT VALIDATION ---
    if len(sys.argv) != EXPECT_ARG_COUNT:
        print("Error: Incorrect number of arguments.", file=sys.stderr)
        msg = (
            f"Usage: {sys.argv[0]} <project-id> <api-key> "
            "<directory-to-upload> <commit-hash>"
        )
        print(msg, file=sys.stderr)
        sys.exit(1)

    project_id = sys.argv[ARG_INDEX_PROJECT_ID]
    api_key = sys.argv[ARG_INDEX_API_KEY]
    file_dir = sys.argv[ARG_INDEX_FILE_DIR]
    commit_sha = sys.argv[ARG_INDEX_COMMIT_SHA]

    # Check if the provided directory exists
    if not os.path.isdir(file_dir):
        print(f"Error: Directory '{file_dir}' not found.", file=sys.stderr)
        sys.exit(1)

    # --- POPULATE FILE ARGUMENTS ---
    print(f"Collecting files from '{file_dir}'...")
    files_to_upload, open_files = _collect_and_open_files(file_dir)
    
    if not files_to_upload:
        print(f"No files found in '{file_dir}'. Nothing to upload.")
        sys.exit(0)

    # --- PREPARE REQUEST ---
    url = f"https://dcodehub.com/api/projects/{project_id}/upload/"
    headers = {
        "X-API-Key": api_key,
        "X-Commit-ID": commit_sha,
        "X-Tool": "DesigniteJava"
    }

    try:
        print(f"Sending {len(files_to_upload)} file(s) to {url}...")
        exit_code = _execute_upload_request(url, headers, files_to_upload)
        sys.exit(exit_code)
    finally:
        # Ensure all file handles are closed
        for f in open_files:
            f.close()

if __name__ == "__main__":
    main()