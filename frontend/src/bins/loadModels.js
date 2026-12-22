import { GLTFLoader } from "three/examples/jsm/loaders/GLTFLoader.js";
import * as THREE from "three";

let models = null;

// The models made in Blender (tools/blender/build_models.py), downloaded once
export default function loadModels() {
  models = models || new GLTFLoader().loadAsync(`${process.env.PUBLIC_URL}/models/recoin.glb`).then(({ scene }) => {
    scene.traverse((o) => {
      if (!o.isMesh) return;
      if (o.material.transparent) o.material.depthWrite = false; // see through the bottle and the jug
      if (o.material.name === "Cloth") o.material.side = THREE.DoubleSide;
    });
    return scene;
  }).catch((error) => { models = null; throw error; });
  return models;
}
