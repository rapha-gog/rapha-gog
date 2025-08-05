#!/usr/bin/env python3
"""
Comprehensive Backend API Testing for Music Player Application
Tests all backend endpoints for upload, streaming, library, and playlist management
"""

import requests
import json
import os
import io
import time
from pathlib import Path

# Backend URL from environment
BACKEND_URL = "https://a8a6ceb4-2713-4f0f-9d2e-d4a90f4e2959.preview.emergentagent.com/api"

class MusicPlayerAPITester:
    def __init__(self):
        self.base_url = BACKEND_URL
        self.uploaded_songs = []
        self.created_playlists = []
        
    def create_test_audio_file(self, filename="test_song.mp3", content_type="audio/mpeg"):
        """Create a mock audio file for testing"""
        # Create a simple binary content that mimics an audio file
        audio_content = b'\x00\x01\x02\x03' * 1000  # Simple binary pattern
        return io.BytesIO(audio_content), content_type
    
    def test_health_check(self):
        """Test the health check endpoint"""
        print("\n=== Testing Health Check ===")
        try:
            response = requests.get(f"{self.base_url}/health", timeout=10)
            if response.status_code == 200:
                print("✅ Health check passed")
                return True
            else:
                print(f"❌ Health check failed: {response.status_code}")
                return False
        except Exception as e:
            print(f"❌ Health check error: {str(e)}")
            return False
    
    def test_upload_song(self):
        """Test music upload API with various scenarios"""
        print("\n=== Testing Music Upload API ===")
        
        # Test 1: Valid MP3 upload
        print("Test 1: Valid MP3 upload")
        try:
            audio_file, content_type = self.create_test_audio_file("bohemian_rhapsody.mp3", "audio/mpeg")
            
            files = {
                'file': ('bohemian_rhapsody.mp3', audio_file, content_type)
            }
            data = {
                'title': 'Bohemian Rhapsody',
                'artist': 'Queen',
                'album': 'A Night at the Opera'
            }
            
            response = requests.post(f"{self.base_url}/upload-song", files=files, data=data, timeout=30)
            
            if response.status_code == 200:
                result = response.json()
                song_id = result['song']['id']
                self.uploaded_songs.append(song_id)
                print("✅ MP3 upload successful")
                print(f"   Song ID: {song_id}")
                print(f"   Title: {result['song']['title']}")
            else:
                print(f"❌ MP3 upload failed: {response.status_code} - {response.text}")
                return False
                
        except Exception as e:
            print(f"❌ MP3 upload error: {str(e)}")
            return False
        
        # Test 2: Valid WAV upload
        print("\nTest 2: Valid WAV upload")
        try:
            audio_file, _ = self.create_test_audio_file("stairway_to_heaven.wav", "audio/wav")
            
            files = {
                'file': ('stairway_to_heaven.wav', audio_file, "audio/wav")
            }
            data = {
                'title': 'Stairway to Heaven',
                'artist': 'Led Zeppelin',
                'album': 'Led Zeppelin IV'
            }
            
            response = requests.post(f"{self.base_url}/upload-song", files=files, data=data, timeout=30)
            
            if response.status_code == 200:
                result = response.json()
                song_id = result['song']['id']
                self.uploaded_songs.append(song_id)
                print("✅ WAV upload successful")
                print(f"   Song ID: {song_id}")
            else:
                print(f"❌ WAV upload failed: {response.status_code} - {response.text}")
                
        except Exception as e:
            print(f"❌ WAV upload error: {str(e)}")
        
        # Test 3: Invalid file type
        print("\nTest 3: Invalid file type (should fail)")
        try:
            text_file = io.BytesIO(b"This is not an audio file")
            
            files = {
                'file': ('document.txt', text_file, "text/plain")
            }
            data = {
                'title': 'Invalid File',
                'artist': 'Test Artist',
                'album': 'Test Album'
            }
            
            response = requests.post(f"{self.base_url}/upload-song", files=files, data=data, timeout=30)
            
            if response.status_code == 400:
                print("✅ Invalid file type correctly rejected")
            else:
                print(f"❌ Invalid file type not rejected: {response.status_code}")
                
        except Exception as e:
            print(f"❌ Invalid file test error: {str(e)}")
        
        return len(self.uploaded_songs) > 0
    
    def test_music_library(self):
        """Test music library API endpoints"""
        print("\n=== Testing Music Library API ===")
        
        # Test 1: Get all songs
        print("Test 1: Get all songs")
        try:
            response = requests.get(f"{self.base_url}/songs", timeout=10)
            
            if response.status_code == 200:
                result = response.json()
                songs = result.get('songs', [])
                print(f"✅ Retrieved {len(songs)} songs")
                
                # Verify our uploaded songs are in the list
                uploaded_found = 0
                for song_id in self.uploaded_songs:
                    if any(song['id'] == song_id for song in songs):
                        uploaded_found += 1
                
                if uploaded_found == len(self.uploaded_songs):
                    print("✅ All uploaded songs found in library")
                else:
                    print(f"⚠️ Only {uploaded_found}/{len(self.uploaded_songs)} uploaded songs found")
                    
            else:
                print(f"❌ Get songs failed: {response.status_code} - {response.text}")
                return False
                
        except Exception as e:
            print(f"❌ Get songs error: {str(e)}")
            return False
        
        # Test 2: Search functionality
        print("\nTest 2: Search functionality")
        try:
            # Search for "Queen"
            response = requests.get(f"{self.base_url}/search?q=Queen", timeout=10)
            
            if response.status_code == 200:
                result = response.json()
                songs = result.get('songs', [])
                print(f"✅ Search for 'Queen' returned {len(songs)} results")
                
                # Verify Queen song is in results
                queen_found = any(song['artist'].lower() == 'queen' for song in songs)
                if queen_found:
                    print("✅ Queen song found in search results")
                else:
                    print("⚠️ Queen song not found in search results")
                    
            else:
                print(f"❌ Search failed: {response.status_code} - {response.text}")
                
        except Exception as e:
            print(f"❌ Search error: {str(e)}")
        
        # Test 3: Search with no results
        print("\nTest 3: Search with no results")
        try:
            response = requests.get(f"{self.base_url}/search?q=NonExistentArtist123", timeout=10)
            
            if response.status_code == 200:
                result = response.json()
                songs = result.get('songs', [])
                if len(songs) == 0:
                    print("✅ Empty search results handled correctly")
                else:
                    print(f"⚠️ Unexpected search results: {len(songs)} songs found")
                    
            else:
                print(f"❌ Empty search failed: {response.status_code}")
                
        except Exception as e:
            print(f"❌ Empty search error: {str(e)}")
        
        return True
    
    def test_music_streaming(self):
        """Test music streaming API"""
        print("\n=== Testing Music Streaming API ===")
        
        if not self.uploaded_songs:
            print("❌ No uploaded songs to test streaming")
            return False
        
        # Test 1: Stream valid song
        print("Test 1: Stream valid song")
        try:
            song_id = self.uploaded_songs[0]
            response = requests.get(f"{self.base_url}/stream/{song_id}", timeout=10, stream=True)
            
            if response.status_code == 200:
                # Check headers
                content_type = response.headers.get('content-type', '')
                accept_ranges = response.headers.get('accept-ranges', '')
                
                print("✅ Song streaming successful")
                print(f"   Content-Type: {content_type}")
                print(f"   Accept-Ranges: {accept_ranges}")
                
                # Read a small chunk to verify content
                chunk = next(response.iter_content(chunk_size=1024), None)
                if chunk:
                    print(f"   Received {len(chunk)} bytes of audio data")
                else:
                    print("⚠️ No audio data received")
                    
            else:
                print(f"❌ Song streaming failed: {response.status_code} - {response.text}")
                return False
                
        except Exception as e:
            print(f"❌ Song streaming error: {str(e)}")
            return False
        
        # Test 2: Stream invalid song ID
        print("\nTest 2: Stream invalid song ID")
        try:
            invalid_id = "invalid-song-id-123"
            response = requests.get(f"{self.base_url}/stream/{invalid_id}", timeout=10)
            
            if response.status_code == 404:
                print("✅ Invalid song ID correctly rejected")
            else:
                print(f"❌ Invalid song ID not handled: {response.status_code}")
                
        except Exception as e:
            print(f"❌ Invalid song ID test error: {str(e)}")
        
        return True
    
    def test_playlist_management(self):
        """Test playlist management API"""
        print("\n=== Testing Playlist Management API ===")
        
        # Test 1: Create playlist
        print("Test 1: Create playlist")
        try:
            data = {
                'name': 'Classic Rock Hits',
                'song_ids': json.dumps(self.uploaded_songs[:1])  # Add first uploaded song
            }
            
            response = requests.post(f"{self.base_url}/playlists", data=data, timeout=10)
            
            if response.status_code == 200:
                result = response.json()
                playlist_id = result['playlist']['id']
                self.created_playlists.append(playlist_id)
                print("✅ Playlist created successfully")
                print(f"   Playlist ID: {playlist_id}")
                print(f"   Name: {result['playlist']['name']}")
            else:
                print(f"❌ Playlist creation failed: {response.status_code} - {response.text}")
                return False
                
        except Exception as e:
            print(f"❌ Playlist creation error: {str(e)}")
            return False
        
        # Test 2: Get all playlists
        print("\nTest 2: Get all playlists")
        try:
            response = requests.get(f"{self.base_url}/playlists", timeout=10)
            
            if response.status_code == 200:
                result = response.json()
                playlists = result.get('playlists', [])
                print(f"✅ Retrieved {len(playlists)} playlists")
                
                # Verify our created playlist is in the list
                playlist_found = any(p['id'] in self.created_playlists for p in playlists)
                if playlist_found:
                    print("✅ Created playlist found in list")
                else:
                    print("⚠️ Created playlist not found in list")
                    
            else:
                print(f"❌ Get playlists failed: {response.status_code} - {response.text}")
                
        except Exception as e:
            print(f"❌ Get playlists error: {str(e)}")
        
        # Test 3: Update playlist
        if self.created_playlists:
            print("\nTest 3: Update playlist")
            try:
                playlist_id = self.created_playlists[0]
                data = {
                    'name': 'Updated Classic Rock Hits',
                    'song_ids': json.dumps(self.uploaded_songs)  # Add all uploaded songs
                }
                
                response = requests.put(f"{self.base_url}/playlists/{playlist_id}", data=data, timeout=10)
                
                if response.status_code == 200:
                    print("✅ Playlist updated successfully")
                else:
                    print(f"❌ Playlist update failed: {response.status_code} - {response.text}")
                    
            except Exception as e:
                print(f"❌ Playlist update error: {str(e)}")
        
        return True
    
    def test_song_deletion(self):
        """Test song deletion API"""
        print("\n=== Testing Song Deletion API ===")
        
        if not self.uploaded_songs:
            print("❌ No uploaded songs to test deletion")
            return False
        
        # Test 1: Delete valid song
        print("Test 1: Delete valid song")
        try:
            song_id = self.uploaded_songs[-1]  # Delete last uploaded song
            response = requests.delete(f"{self.base_url}/songs/{song_id}", timeout=10)
            
            if response.status_code == 200:
                print("✅ Song deleted successfully")
                self.uploaded_songs.remove(song_id)
            else:
                print(f"❌ Song deletion failed: {response.status_code} - {response.text}")
                return False
                
        except Exception as e:
            print(f"❌ Song deletion error: {str(e)}")
            return False
        
        # Test 2: Delete invalid song ID
        print("\nTest 2: Delete invalid song ID")
        try:
            invalid_id = "invalid-song-id-123"
            response = requests.delete(f"{self.base_url}/songs/{invalid_id}", timeout=10)
            
            if response.status_code == 404:
                print("✅ Invalid song ID correctly rejected")
            else:
                print(f"❌ Invalid song ID not handled: {response.status_code}")
                
        except Exception as e:
            print(f"❌ Invalid song ID deletion test error: {str(e)}")
        
        return True
    
    def test_playlist_deletion(self):
        """Test playlist deletion API"""
        print("\n=== Testing Playlist Deletion API ===")
        
        if not self.created_playlists:
            print("❌ No created playlists to test deletion")
            return False
        
        # Test 1: Delete valid playlist
        print("Test 1: Delete valid playlist")
        try:
            playlist_id = self.created_playlists[-1]  # Delete last created playlist
            response = requests.delete(f"{self.base_url}/playlists/{playlist_id}", timeout=10)
            
            if response.status_code == 200:
                print("✅ Playlist deleted successfully")
                self.created_playlists.remove(playlist_id)
            else:
                print(f"❌ Playlist deletion failed: {response.status_code} - {response.text}")
                return False
                
        except Exception as e:
            print(f"❌ Playlist deletion error: {str(e)}")
            return False
        
        # Test 2: Delete invalid playlist ID
        print("\nTest 2: Delete invalid playlist ID")
        try:
            invalid_id = "invalid-playlist-id-123"
            response = requests.delete(f"{self.base_url}/playlists/{invalid_id}", timeout=10)
            
            if response.status_code == 404:
                print("✅ Invalid playlist ID correctly rejected")
            else:
                print(f"❌ Invalid playlist ID not handled: {response.status_code}")
                
        except Exception as e:
            print(f"❌ Invalid playlist ID deletion test error: {str(e)}")
        
        return True
    
    def cleanup(self):
        """Clean up test data"""
        print("\n=== Cleanup ===")
        
        # Delete remaining uploaded songs
        for song_id in self.uploaded_songs[:]:
            try:
                response = requests.delete(f"{self.base_url}/songs/{song_id}", timeout=10)
                if response.status_code == 200:
                    print(f"✅ Cleaned up song: {song_id}")
                    self.uploaded_songs.remove(song_id)
            except Exception as e:
                print(f"⚠️ Failed to cleanup song {song_id}: {str(e)}")
        
        # Delete remaining playlists
        for playlist_id in self.created_playlists[:]:
            try:
                response = requests.delete(f"{self.base_url}/playlists/{playlist_id}", timeout=10)
                if response.status_code == 200:
                    print(f"✅ Cleaned up playlist: {playlist_id}")
                    self.created_playlists.remove(playlist_id)
            except Exception as e:
                print(f"⚠️ Failed to cleanup playlist {playlist_id}: {str(e)}")
    
    def run_all_tests(self):
        """Run all backend API tests"""
        print("🎵 Starting Music Player Backend API Tests 🎵")
        print(f"Backend URL: {self.base_url}")
        
        test_results = {}
        
        # Run tests in order
        test_results['health_check'] = self.test_health_check()
        test_results['upload_song'] = self.test_upload_song()
        test_results['music_library'] = self.test_music_library()
        test_results['music_streaming'] = self.test_music_streaming()
        test_results['playlist_management'] = self.test_playlist_management()
        test_results['song_deletion'] = self.test_song_deletion()
        test_results['playlist_deletion'] = self.test_playlist_deletion()
        
        # Cleanup
        self.cleanup()
        
        # Summary
        print("\n" + "="*50)
        print("🎵 BACKEND API TEST SUMMARY 🎵")
        print("="*50)
        
        passed = 0
        total = len(test_results)
        
        for test_name, result in test_results.items():
            status = "✅ PASS" if result else "❌ FAIL"
            print(f"{test_name.replace('_', ' ').title()}: {status}")
            if result:
                passed += 1
        
        print(f"\nOverall: {passed}/{total} tests passed")
        
        if passed == total:
            print("🎉 All backend API tests passed!")
            return True
        else:
            print("⚠️ Some backend API tests failed")
            return False

def main():
    """Main test execution"""
    tester = MusicPlayerAPITester()
    success = tester.run_all_tests()
    return success

if __name__ == "__main__":
    success = main()
    exit(0 if success else 1)