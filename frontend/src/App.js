import React, { useState, useEffect, useRef } from 'react';
import './App.css';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;

function App() {
  const [songs, setSongs] = useState([]);
  const [currentSong, setCurrentSong] = useState(null);
  const [isPlaying, setIsPlaying] = useState(false);
  const [progress, setProgress] = useState(0);
  const [volume, setVolume] = useState(1);
  const [currentTime, setCurrentTime] = useState(0);
  const [duration, setDuration] = useState(0);
  const [showUpload, setShowUpload] = useState(false);
  const [uploadForm, setUploadForm] = useState({ title: '', artist: '', album: '' });
  const [playlists, setPlaylists] = useState([]);
  const [activeView, setActiveView] = useState('library');
  const [searchQuery, setSearchQuery] = useState('');
  const [filteredSongs, setFilteredSongs] = useState([]);
  const [shuffle, setShuffle] = useState(false);
  const [repeat, setRepeat] = useState('off'); // off, one, all
  
  // Equalizer state
  const [showEqualizer, setShowEqualizer] = useState(false);
  const [equalizerBands, setEqualizerBands] = useState([0, 0, 0, 0, 0, 0, 0, 0, 0, 0]);
  const [equalizerPreset, setEqualizerPreset] = useState('flat');
  
  const audioRef = useRef(null);
  const audioContextRef = useRef(null);
  const analyserRef = useRef(null);
  const gainNodeRef = useRef(null);
  const filtersRef = useRef([]);

  // Equalizer presets
  const equalizerPresets = {
    flat: [0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
    rock: [5, 4, -1, -2, -1, 1, 3, 4, 4, 4],
    pop: [-1, 2, 3, 4, 2, 0, -1, -1, -1, -1],
    jazz: [2, 1, 0, 1, -1, -1, 0, 1, 2, 3],
    classical: [3, 2, -1, -2, -1, 0, 1, 2, 3, 4],
    bass: [6, 4, 2, 1, -1, -2, -2, -1, 0, 0],
    electronic: [4, 3, 1, 0, -1, 1, 0, 1, 3, 4]
  };

  useEffect(() => {
    fetchSongs();
    fetchPlaylists();
    setupAudioContext();
  }, []);

  useEffect(() => {
    setFilteredSongs(
      songs.filter(song => 
        song.title.toLowerCase().includes(searchQuery.toLowerCase()) ||
        song.artist.toLowerCase().includes(searchQuery.toLowerCase()) ||
        song.album.toLowerCase().includes(searchQuery.toLowerCase())
      )
    );
  }, [songs, searchQuery]);

  const setupAudioContext = () => {
    if (!audioContextRef.current) {
      audioContextRef.current = new (window.AudioContext || window.webkitAudioContext)();
      analyserRef.current = audioContextRef.current.createAnalyser();
      gainNodeRef.current = audioContextRef.current.createGain();
      
      // Create 10-band equalizer
      const frequencies = [32, 64, 125, 250, 500, 1000, 2000, 4000, 8000, 16000];
      filtersRef.current = frequencies.map(freq => {
        const filter = audioContextRef.current.createBiquadFilter();
        filter.type = 'peaking';
        filter.frequency.value = freq;
        filter.Q.value = 1;
        filter.gain.value = 0;
        return filter;
      });
      
      // Connect filters in series
      let previousNode = gainNodeRef.current;
      filtersRef.current.forEach(filter => {
        previousNode.connect(filter);
        previousNode = filter;
      });
      
      previousNode.connect(analyserRef.current);
      analyserRef.current.connect(audioContextRef.current.destination);
    }
  };

  const connectAudioToContext = () => {
    if (audioRef.current && audioContextRef.current && gainNodeRef.current) {
      const source = audioContextRef.current.createMediaElementSource(audioRef.current);
      source.connect(gainNodeRef.current);
    }
  };

  const fetchSongs = async () => {
    try {
      const response = await fetch(`${BACKEND_URL}/api/songs`);
      const data = await response.json();
      setSongs(data.songs || []);
    } catch (error) {
      console.error('Error fetching songs:', error);
    }
  };

  const fetchPlaylists = async () => {
    try {
      const response = await fetch(`${BACKEND_URL}/api/playlists`);
      const data = await response.json();
      setPlaylists(data.playlists || []);
    } catch (error) {
      console.error('Error fetching playlists:', error);
    }
  };

  const handleFileUpload = async (e) => {
    const file = e.target.files[0];
    if (!file) return;

    const formData = new FormData();
    formData.append('file', file);
    formData.append('title', uploadForm.title || file.name);
    formData.append('artist', uploadForm.artist || 'Unknown Artist');
    formData.append('album', uploadForm.album || 'Unknown Album');

    try {
      const response = await fetch(`${BACKEND_URL}/api/upload-song`, {
        method: 'POST',
        body: formData,
      });
      
      if (response.ok) {
        setUploadForm({ title: '', artist: '', album: '' });
        setShowUpload(false);
        fetchSongs();
      }
    } catch (error) {
      console.error('Error uploading song:', error);
    }
  };

  const playSong = (song) => {
    if (currentSong?.id === song.id && isPlaying) {
      pauseSong();
      return;
    }

    setCurrentSong(song);
    setIsPlaying(true);
    
    if (audioRef.current) {
      audioRef.current.src = `${BACKEND_URL}/api/stream/${song.id}`;
      audioRef.current.play();
      
      if (!audioRef.current.connectedToContext) {
        connectAudioToContext();
        audioRef.current.connectedToContext = true;
      }
    }
  };

  const pauseSong = () => {
    setIsPlaying(false);
    if (audioRef.current) {
      audioRef.current.pause();
    }
  };

  const resumeSong = () => {
    setIsPlaying(true);
    if (audioRef.current) {
      audioRef.current.play();
    }
  };

  const nextSong = () => {
    if (!currentSong) return;
    
    const currentIndex = filteredSongs.findIndex(song => song.id === currentSong.id);
    let nextIndex;
    
    if (shuffle) {
      nextIndex = Math.floor(Math.random() * filteredSongs.length);
    } else {
      nextIndex = (currentIndex + 1) % filteredSongs.length;
    }
    
    playSong(filteredSongs[nextIndex]);
  };

  const previousSong = () => {
    if (!currentSong) return;
    
    const currentIndex = filteredSongs.findIndex(song => song.id === currentSong.id);
    let prevIndex;
    
    if (shuffle) {
      prevIndex = Math.floor(Math.random() * filteredSongs.length);
    } else {
      prevIndex = currentIndex === 0 ? filteredSongs.length - 1 : currentIndex - 1;
    }
    
    playSong(filteredSongs[prevIndex]);
  };

  const handleTimeUpdate = () => {
    if (audioRef.current) {
      setCurrentTime(audioRef.current.currentTime);
      setProgress((audioRef.current.currentTime / audioRef.current.duration) * 100);
    }
  };

  const handleLoadedMetadata = () => {
    if (audioRef.current) {
      setDuration(audioRef.current.duration);
    }
  };

  const handleEnded = () => {
    if (repeat === 'one') {
      audioRef.current.currentTime = 0;
      audioRef.current.play();
    } else if (repeat === 'all' || (!repeat && filteredSongs.length > 1)) {
      nextSong();
    } else {
      setIsPlaying(false);
    }
  };

  const seekTo = (e) => {
    if (audioRef.current) {
      const clickX = e.nativeEvent.offsetX;
      const width = e.target.offsetWidth;
      const newTime = (clickX / width) * duration;
      audioRef.current.currentTime = newTime;
      setCurrentTime(newTime);
    }
  };

  const formatTime = (time) => {
    if (isNaN(time)) return '0:00';
    const minutes = Math.floor(time / 60);
    const seconds = Math.floor(time % 60);
    return `${minutes}:${seconds.toString().padStart(2, '0')}`;
  };

  const applyEqualizerPreset = (preset) => {
    const values = equalizerPresets[preset];
    setEqualizerBands(values);
    setEqualizerPreset(preset);
    updateEqualizerFilters(values);
  };

  const updateEqualizerFilters = (bands) => {
    if (filtersRef.current.length === bands.length) {
      filtersRef.current.forEach((filter, index) => {
        filter.gain.value = bands[index];
      });
    }
  };

  const handleEqualizerChange = (index, value) => {
    const newBands = [...equalizerBands];
    newBands[index] = value;
    setEqualizerBands(newBands);
    updateEqualizerFilters(newBands);
    setEqualizerPreset('custom');
  };

  return (
    <div className="app">
      <audio
        ref={audioRef}
        onTimeUpdate={handleTimeUpdate}
        onLoadedMetadata={handleLoadedMetadata}
        onEnded={handleEnded}
        volume={volume}
      />

      {/* Sidebar */}
      <div className="sidebar">
        <div className="logo">
          <h1>MusicPlayer</h1>
        </div>
        
        <nav className="nav">
          <button 
            className={`nav-item ${activeView === 'library' ? 'active' : ''}`}
            onClick={() => setActiveView('library')}
          >
            📚 Library
          </button>
          <button 
            className={`nav-item ${activeView === 'playlists' ? 'active' : ''}`}
            onClick={() => setActiveView('playlists')}
          >
            📋 Playlists
          </button>
          <button 
            className="nav-item"
            onClick={() => setShowUpload(true)}
          >
            ⬆️ Upload
          </button>
          <button 
            className={`nav-item ${showEqualizer ? 'active' : ''}`}
            onClick={() => setShowEqualizer(!showEqualizer)}
          >
            🎛️ Equalizer
          </button>
        </nav>
      </div>

      {/* Main Content */}
      <div className="main-content">
        <div className="header">
          <div className="search-bar">
            <input
              type="text"
              placeholder="Search songs, artists, albums..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
            />
            <button>🔍</button>
          </div>
        </div>

        {/* Content Area */}
        <div className="content">
          {activeView === 'library' && (
            <div className="library">
              <h2>Music Library</h2>
              <div className="songs-grid">
                {filteredSongs.map(song => (
                  <div key={song.id} className="song-card">
                    <div className="song-artwork">
                      <img src="https://images.unsplash.com/photo-1646614871834-07ca6f701ea8?crop=entropy&cs=srgb&fm=jpg&ixid=M3w3NDk1ODB8MHwxfHNlYXJjaHwxfHxhdWRpbyUyMGludGVyZmFjZXxlbnwwfHx8cHVycGxlfDE3NTQzNTMxMzV8MA&ixlib=rb-4.1.0&q=85" alt="Album" />
                      <button 
                        className="play-btn"
                        onClick={() => playSong(song)}
                      >
                        {currentSong?.id === song.id && isPlaying ? '⏸️' : '▶️'}
                      </button>
                    </div>
                    <div className="song-info">
                      <h3>{song.title}</h3>
                      <p>{song.artist}</p>
                      <p className="album">{song.album}</p>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {activeView === 'playlists' && (
            <div className="playlists">
              <h2>Playlists</h2>
              <div className="playlists-grid">
                {playlists.map(playlist => (
                  <div key={playlist.id} className="playlist-card">
                    <h3>{playlist.name}</h3>
                    <p>{playlist.songs.length} songs</p>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>

        {/* Equalizer */}
        {showEqualizer && (
          <div className="equalizer-panel">
            <h3>Equalizer</h3>
            <div className="equalizer-presets">
              {Object.keys(equalizerPresets).map(preset => (
                <button
                  key={preset}
                  className={`preset-btn ${equalizerPreset === preset ? 'active' : ''}`}
                  onClick={() => applyEqualizerPreset(preset)}
                >
                  {preset.toUpperCase()}
                </button>
              ))}
            </div>
            <div className="equalizer-bands">
              {equalizerBands.map((band, index) => (
                <div key={index} className="eq-band">
                  <input
                    type="range"
                    min="-12"
                    max="12"
                    step="0.5"
                    value={band}
                    onChange={(e) => handleEqualizerChange(index, parseFloat(e.target.value))}
                    className="eq-slider"
                    orient="vertical"
                  />
                  <label>{['32', '64', '125', '250', '500', '1K', '2K', '4K', '8K', '16K'][index]}</label>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>

      {/* Player Controls */}
      <div className="player">
        <div className="player-info">
          {currentSong && (
            <>
              <img src="https://images.pexels.com/photos/7562468/pexels-photo-7562468.jpeg" alt="Now Playing" className="current-artwork" />
              <div className="current-song-info">
                <h4>{currentSong.title}</h4>
                <p>{currentSong.artist}</p>
              </div>
            </>
          )}
        </div>

        <div className="player-controls">
          <div className="control-buttons">
            <button onClick={() => setShuffle(!shuffle)} className={shuffle ? 'active' : ''}>
              🔀
            </button>
            <button onClick={previousSong}>⏮️</button>
            <button 
              className="play-pause-btn"
              onClick={currentSong ? (isPlaying ? pauseSong : resumeSong) : null}
            >
              {isPlaying ? '⏸️' : '▶️'}
            </button>
            <button onClick={nextSong}>⏭️</button>
            <button 
              onClick={() => setRepeat(repeat === 'off' ? 'all' : repeat === 'all' ? 'one' : 'off')}
              className={repeat !== 'off' ? 'active' : ''}
            >
              {repeat === 'one' ? '🔂' : '🔁'}
            </button>
          </div>

          <div className="progress-section">
            <span className="time">{formatTime(currentTime)}</span>
            <div className="progress-bar" onClick={seekTo}>
              <div className="progress-fill" style={{ width: `${progress}%` }}></div>
            </div>
            <span className="time">{formatTime(duration)}</span>
          </div>
        </div>

        <div className="player-volume">
          <span>🔊</span>
          <input
            type="range"
            min="0"
            max="1"
            step="0.1"
            value={volume}
            onChange={(e) => {
              setVolume(e.target.value);
              if (audioRef.current) {
                audioRef.current.volume = e.target.value;
              }
            }}
          />
        </div>
      </div>

      {/* Upload Modal */}
      {showUpload && (
        <div className="modal-overlay">
          <div className="modal">
            <h3>Upload Song</h3>
            <div className="upload-form">
              <input
                type="text"
                placeholder="Song Title"
                value={uploadForm.title}
                onChange={(e) => setUploadForm({...uploadForm, title: e.target.value})}
              />
              <input
                type="text"
                placeholder="Artist"
                value={uploadForm.artist}
                onChange={(e) => setUploadForm({...uploadForm, artist: e.target.value})}
              />
              <input
                type="text"
                placeholder="Album"
                value={uploadForm.album}
                onChange={(e) => setUploadForm({...uploadForm, album: e.target.value})}
              />
              <input
                type="file"
                accept="audio/*"
                onChange={handleFileUpload}
              />
              <div className="modal-buttons">
                <button onClick={() => setShowUpload(false)}>Cancel</button>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

export default App;