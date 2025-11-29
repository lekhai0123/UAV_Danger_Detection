import React, { useState, useRef, useEffect, useCallback } from 'react';

const VideoSync = () => {
  // State
  const [videoFile, setVideoFile] = useState(null);
  const [videoUrl, setVideoUrl] = useState(null);
  const [isPlaying, setIsPlaying] = useState(false);
  const [isConnected, setIsConnected] = useState(false);
  const [fps, setFps] = useState(0);
  const [latency, setLatency] = useState(0);
  const [frameCount, setFrameCount] = useState(0);
  const [progress, setProgress] = useState(0);
  const [duration, setDuration] = useState(0);

  // Refs
  const videoRef = useRef(null);
  const canvasRef = useRef(null);
  const detectCanvasRef = useRef(null);
  const wsRef = useRef(null);
  const animationRef = useRef(null);
  const lastFrameTimeRef = useRef(0);
  const frameTimesRef = useRef([]);
  const pendingFrameRef = useRef(false);
  const lastSentTimeRef = useRef(0);

  // WebSocket URL
  const WS_URL = 'ws://localhost:8000/ws/detect_video';

  // Connect to WebSocket
  const connectWebSocket = useCallback(() => {
    if (wsRef.current?.readyState === WebSocket.OPEN) return;

    const ws = new WebSocket(WS_URL);
    ws.binaryType = 'arraybuffer';

    ws.onopen = () => {
      console.log('WebSocket connected');
      setIsConnected(true);
    };

    ws.onclose = () => {
      console.log('WebSocket disconnected');
      setIsConnected(false);
    };

    ws.onerror = (error) => {
      console.error('WebSocket error:', error);
      setIsConnected(false);
    };

    ws.onmessage = (event) => {
      // Calculate latency
      const now = performance.now();
      const lat = now - lastSentTimeRef.current;
      setLatency(Math.round(lat));

      // Update FPS calculation
      frameTimesRef.current.push(now);
      const oneSecondAgo = now - 1000;
      frameTimesRef.current = frameTimesRef.current.filter(t => t > oneSecondAgo);
      setFps(frameTimesRef.current.length);

      // Display received frame
      const blob = new Blob([event.data], { type: 'image/jpeg' });
      const url = URL.createObjectURL(blob);
      
      const img = new Image();
      img.onload = () => {
        const ctx = detectCanvasRef.current?.getContext('2d');
        if (ctx && detectCanvasRef.current) {
          detectCanvasRef.current.width = img.width;
          detectCanvasRef.current.height = img.height;
          ctx.drawImage(img, 0, 0);
        }
        URL.revokeObjectURL(url);
        pendingFrameRef.current = false;
      };
      img.src = url;

      setFrameCount(prev => prev + 1);
    };

    wsRef.current = ws;
  }, []);

  // Disconnect WebSocket
  const disconnectWebSocket = useCallback(() => {
    if (wsRef.current) {
      wsRef.current.close();
      wsRef.current = null;
    }
    setIsConnected(false);
  }, []);

  // Handle file selection
  const handleFileChange = (e) => {
    const file = e.target.files[0];
    if (file && file.type.startsWith('video/')) {
      // Cleanup previous
      if (videoUrl) {
        URL.revokeObjectURL(videoUrl);
      }
      
      setVideoFile(file);
      setVideoUrl(URL.createObjectURL(file));
      setFrameCount(0);
      setProgress(0);
      setIsPlaying(false);
      
      // Reset detection canvas
      const ctx = detectCanvasRef.current?.getContext('2d');
      if (ctx && detectCanvasRef.current) {
        ctx.clearRect(0, 0, detectCanvasRef.current.width, detectCanvasRef.current.height);
      }
    }
  };

  // Capture and send frame
  const captureAndSendFrame = useCallback(() => {
    const video = videoRef.current;
    const canvas = canvasRef.current;
    
    if (!video || !canvas || video.paused || video.ended) return;
    if (!wsRef.current || wsRef.current.readyState !== WebSocket.OPEN) return;
    if (pendingFrameRef.current) return; // Wait for previous frame response

    const ctx = canvas.getContext('2d');
    canvas.width = video.videoWidth;
    canvas.height = video.videoHeight;
    
    // Draw current video frame to canvas
    ctx.drawImage(video, 0, 0);
    
    // Convert to JPEG blob and send
    canvas.toBlob((blob) => {
      if (blob && wsRef.current?.readyState === WebSocket.OPEN) {
        pendingFrameRef.current = true;
        lastSentTimeRef.current = performance.now();
        wsRef.current.send(blob);
      }
    }, 'image/jpeg', 0.85);

    // Update progress
    if (video.duration) {
      setProgress((video.currentTime / video.duration) * 100);
    }
  }, []);

  // Animation loop for capturing frames
  const startFrameLoop = useCallback(() => {
    const loop = () => {
      captureAndSendFrame();
      animationRef.current = requestAnimationFrame(loop);
    };
    animationRef.current = requestAnimationFrame(loop);
  }, [captureAndSendFrame]);

  const stopFrameLoop = useCallback(() => {
    if (animationRef.current) {
      cancelAnimationFrame(animationRef.current);
      animationRef.current = null;
    }
  }, []);

  // Play/Pause control
  const handlePlayPause = useCallback(() => {
    const video = videoRef.current;
    if (!video || !videoUrl) return;

    if (video.paused) {
      // Connect WebSocket if not connected
      if (!isConnected) {
        connectWebSocket();
      }
      video.play();
      setIsPlaying(true);
      startFrameLoop();
    } else {
      video.pause();
      setIsPlaying(false);
      stopFrameLoop();
    }
  }, [videoUrl, isConnected, connectWebSocket, startFrameLoop, stopFrameLoop]);

  // Reset video
  const handleReset = useCallback(() => {
    const video = videoRef.current;
    if (video) {
      video.pause();
      video.currentTime = 0;
    }
    setIsPlaying(false);
    setFrameCount(0);
    setProgress(0);
    stopFrameLoop();
    pendingFrameRef.current = false;
    
    // Clear detection canvas
    const ctx = detectCanvasRef.current?.getContext('2d');
    if (ctx && detectCanvasRef.current) {
      ctx.fillStyle = '#1a1a25';
      ctx.fillRect(0, 0, detectCanvasRef.current.width, detectCanvasRef.current.height);
    }
  }, [stopFrameLoop]);

  // Video ended handler
  useEffect(() => {
    const video = videoRef.current;
    if (!video) return;

    const handleEnded = () => {
      setIsPlaying(false);
      stopFrameLoop();
    };

    video.addEventListener('ended', handleEnded);
    return () => video.removeEventListener('ended', handleEnded);
  }, [stopFrameLoop]);

  // Video metadata loaded
  const handleLoadedMetadata = () => {
    const video = videoRef.current;
    if (video) {
      setDuration(video.duration);
      
      // Set initial size for detection canvas
      if (detectCanvasRef.current) {
        detectCanvasRef.current.width = video.videoWidth;
        detectCanvasRef.current.height = video.videoHeight;
        const ctx = detectCanvasRef.current.getContext('2d');
        ctx.fillStyle = '#1a1a25';
        ctx.fillRect(0, 0, detectCanvasRef.current.width, detectCanvasRef.current.height);
      }
    }
  };

  // Cleanup on unmount
  useEffect(() => {
    return () => {
      stopFrameLoop();
      disconnectWebSocket();
      if (videoUrl) {
        URL.revokeObjectURL(videoUrl);
      }
    };
  }, [stopFrameLoop, disconnectWebSocket, videoUrl]);

  // Format time
  const formatTime = (seconds) => {
    const mins = Math.floor(seconds / 60);
    const secs = Math.floor(seconds % 60);
    return `${mins}:${secs.toString().padStart(2, '0')}`;
  };

  return (
    <div style={styles.container}>
      {/* Header */}
      <header style={styles.header}>
        <div style={styles.logo}>
          <div style={styles.logoIcon}>⚡</div>
          <div>
            <h1 style={styles.title}>YOLO Real-time Detection</h1>
            <p style={styles.subtitle}>Person detection powered by YOLOv12n</p>
          </div>
        </div>
        <div style={styles.connectionStatus}>
          <span style={{
            ...styles.statusDot,
            backgroundColor: isConnected ? '#00ff88' : '#ff4444',
            boxShadow: isConnected ? '0 0 10px #00ff88' : '0 0 10px #ff4444'
          }} />
          <span style={styles.statusText}>
            {isConnected ? 'Connected' : 'Disconnected'}
          </span>
        </div>
      </header>

      {/* Stats Bar */}
      <div style={styles.statsBar}>
        <div style={styles.statItem}>
          <span style={styles.statLabel}>FPS</span>
          <span style={{...styles.statValue, color: fps > 20 ? '#00ff88' : fps > 10 ? '#ffaa00' : '#ff4444'}}>
            {fps}
          </span>
        </div>
        <div style={styles.statItem}>
          <span style={styles.statLabel}>Latency</span>
          <span style={{...styles.statValue, color: latency < 50 ? '#00ff88' : latency < 100 ? '#ffaa00' : '#ff4444'}}>
            {latency}ms
          </span>
        </div>
        <div style={styles.statItem}>
          <span style={styles.statLabel}>Frames</span>
          <span style={styles.statValue}>{frameCount}</span>
        </div>
        <div style={styles.statItem}>
          <span style={styles.statLabel}>Progress</span>
          <span style={styles.statValue}>{progress.toFixed(1)}%</span>
        </div>
      </div>

      {/* Upload Section */}
      {!videoUrl && (
        <div style={styles.uploadSection}>
          <label style={styles.uploadLabel}>
            <input
              type="file"
              accept="video/*"
              onChange={handleFileChange}
              style={styles.fileInput}
            />
            <div style={styles.uploadBox}>
              <div style={styles.uploadIcon}>📹</div>
              <p style={styles.uploadText}>Drop video or click to upload</p>
              <p style={styles.uploadHint}>Supports MP4, WebM, MOV</p>
            </div>
          </label>
        </div>
      )}

      {/* Video Display */}
      {videoUrl && (
        <>
          <div style={styles.videoContainer}>
            {/* Original Video */}
            <div style={styles.videoWrapper}>
              <div style={styles.videoLabel}>
                <span style={styles.labelDot} />
                Original Video
              </div>
              <video
                ref={videoRef}
                src={videoUrl}
                style={styles.video}
                onLoadedMetadata={handleLoadedMetadata}
                muted
                playsInline
              />
            </div>

            {/* Detected Video */}
            <div style={styles.videoWrapper}>
              <div style={{...styles.videoLabel, color: '#00ff88'}}>
                <span style={{...styles.labelDot, backgroundColor: '#00ff88'}} />
                AI Detection
              </div>
              <canvas ref={detectCanvasRef} style={styles.video} />
            </div>
          </div>

          {/* Hidden canvas for frame capture */}
          <canvas ref={canvasRef} style={styles.hiddenCanvas} />

          {/* Progress Bar */}
          <div style={styles.progressContainer}>
            <div style={styles.progressBar}>
              <div 
                style={{
                  ...styles.progressFill,
                  width: `${progress}%`
                }} 
              />
            </div>
            <div style={styles.timeDisplay}>
              <span>{formatTime(videoRef.current?.currentTime || 0)}</span>
              <span>{formatTime(duration)}</span>
            </div>
          </div>

          {/* Controls */}
          <div style={styles.controls}>
            <button
              onClick={handlePlayPause}
              style={{
                ...styles.button,
                ...styles.primaryButton
              }}
            >
              {isPlaying ? '⏸ Pause' : '▶ Play'}
            </button>
            <button
              onClick={handleReset}
              style={styles.button}
            >
              ↺ Reset
            </button>
            <label style={{...styles.button, cursor: 'pointer'}}>
              <input
                type="file"
                accept="video/*"
                onChange={handleFileChange}
                style={styles.fileInput}
              />
              📁 Change Video
            </label>
          </div>
        </>
      )}

      {/* Footer */}
      <footer style={styles.footer}>
        <p>WebSocket: ws://localhost:8000/ws/detect_video</p>
      </footer>
    </div>
  );
};

// Styles
const styles = {
  container: {
    minHeight: '100vh',
    padding: '20px',
    maxWidth: '1400px',
    margin: '0 auto',
  },
  header: {
    display: 'flex',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: '24px',
    padding: '20px 24px',
    background: 'linear-gradient(135deg, rgba(18, 18, 26, 0.9) 0%, rgba(26, 26, 37, 0.9) 100%)',
    borderRadius: '16px',
    border: '1px solid rgba(255, 255, 255, 0.05)',
    boxShadow: '0 4px 30px rgba(0, 0, 0, 0.3)',
  },
  logo: {
    display: 'flex',
    alignItems: 'center',
    gap: '16px',
  },
  logoIcon: {
    fontSize: '32px',
    background: 'linear-gradient(135deg, #00d4ff 0%, #00ff88 100%)',
    borderRadius: '12px',
    padding: '12px',
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'center',
  },
  title: {
    fontSize: '24px',
    fontWeight: '600',
    margin: 0,
    background: 'linear-gradient(90deg, #ffffff 0%, #a0a0b0 100%)',
    WebkitBackgroundClip: 'text',
    WebkitTextFillColor: 'transparent',
  },
  subtitle: {
    fontSize: '14px',
    color: '#606070',
    margin: '4px 0 0 0',
  },
  connectionStatus: {
    display: 'flex',
    alignItems: 'center',
    gap: '8px',
    padding: '8px 16px',
    background: 'rgba(0, 0, 0, 0.3)',
    borderRadius: '20px',
  },
  statusDot: {
    width: '10px',
    height: '10px',
    borderRadius: '50%',
    transition: 'all 0.3s ease',
  },
  statusText: {
    fontSize: '14px',
    fontFamily: '"JetBrains Mono", monospace',
    color: '#a0a0b0',
  },
  statsBar: {
    display: 'flex',
    gap: '16px',
    marginBottom: '24px',
    flexWrap: 'wrap',
  },
  statItem: {
    flex: '1',
    minWidth: '120px',
    padding: '16px 20px',
    background: 'rgba(18, 18, 26, 0.8)',
    borderRadius: '12px',
    border: '1px solid rgba(255, 255, 255, 0.05)',
    display: 'flex',
    flexDirection: 'column',
    gap: '4px',
  },
  statLabel: {
    fontSize: '12px',
    color: '#606070',
    textTransform: 'uppercase',
    letterSpacing: '1px',
  },
  statValue: {
    fontSize: '24px',
    fontWeight: '600',
    fontFamily: '"JetBrains Mono", monospace',
    color: '#00d4ff',
  },
  uploadSection: {
    display: 'flex',
    justifyContent: 'center',
    alignItems: 'center',
    minHeight: '400px',
  },
  uploadLabel: {
    cursor: 'pointer',
    display: 'block',
  },
  fileInput: {
    display: 'none',
  },
  uploadBox: {
    padding: '60px 100px',
    border: '2px dashed rgba(0, 212, 255, 0.3)',
    borderRadius: '20px',
    background: 'rgba(18, 18, 26, 0.5)',
    textAlign: 'center',
    transition: 'all 0.3s ease',
  },
  uploadIcon: {
    fontSize: '64px',
    marginBottom: '16px',
  },
  uploadText: {
    fontSize: '18px',
    color: '#ffffff',
    marginBottom: '8px',
  },
  uploadHint: {
    fontSize: '14px',
    color: '#606070',
  },
  videoContainer: {
    display: 'grid',
    gridTemplateColumns: 'repeat(auto-fit, minmax(400px, 1fr))',
    gap: '24px',
    marginBottom: '24px',
  },
  videoWrapper: {
    position: 'relative',
    background: 'rgba(18, 18, 26, 0.8)',
    borderRadius: '16px',
    overflow: 'hidden',
    border: '1px solid rgba(255, 255, 255, 0.05)',
  },
  videoLabel: {
    position: 'absolute',
    top: '12px',
    left: '12px',
    padding: '6px 12px',
    background: 'rgba(0, 0, 0, 0.7)',
    borderRadius: '8px',
    fontSize: '12px',
    fontWeight: '500',
    color: '#00d4ff',
    display: 'flex',
    alignItems: 'center',
    gap: '8px',
    zIndex: 10,
    backdropFilter: 'blur(10px)',
  },
  labelDot: {
    width: '8px',
    height: '8px',
    borderRadius: '50%',
    backgroundColor: '#00d4ff',
  },
  video: {
    width: '100%',
    height: 'auto',
    display: 'block',
    backgroundColor: '#1a1a25',
  },
  hiddenCanvas: {
    display: 'none',
  },
  progressContainer: {
    marginBottom: '24px',
  },
  progressBar: {
    height: '6px',
    background: 'rgba(255, 255, 255, 0.1)',
    borderRadius: '3px',
    overflow: 'hidden',
    marginBottom: '8px',
  },
  progressFill: {
    height: '100%',
    background: 'linear-gradient(90deg, #00d4ff 0%, #00ff88 100%)',
    borderRadius: '3px',
    transition: 'width 0.1s linear',
  },
  timeDisplay: {
    display: 'flex',
    justifyContent: 'space-between',
    fontSize: '12px',
    fontFamily: '"JetBrains Mono", monospace',
    color: '#606070',
  },
  controls: {
    display: 'flex',
    gap: '12px',
    justifyContent: 'center',
    flexWrap: 'wrap',
  },
  button: {
    padding: '12px 24px',
    fontSize: '14px',
    fontWeight: '500',
    fontFamily: '"Outfit", sans-serif',
    border: '1px solid rgba(255, 255, 255, 0.1)',
    borderRadius: '10px',
    background: 'rgba(26, 26, 37, 0.8)',
    color: '#ffffff',
    cursor: 'pointer',
    transition: 'all 0.2s ease',
    display: 'flex',
    alignItems: 'center',
    gap: '8px',
  },
  primaryButton: {
    background: 'linear-gradient(135deg, #00d4ff 0%, #00a8cc 100%)',
    border: 'none',
    color: '#000000',
    fontWeight: '600',
  },
  footer: {
    marginTop: '40px',
    padding: '20px',
    textAlign: 'center',
    borderTop: '1px solid rgba(255, 255, 255, 0.05)',
  },
};

export default VideoSync;

