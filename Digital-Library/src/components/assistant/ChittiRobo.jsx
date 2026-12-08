
'use client';

import { Suspense, useState } from 'react';
import { Canvas } from '@react-three/fiber';
import { OrbitControls, useGLTF } from '@react-three/drei';
import ChatBot from '@/components/assistant/ChatBot';
import ErrorBoundary from '@/components/SharedErrorBoundary';

function ChittiRoboModel({ onClick }) {
  const gltf = useGLTF('/Chitti.glb');

  const handleDoubleClick = (event) => {
    event.stopPropagation();
    console.log('Robot double-clicked!'); // Debug log
    onClick();
  };

  return (
    <primitive
      object={gltf.scene}
      scale={2}
      onDoubleClick={handleDoubleClick}
      style={{ cursor: 'pointer' }}
    />
  );
}

// Preload the 3D model to avoid loading errors
useGLTF.preload('/Chitti.glb');

export default function ChittiRobo({ showFloatingButton = true, signedIn = false }) {
  const [isChatBotOpen, setIsChatBotOpen] = useState(false);

  const handleRobotDoubleClick = () => {
    setIsChatBotOpen(true);
  };

  const handleCloseChatBot = () => {
    setIsChatBotOpen(false);
  };

  const handleToggleChatBot = () => {
    setIsChatBotOpen(!isChatBotOpen);
  };

  return (
    <>
      <ErrorBoundary>
        <div className="chitti-robo-container">
          <Canvas
            camera={{ position: [0, 1, 5], fov: 50 }}
            onError={(error) => console.error('Canvas error:', error)}
          >
            <ambientLight intensity={0.7} />
            <directionalLight position={[10, 10, 5]} intensity={1} />
            <Suspense fallback={null}>
              <ChittiRoboModel onClick={handleRobotDoubleClick} />
            </Suspense>
            <OrbitControls enableZoom={true} enablePan={false} />
          </Canvas>

          {/* Animated text elements */}
          <div className="animated-text-container">
            <div className="animated-text text-1">AI Assistant Chitti</div>

            <div className="animated-text text-3">Ask anything</div>

          </div>
        </div>
      </ErrorBoundary>

      <ChatBot
        isOpen={isChatBotOpen}
        onClose={handleCloseChatBot}
        onToggle={handleToggleChatBot}
        showFloatingButton={showFloatingButton}
        signedIn={signedIn}
      />
    </>
  );
}
