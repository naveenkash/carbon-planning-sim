// SPDX-License-Identifier: AGPL-3.0-only
// Day and night: the sun, the sky, the lamps and the land around the workshop.
import * as THREE from "three";
import type { Frame } from "../playback.ts";
import { damp, place } from "./maths.ts";
import type { Stage } from "./stage.ts";

const SKY_DAY = { top: new THREE.Color(0x3f86d8), low: new THREE.Color(0xc4def3) };
const SKY_NIGHT = { top: new THREE.Color(0x02040b), low: new THREE.Color(0x111b36) };
const SKY_DUSK = new THREE.Color(0xffa76b);
const MOON = new THREE.Vector3(-12, 30, 14);
const DAY = { sky: new THREE.Color(0xa9cdee), sun: new THREE.Color(0xfff1dd), ground: new THREE.Color(0x4a5a48) };
const NIGHT = { sky: new THREE.Color(0x0a1022), sun: new THREE.Color(0x6f8cff), ground: new THREE.Color(0x0b0f18) };

export class Lighting {
  private sun = new THREE.DirectionalLight(0xffffff, 3);
  private sky = new THREE.HemisphereLight(0xffffff, 0x444444, 0.7);
  private lampLights: THREE.PointLight[] = [];
  private lampGlow: THREE.MeshStandardMaterial | null = null;
  /** Windows and street lights of the surroundings, lit at night. */
  private landGlow: THREE.MeshStandardMaterial[] = [];
  private night = 0;
  private lampsOn = 0;
  private poolGlow: THREE.MeshBasicMaterial | null = null;
  private sunAt = new THREE.Vector3(22, 28, 9);
  private dome: THREE.ShaderMaterial | null = null;
  private stars: THREE.PointsMaterial | null = null;
  private clouds = new THREE.Group();
  private cloudColor = new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 1, flatShading: true, fog: false });

  constructor(private stage: Stage) {
    this.stage.scene.background = DAY.sky.clone();
    this.stage.scene.fog = new THREE.Fog(DAY.sky.clone(), 70, 190);

    this.sun.position.set(22, 28, 9);
    this.sun.castShadow = true;
    this.sun.shadow.mapSize.set(4096, 4096);
    // Wide enough that the nearest trees and neighbours cast shadows too.
    const reach = 46;
    Object.assign(this.sun.shadow.camera, { left: -reach, right: reach, top: reach, bottom: -reach, near: 1, far: 90 });
    this.sun.shadow.bias = -0.0004;
    this.sun.shadow.normalBias = 0.04;
    this.stage.scene.add(this.sun, this.sun.target, this.sky);
  }

  /** Adds the land, trees and buildings around the workshop. Only what is near casts a shadow. */
  addSurroundings(land: THREE.Object3D) {
    if (this.stage.disposed) return;
    for (const part of land.children) {
      const near = part.name.startsWith("env_near");
      const lights = part.name.startsWith("env_lights");
      part.traverse((node) => {
        const mesh = node as THREE.Mesh;
        if (!mesh.isMesh) return;
        // Car glass is see-through: a shadow from it would black out the seats behind.
        const glass = (mesh.material as THREE.Material).transparent;
        mesh.castShadow = near && !glass;
        mesh.receiveShadow = !lights && !glass;
        if (lights) {
          const glow = (mesh.material as THREE.MeshStandardMaterial).clone();
          glow.emissiveIntensity = 0;
          mesh.material = glow;
          this.landGlow.push(glow);
        }
      });
    }
    this.stage.scene.add(land);
  }

  /** Hides the roof, and makes the pool of light each lamp throws on the floor at night. */
  lamps(floor: THREE.Object3D) {
    // Roof beams would hang in mid air once a wall drops, so only their lamps stay.
    const roof = floor.getObjectByName("roof");
    if (roof) roof.visible = false;
    const lamps = floor.getObjectByName("lamps") as THREE.Mesh | undefined;
    if (lamps?.isMesh) {
      this.lampGlow = (lamps.material as THREE.MeshStandardMaterial).clone();
      lamps.material = this.lampGlow;
      lamps.castShadow = false;
      // With the roof hidden the lamp heads would hang in mid air as glowing dots, so they are never drawn:
      // at night the floor shows their light instead.
      lamps.visible = false;
    }
    // A soft pool of warm light on the floor under each lamp, seen only at night.
    const spot = document.createElement("canvas");
    spot.width = spot.height = 128;
    const ink = spot.getContext("2d")!;
    const fade = ink.createRadialGradient(64, 64, 0, 64, 64, 64);
    fade.addColorStop(0, "rgba(255, 226, 180, 1)");
    fade.addColorStop(0.45, "rgba(255, 226, 180, 0.42)");
    fade.addColorStop(1, "rgba(255, 226, 180, 0)");
    ink.fillStyle = fade;
    ink.fillRect(0, 0, 128, 128);
    this.poolGlow = new THREE.MeshBasicMaterial({
      map: new THREE.CanvasTexture(spot),
      transparent: true,
      opacity: 0,
      depthWrite: false,
      blending: THREE.AdditiveBlending
    });
    for (const x of [-6, 6]) {
      for (const y of [-4, 4]) {
        const light = new THREE.PointLight(0xffe9c8, 0, 30, 1.5);
        light.position.copy(place(x, y, 4));
        this.lampLights.push(light);
        this.stage.scene.add(light);
        const pool = new THREE.Mesh(new THREE.CircleGeometry(5.2, 48), this.poolGlow);
        pool.rotation.x = -Math.PI / 2;
        pool.position.copy(place(x, y, 0.02));
        pool.renderOrder = 2;
        this.stage.scene.add(pool);
      }
    }
  }

  buildSky() {
    this.dome = new THREE.ShaderMaterial({
      side: THREE.BackSide,
      depthWrite: false,
      fog: false,
      uniforms: { top: { value: SKY_DAY.top.clone() }, low: { value: SKY_DAY.low.clone() } },
      vertexShader:
        "varying float h; void main() { h = normalize(position).y; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }",
      fragmentShader:
        "uniform vec3 top; uniform vec3 low; varying float h; void main() { gl_FragColor = vec4(mix(low, top, smoothstep(0.0, 0.55, h)), 1.0); }"
    });
    const dome = new THREE.Mesh(new THREE.SphereGeometry(330, 32, 16), this.dome);
    dome.renderOrder = -2;
    this.stage.scene.add(dome);

    const spots = new Float32Array(500 * 3);
    for (let i = 0; i < 500; i++) {
      const around = Math.random() * Math.PI * 2;
      const up = 0.12 + Math.random() * 1.35;
      spots.set(
        [Math.cos(around) * Math.cos(up) * 310, Math.sin(up) * 310, Math.sin(around) * Math.cos(up) * 310],
        i * 3
      );
    }
    const geometry = new THREE.BufferGeometry();
    geometry.setAttribute("position", new THREE.BufferAttribute(spots, 3));
    this.stars = new THREE.PointsMaterial({
      size: 1.8,
      sizeAttenuation: false,
      color: 0xdfe8ff,
      transparent: true,
      opacity: 0,
      fog: false,
      depthWrite: false
    });
    const stars = new THREE.Points(geometry, this.stars);
    stars.renderOrder = -1;
    this.stage.scene.add(stars);

    // Clouds ring the yard, far enough out that the camera never flies through one.
    const puff = new THREE.IcosahedronGeometry(1, 1);
    for (let i = 0; i < 11; i++) {
      const cloud = new THREE.Group();
      const around = (i / 11) * Math.PI * 2 + Math.random() * 0.4;
      const far = 105 + Math.random() * 70;
      cloud.position.set(Math.cos(around) * far, 26 + Math.random() * 26, Math.sin(around) * far);
      const size = 5 + Math.random() * 5;
      for (let k = 0; k < 5; k++) {
        const part = new THREE.Mesh(puff, this.cloudColor);
        part.position.set((k - 2) * size * 0.75, (k % 2) * size * 0.25, (Math.random() - 0.5) * size);
        part.scale.set(size * (1 - Math.abs(k - 2) * 0.18), size * 0.6, size * 0.8);
        cloud.add(part);
      }
      this.clouds.add(cloud);
    }
    this.stage.scene.add(this.clouds);
  }

  light(frame: Frame, dt: number, snap: boolean) {
    this.night = snap ? frame.night : damp(this.night, frame.night, 3, dt);
    const n = this.night;
    // The sun rises on one side of the yard and sets on the other, so shadows turn through the day.
    const arc = THREE.MathUtils.clamp((frame.hour - 5) / 14, 0, 1) * Math.PI;
    const sunGoal = new THREE.Vector3(Math.cos(arc) * 30, 5 + Math.sin(arc) * 27, 11).lerp(MOON, n);
    if (snap) this.sunAt.copy(sunGoal);
    else this.sunAt.lerp(sunGoal, 1 - Math.exp(-1.6 * dt));
    this.sun.position.copy(this.sunAt);
    const dusk =
      Math.max(0, 1 - Math.min(Math.abs(frame.hour - 18.6), Math.abs(frame.hour - 6.4)) / 1.9) * (1 - n * 0.6);
    const low = SKY_DAY.low
      .clone()
      .lerp(SKY_NIGHT.low, n)
      .lerp(SKY_DUSK, dusk * 0.7);
    if (this.dome) {
      (this.dome.uniforms.top!.value as THREE.Color).copy(SKY_DAY.top).lerp(SKY_NIGHT.top, n);
      (this.dome.uniforms.low!.value as THREE.Color).copy(low);
    }
    if (this.stars) this.stars.opacity = Math.max(0, n * 1.4 - 0.4);
    this.cloudColor.color
      .setRGB(1, 1, 1)
      .lerp(SKY_NIGHT.low, n * 0.85)
      .lerp(SKY_DUSK, dusk * 0.35);
    this.clouds.rotation.y += dt * 0.006;
    const sky = (this.stage.scene.background as THREE.Color).copy(low);
    (this.stage.scene.fog as THREE.Fog).color.copy(sky);
    this.sun.color.copy(DAY.sun).lerp(NIGHT.sun, n);
    this.sun.intensity = 3.6 - 3.25 * n;
    this.sky.color.copy(sky);
    this.sky.groundColor.copy(DAY.ground).lerp(NIGHT.ground, n);
    this.sky.intensity = 0.42 - 0.24 * n;
    this.stage.scene.environmentIntensity = 0.38 - 0.26 * n;
    if (this.lampGlow) this.lampGlow.emissiveIntensity = 5 * n;
    for (const glow of this.landGlow) glow.emissiveIntensity = 4 * n;
    // By day the lamps are off, and are not drawn: their beams are hidden with the roof.
    // Nights pass in a moment when the clock runs fast, so the lamps go out quicker than the sky brightens.
    this.lampsOn = snap ? frame.night : damp(this.lampsOn, frame.night, 14, dt);
    if (this.poolGlow) {
      this.poolGlow.opacity = 0.2 * Math.min(n, this.lampsOn);
      this.poolGlow.visible = this.poolGlow.opacity > 0.004;
    }
    for (const light of this.lampLights) light.intensity = 24 * n;
  }
}
