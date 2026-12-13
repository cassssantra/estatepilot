import { useRef } from 'react';
import { Canvas, useFrame } from '@react-three/fiber';
import type { Group } from 'three';

/**
 * One purposeful, restrained 3D scene: an abstract architectural massing model that
 * slowly rotates and eases toward the pointer. This is a real-time R3F scene, not a video.
 * Lazy-loaded by <HeroVisual>; skipped on small screens / reduced motion.
 */
function Massing() {
  const group = useRef<Group>(null);
  useFrame((state, delta) => {
    if (!group.current) return;
    group.current.rotation.y += delta * 0.12;
    const targetX = -state.pointer.y * 0.12;
    group.current.rotation.x += (targetX - group.current.rotation.x) * 0.05;
  });

  const blocks: Array<{ p: [number, number, number]; s: [number, number, number]; c: string }> = [
    { p: [0, 0.9, 0], s: [1.4, 1.8, 1.4], c: '#17283D' },
    { p: [1.2, 0.45, 0.3], s: [1.1, 0.9, 1.2], c: '#0B1728' },
    { p: [-1.15, 0.3, -0.2], s: [1, 0.6, 1.5], c: '#0B1728' },
    { p: [0.2, 2.0, 0.1], s: [0.9, 0.25, 0.9], c: '#C6A66B' },
  ];

  return (
    <group ref={group} position={[0, -0.9, 0]}>
      {blocks.map((b, i) => (
        <mesh key={i} position={b.p}>
          <boxGeometry args={b.s} />
          <meshStandardMaterial color={b.c} metalness={0.35} roughness={0.45} />
        </mesh>
      ))}
      {/* waterline */}
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, -0.01, 0]}>
        <circleGeometry args={[3.4, 64]} />
        <meshStandardMaterial color="#438BFF" transparent opacity={0.18} />
      </mesh>
    </group>
  );
}

export default function HeroScene() {
  return (
    <Canvas
      dpr={[1, 1.5]}
      camera={{ position: [4.2, 2.6, 4.6], fov: 38 }}
      gl={{ antialias: true, powerPreference: 'low-power' }}
      aria-hidden
    >
      <ambientLight intensity={0.6} />
      <directionalLight position={[4, 6, 3]} intensity={1.4} color="#ffd9a3" />
      <directionalLight position={[-4, 2, -3]} intensity={0.5} color="#70D7F2" />
      <Massing />
    </Canvas>
  );
}
