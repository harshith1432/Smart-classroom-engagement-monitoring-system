"""
WebRTC Video Stream Handler for Smart Classroom
Provides real-time video streaming with WebRTC for ultra-low latency
"""

from aiortc import RTCPeerConnection, RTCSessionDescription, VideoStreamTrack
from aiortc.contrib.media import MediaRelay
from av import VideoFrame
import asyncio
import cv2
import numpy as np
from typing import Dict, Set
import uuid
import time

# Global storage for peer connections
pcs: Set[RTCPeerConnection] = set()
relay = MediaRelay()


class CameraVideoTrack(VideoStreamTrack):
    """
    Custom video track that streams processed camera frames with face detection
    """
    
    def __init__(self, engine):
        super().__init__()
        self.engine = engine
        self.frame_count = 0
        
    async def recv(self):
        """
        Receive and process the next frame
        Returns VideoFrame for WebRTC transmission
        """
        # Control frame rate
        pts, time_base = await self.next_timestamp()
        
        # Get frame from camera
        if not self.engine or not self.engine.cap or not self.engine.cap.isOpened():
            # Return black frame if camera not available
            img = np.zeros((480, 640, 3), dtype=np.uint8)
        else:
            ret, frame = self.engine.cap.read()
            if not ret:
                img = np.zeros((480, 640, 3), dtype=np.uint8)
            else:
                # Process frame with face detection
                result = self.engine.process_frame(frame)
                if not result.get('skipped', False) and 'frame' in result:
                    img = result['frame']
                else:
                    img = frame
                
                # Convert BGR to RGB for WebRTC
                img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        
        # Create VideoFrame from numpy array
        video_frame = VideoFrame.from_ndarray(img, format="rgb24")
        video_frame.pts = pts
        video_frame.time_base = time_base
        
        self.frame_count += 1
        return video_frame


async def create_peer_connection(engine, offer_sdp: str) -> Dict:
    """
    Create WebRTC peer connection and process offer
    
    Args:
        engine: EngagementEngine instance 
        offer_sdp: SDP offer from client
        
    Returns:
        Dict with answer SDP and connection ID
    """
    pc = RTCPeerConnection()
    pcs.add(pc)
    
    connection_id = str(uuid.uuid4())
    
    @pc.on("connectionstatechange")
    async def on_connectionstatechange():
        print(f"🔗 WebRTC connection state: {pc.connectionState}")
        if pc.connectionState == "failed" or pc.connectionState == "closed":
            await pc.close()
            pcs.discard(pc)
    
    # Create video track
    video_track = CameraVideoTrack(engine)
    pc.addTrack(relay.subscribe(video_track))
    
    # Process offer
    offer = RTCSessionDescription(sdp=offer_sdp, type="offer")
    await pc.setRemoteDescription(offer)
    
    # Create answer
    answer = await pc.createAnswer()
    await pc.setLocalDescription(answer)
    
    return {
        "sdp": pc.localDescription.sdp,
        "type": pc.localDescription.type,
        "connection_id": connection_id
    }


async def cleanup_connections():
    """Close all peer connections"""
    coros = [pc.close() for pc in pcs]
    await asyncio.gather(*coros)
    pcs.clear()
