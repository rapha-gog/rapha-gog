#!/usr/bin/env python3
"""
Simple upload test to debug the issue
"""

import requests
import io

BACKEND_URL = "https://a8a6ceb4-2713-4f0f-9d2e-d4a90f4e2959.preview.emergentagent.com/api"

def test_simple_upload():
    print("Testing simple upload...")
    
    # Create a simple audio file
    audio_content = b'\x00\x01\x02\x03' * 100
    audio_file = io.BytesIO(audio_content)
    
    files = {
        'file': ('test.mp3', audio_file, 'audio/mpeg')
    }
    data = {
        'title': 'Test Song',
        'artist': 'Test Artist', 
        'album': 'Test Album'
    }
    
    try:
        response = requests.post(f"{BACKEND_URL}/upload-song", files=files, data=data, timeout=30)
        print(f"Status: {response.status_code}")
        print(f"Response: {response.text}")
        
        if response.status_code == 200:
            result = response.json()
            print("Upload successful!")
            print(f"Song ID: {result['song']['id']}")
            return result['song']['id']
        else:
            print("Upload failed!")
            return None
            
    except Exception as e:
        print(f"Error: {str(e)}")
        return None

if __name__ == "__main__":
    test_simple_upload()