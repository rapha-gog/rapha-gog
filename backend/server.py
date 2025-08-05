from fastapi import FastAPI, File, UploadFile, HTTPException, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from fastapi.staticfiles import StaticFiles
import os
import json
import uuid
from typing import List, Optional
import io
from pydantic import BaseModel
from pymongo import MongoClient
import base64
from pathlib import Path

# MongoDB setup
MONGO_URL = os.environ.get('MONGO_URL', 'mongodb://localhost:27017')
DB_NAME = os.environ.get('DB_NAME', 'test_database')

client = MongoClient(MONGO_URL)
db = client[DB_NAME]
songs_collection = db.songs
playlists_collection = db.playlists

app = FastAPI()

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Create uploads directory if it doesn't exist
UPLOAD_DIR = "/app/uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)

# Mount static files
app.mount("/static", StaticFiles(directory=UPLOAD_DIR), name="static")

# Pydantic models
class Song(BaseModel):
    id: str
    title: str
    artist: str
    album: str
    duration: Optional[float] = None
    filename: str
    file_size: int
    uploaded_at: str

class Playlist(BaseModel):
    id: str
    name: str
    songs: List[str]
    created_at: str

class EqualizerSettings(BaseModel):
    preset: str
    bands: List[float]  # 10-band equalizer values

# Audio file streaming
def iterfile(file_path: str, chunk_size: int = 8192):
    with open(file_path, "rb") as file:
        while chunk := file.read(chunk_size):
            yield chunk

@app.get("/api/health")
async def health_check():
    return {"status": "healthy"}

@app.post("/api/upload-song")
async def upload_song(
    file: UploadFile = File(...),
    title: str = Form(...),
    artist: str = Form(...),
    album: str = Form(...)
):
    try:
        # Validate file type
        if not file.content_type.startswith('audio/'):
            raise HTTPException(status_code=400, detail="File must be an audio file")
        
        # Generate unique filename
        file_extension = os.path.splitext(file.filename)[1]
        unique_filename = f"{uuid.uuid4()}{file_extension}"
        file_path = os.path.join(UPLOAD_DIR, unique_filename)
        
        # Save file
        content = await file.read()
        with open(file_path, "wb") as f:
            f.write(content)
        
        # Create song document
        song_id = str(uuid.uuid4())
        song_data = {
            "id": song_id,
            "title": title,
            "artist": artist,
            "album": album,
            "filename": unique_filename,
            "file_size": len(content),
            "uploaded_at": str(uuid.uuid4()),
            "duration": None  # Could be extracted with audio libraries
        }
        
        # Save to database
        songs_collection.insert_one(song_data.copy())
        
        # Return song data without MongoDB ObjectId
        return {"message": "Song uploaded successfully", "song": song_data}
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/songs")
async def get_songs():
    try:
        songs = list(songs_collection.find({}, {"_id": 0}))
        return {"songs": songs}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/stream/{song_id}")
async def stream_song(song_id: str):
    try:
        song = songs_collection.find_one({"id": song_id}, {"_id": 0})
        if not song:
            raise HTTPException(status_code=404, detail="Song not found")
        
        file_path = os.path.join(UPLOAD_DIR, song["filename"])
        if not os.path.exists(file_path):
            raise HTTPException(status_code=404, detail="Audio file not found")
        
        return StreamingResponse(
            iterfile(file_path),
            media_type="audio/mpeg",
            headers={"Accept-Ranges": "bytes"}
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.delete("/api/songs/{song_id}")
async def delete_song(song_id: str):
    try:
        song = songs_collection.find_one({"id": song_id}, {"_id": 0})
        if not song:
            raise HTTPException(status_code=404, detail="Song not found")
        
        # Delete file
        file_path = os.path.join(UPLOAD_DIR, song["filename"])
        if os.path.exists(file_path):
            os.remove(file_path)
        
        # Delete from database
        songs_collection.delete_one({"id": song_id})
        
        return {"message": "Song deleted successfully"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/playlists")
async def create_playlist(name: str = Form(...), song_ids: str = Form("[]")):
    try:
        playlist_id = str(uuid.uuid4())
        song_list = json.loads(song_ids) if song_ids else []
        
        playlist_data = {
            "id": playlist_id,
            "name": name,
            "songs": song_list,
            "created_at": str(uuid.uuid4())
        }
        
        playlists_collection.insert_one(playlist_data.copy())
        # Return playlist data without MongoDB ObjectId
        return {"message": "Playlist created successfully", "playlist": playlist_data}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/playlists")
async def get_playlists():
    try:
        playlists = list(playlists_collection.find({}, {"_id": 0}))
        return {"playlists": playlists}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.put("/api/playlists/{playlist_id}")
async def update_playlist(playlist_id: str, name: str = Form(...), song_ids: str = Form("[]")):
    try:
        song_list = json.loads(song_ids) if song_ids else []
        
        result = playlists_collection.update_one(
            {"id": playlist_id},
            {"$set": {"name": name, "songs": song_list}}
        )
        
        if result.modified_count == 0:
            raise HTTPException(status_code=404, detail="Playlist not found")
        
        return {"message": "Playlist updated successfully"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.delete("/api/playlists/{playlist_id}")
async def delete_playlist(playlist_id: str):
    try:
        result = playlists_collection.delete_one({"id": playlist_id})
        if result.deleted_count == 0:
            raise HTTPException(status_code=404, detail="Playlist not found")
        
        return {"message": "Playlist deleted successfully"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# Search songs
@app.get("/api/search")
async def search_songs(q: str):
    try:
        search_regex = {"$regex": q, "$options": "i"}
        songs = list(songs_collection.find({
            "$or": [
                {"title": search_regex},
                {"artist": search_regex},
                {"album": search_regex}
            ]
        }, {"_id": 0}))
        
        return {"songs": songs}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)