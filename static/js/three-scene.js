/**
 * DuoQuest - AAA Grand Throne Hall 3D Engine
 * Features:
 * - Monumental gothic cathedral architecture with ribbed vaulting & gothic arches
 * - Stained glass rose window with volumetric god-rays
 * - 5-tiered imperial dais and sculpted royal throne with dragon wings & ruby velvet
 * - 12 architectural pedestals with rotating runic rings, particle halos, and roman numerals
 * - 12 high-fidelity procedural PBR artifacts (swords, crowns, orbs, crystals, chalices)
 * - Mystical shrouded locked pedestals with floating arcane padlock runes
 * - 650 ambient floating golden motes and flickering wall sconces
 * - Full Cyberpunk Neo transformation (mirrored cyber-grid, neon light tubes, lasers)
 * - Cinematic camera flythrough tour and smooth raycaster inspect
 */

class ThroneHallEngine {
  constructor(canvasContainerId, onPedestalClick) {
    this.container = document.getElementById(canvasContainerId);
    this.onPedestalClick = onPedestalClick || (() => {});
    this.pedestalsData = [];
    this.theme = 'gothic'; // 'gothic', 'celestial', 'cyberpunk', 'imperial'
    this.pedestalSkin = 'classic'; // 'classic', 'obsidian', 'neon', 'dragon'
    this.particlesSkin = 'gold'; // 'gold', 'soul_flame', 'cyber_matrix'
    this.showAllUnlocked = false;
    
    this.pedestalMeshes = [];
    this.trophyMeshes = [];
    this.torches = [];
    this.neonElements = [];
    this.godRays = [];

    this.animatingCamera = false;
    this.targetCameraPos = null;
    this.targetControlsTarget = null;
    this.cameraLerpSpeed = 0.055;

    this.isCinematicTour = false;
    this.tourProgress = 0;

    this.mouse = new THREE.Vector2();
    this.raycaster = new THREE.Raycaster();
    this.hoveredPedestal = null;

    this.init();
  }

  init() {
    this.scene = new THREE.Scene();
    this.scene.background = new THREE.Color(0x141924);
    this.scene.fog = new THREE.FogExp2(0x161c28, 0.008); // Soft atmospheric fog

    const width = this.container.clientWidth;
    const height = this.container.clientHeight;

    this.camera = new THREE.PerspectiveCamera(46, width / height, 0.1, 140);
    this.camera.position.set(0, 4.2, 13.5); // Optimal view of both pedestal rows

    this.renderer = new THREE.WebGLRenderer({
      antialias: true,
      powerPreference: 'high-performance',
      stencil: false
    });
    this.renderer.setSize(width, height);
    this.renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    this.renderer.shadowMap.enabled = true;
    this.renderer.shadowMap.type = THREE.PCFSoftShadowMap;
    this.renderer.toneMapping = THREE.ACESFilmicToneMapping;
    this.renderer.toneMappingExposure = 1.12;
    this.container.appendChild(this.renderer.domElement);

    // Orbit Controls
    this.controls = new THREE.OrbitControls(this.camera, this.renderer.domElement);
    this.controls.enableDamping = true;
    this.controls.dampingFactor = 0.05;
    this.controls.maxPolarAngle = Math.PI / 2 - 0.03;
    this.controls.minDistance = 1.5;
    this.controls.maxDistance = 35;
    this.controls.target.set(0, 2.0, 0); // Focus at center of pedestal gallery
    this.controls.update();

    // Scene Construction
    this.setupLighting();
    this.buildCathedralArchitecture();
    this.buildImperialThrone();
    this.buildVolumetricGodRays();
    this.buildAmbientDust();

    // Event Listeners
    window.addEventListener('resize', this.onWindowResize.bind(this));
    this.renderer.domElement.addEventListener('pointermove', this.onPointerMove.bind(this));
    this.renderer.domElement.addEventListener('click', this.onClick.bind(this));

    this.clock = new THREE.Clock();
    this.animate();
  }

  setupLighting() {
    this.lightsGroup = new THREE.Group();
    this.scene.add(this.lightsGroup);

    // Deep Gothic Ambient
    this.ambientLight = new THREE.AmbientLight(0x1a2233, 0.85);
    this.lightsGroup.add(this.ambientLight);

    // Cool High Moonlight through Rose Window
    this.moonLight = new THREE.DirectionalLight(0xa5c4f5, 1.4);
    this.moonLight.position.set(0, 18, -20);
    this.moonLight.target.position.set(0, 0, 5);
    this.scene.add(this.moonLight.target);
    this.moonLight.castShadow = true;
    this.moonLight.shadow.mapSize.width = 2048;
    this.moonLight.shadow.mapSize.height = 2048;
    this.moonLight.shadow.camera.near = 1;
    this.moonLight.shadow.camera.far = 50;
    this.moonLight.shadow.camera.left = -16;
    this.moonLight.shadow.camera.right = 16;
    this.moonLight.shadow.camera.top = 22;
    this.moonLight.shadow.camera.bottom = -15;
    this.lightsGroup.add(this.moonLight);

    // Golden Throne Overhead Spotlight
    this.throneSpot = new THREE.SpotLight(0xd4b083, 3.6, 30, Math.PI / 3.8, 0.4, 1.1);
    this.throneSpot.position.set(0, 13, -7);
    this.throneSpot.target.position.set(0, 2.5, -14);
    this.scene.add(this.throneSpot.target);
    this.lightsGroup.add(this.throneSpot);
  }

  buildCathedralArchitecture() {
    this.archGroup = new THREE.Group();
    this.scene.add(this.archGroup);

    // --- MATTE SLATE MARBLE FLOOR WITH WARM CHAMPAGNE EMBROIDERY ---
    const floorGeo = new THREE.PlaneGeometry(28, 56, 32, 32);

    // Procedural Marble Texture via Canvas
    const canvas = document.createElement('canvas');
    canvas.width = 1024;
    canvas.height = 1024;
    const ctx = canvas.getContext('2d');
    
    // Soft twilight slate background
    ctx.fillStyle = '#151a25';
    ctx.fillRect(0, 0, 1024, 1024);

    // Symmetrical diamond marble slabs
    ctx.strokeStyle = '#222a3b';
    ctx.lineWidth = 3;
    const tileSize = 64;
    for (let x = 0; x < 1024; x += tileSize) {
      for (let y = 0; y < 1024; y += tileSize) {
        ctx.strokeRect(x, y, tileSize, tileSize);
      }
    }

    // Central Royal Velvet & Champagne Runner
    ctx.fillStyle = '#2d1a24'; // Soft muted burgundy-plum velvet
    ctx.fillRect(384, 0, 256, 1024);

    // Warm Champagne Embroidery borders
    ctx.strokeStyle = '#c29865';
    ctx.lineWidth = 4;
    ctx.beginPath();
    ctx.moveTo(384, 0); ctx.lineTo(384, 1024);
    ctx.moveTo(640, 0); ctx.lineTo(640, 1024);
    ctx.stroke();

    // Inner filigree pattern
    ctx.strokeStyle = 'rgba(212, 176, 131, 0.32)';
    ctx.lineWidth = 2;
    for (let y = 32; y < 1024; y += 64) {
      ctx.strokeRect(416, y, 192, 32);
    }

    const floorTexture = new THREE.CanvasTexture(canvas);
    floorTexture.wrapS = THREE.RepeatWrapping;
    floorTexture.wrapT = THREE.RepeatWrapping;
    floorTexture.repeat.set(2, 4);

    this.floorMat = new THREE.MeshStandardMaterial({
      map: floorTexture,
      roughness: 0.16,
      metalness: 0.65,
      color: 0xc8d5ea
    });

    this.floorMesh = new THREE.Mesh(floorGeo, this.floorMat);
    this.floorMesh.rotation.x = -Math.PI / 2;
    this.floorMesh.receiveShadow = true;
    this.archGroup.add(this.floorMesh);

    // Center 3D Velvet Runner Plate (Physical elevation for gloss)
    const carpetGeo = new THREE.PlaneGeometry(4.2, 54);
    this.carpetMat = new THREE.MeshStandardMaterial({
      color: 0x4a0e1f,
      roughness: 0.5,
      metalness: 0.25,
      emissive: 0x831843,
      emissiveIntensity: 0.12
    });
    this.carpetMesh = new THREE.Mesh(carpetGeo, this.carpetMat);
    this.carpetMesh.rotation.x = -Math.PI / 2;
    this.carpetMesh.position.set(0, 0.02, 0);
    this.carpetMesh.receiveShadow = true;
    this.archGroup.add(this.carpetMesh);

    // --- CATHEDRAL COLONNADE (14 COMPOSITE PILLARS WITH ARCADES) ---
    this.buildCathedralPillars();

    // --- RIBBED VAULTED CEILING ---
    this.buildVaultedCeiling();

    // --- REAR SANCTUARY WALL WITH ROSE WINDOW ---
    this.buildRoseWindowWall();
  }

  buildCathedralPillars() {
    const pillarMat = new THREE.MeshStandardMaterial({
      color: 0x111622,
      roughness: 0.42,
      metalness: 0.38
    });
    const goldTrim = new THREE.MeshStandardMaterial({
      color: 0xf59e0b,
      roughness: 0.18,
      metalness: 0.95
    });

    const zPositions = [-13, -9, -5, -1, 3, 7, 11];
    const xOffsets = [-8.8, 8.8];

    xOffsets.forEach(x => {
      zPositions.forEach((z, idx) => {
        const pillar = new THREE.Group();
        pillar.position.set(x, 0, z);

        // Tiered Base
        const b1 = new THREE.Mesh(new THREE.CylinderGeometry(1.2, 1.45, 0.5, 8), pillarMat);
        b1.position.y = 0.25;
        b1.castShadow = true;
        const b2 = new THREE.Mesh(new THREE.CylinderGeometry(0.95, 1.2, 0.4, 8), pillarMat);
        b2.position.y = 0.7;
        pillar.add(b1, b2);

        // Fluted Composite Shaft
        const shaft = new THREE.Mesh(new THREE.CylinderGeometry(0.72, 0.75, 9.2, 16), pillarMat);
        shaft.position.y = 5.5;
        shaft.castShadow = true;
        pillar.add(shaft);

        // Gold Filigree Accent Rings
        const r1 = new THREE.Mesh(new THREE.TorusGeometry(0.82, 0.06, 8, 20), goldTrim);
        r1.rotation.x = Math.PI / 2;
        r1.position.y = 1.0;
        const r2 = new THREE.Mesh(new THREE.TorusGeometry(0.82, 0.06, 8, 20), goldTrim);
        r2.rotation.x = Math.PI / 2;
        r2.position.y = 9.8;
        pillar.add(r1, r2);

        // Sculpted Capital
        const cap = new THREE.Mesh(new THREE.CylinderGeometry(1.35, 0.78, 0.9, 8), pillarMat);
        cap.position.y = 10.45;
        pillar.add(cap);

        // Torch Wall Sconce facing aisle
        const sconceDir = x < 0 ? 1 : -1;
        const sconce = new THREE.Group();
        sconce.position.set(sconceDir * 0.85, 4.6, 0);

        // Metal dragon/gargoyle bracket
        const bracket = new THREE.Mesh(new THREE.BoxGeometry(0.12, 0.6, 0.12), goldTrim);
        bracket.rotation.z = (Math.PI / 4) * sconceDir;
        sconce.add(bracket);

        // Fire Bowl
        const bowl = new THREE.Mesh(new THREE.CylinderGeometry(0.24, 0.12, 0.25, 8), goldTrim);
        bowl.position.set(sconceDir * 0.35, 0.4, 0);
        sconce.add(bowl);

        // Roaring Fire Light
        const fireLight = new THREE.PointLight(0xfb923c, 1.7, 8.5, 1.4);
        fireLight.position.set(sconceDir * 0.35, 0.6, 0);
        sconce.add(fireLight);

        // Fire Flame Particle Core
        const flameCore = new THREE.Mesh(
          new THREE.SphereGeometry(0.14, 8, 8),
          new THREE.MeshBasicMaterial({ color: 0xfef08a })
        );
        flameCore.position.set(sconceDir * 0.35, 0.6, 0);
        sconce.add(flameCore);

        pillar.add(sconce);
        this.torches.push({ light: fireLight, mesh: flameCore, posX: x });

        // Cyberpunk Vertical Neon Tube (toggled in PRO)
        const neonTube = new THREE.Mesh(
          new THREE.BoxGeometry(0.08, 8.5, 0.08),
          new THREE.MeshBasicMaterial({
            color: x < 0 ? 0x00f0ff : 0xd946ef,
            visible: false
          })
        );
        neonTube.position.set(sconceDir * 0.78, 5.5, 0);
        pillar.add(neonTube);
        this.neonElements.push(neonTube);

        this.archGroup.add(pillar);
      });
    });
  }

  buildVaultedCeiling() {
    const vaultMat = new THREE.MeshStandardMaterial({
      color: 0x0c0f18,
      roughness: 0.6,
      metalness: 0.25
    });
    const ribMat = new THREE.MeshStandardMaterial({
      color: 0xf59e0b,
      roughness: 0.25,
      metalness: 0.9
    });

    // Vaulted Arches across the ceiling ribs
    const zList = [-13, -9, -5, -1, 3, 7, 11];
    zList.forEach(z => {
      const arch = new THREE.Mesh(
        new THREE.TorusGeometry(8.8, 0.35, 12, 32, Math.PI),
        vaultMat
      );
      arch.position.set(0, 10.8, z);
      this.archGroup.add(arch);

      // Gold rib center keystone
      const keystone = new THREE.Mesh(new THREE.BoxGeometry(0.9, 0.7, 0.7), ribMat);
      keystone.position.set(0, 19.6, z);
      this.archGroup.add(keystone);
    });

    // Outer Side Walls
    const wallL = new THREE.Mesh(
      new THREE.BoxGeometry(1.0, 14, 56),
      vaultMat
    );
    wallL.position.set(-11, 7, 0);
    const wallR = new THREE.Mesh(
      new THREE.BoxGeometry(1.0, 14, 56),
      vaultMat
    );
    wallR.position.set(11, 7, 0);
    this.archGroup.add(wallL, wallR);
  }

  buildRoseWindowWall() {
    const wallMat = new THREE.MeshStandardMaterial({ color: 0x080a12, roughness: 0.8, metalness: 0.2 });
    const goldPBR = new THREE.MeshStandardMaterial({ color: 0xf59e0b, roughness: 0.2, metalness: 0.95 });

    // Monumental Back Sanctuary Wall
    const backWall = new THREE.Mesh(new THREE.BoxGeometry(26, 22, 1.5), wallMat);
    backWall.position.set(0, 11, -17.5);
    backWall.receiveShadow = true;
    this.archGroup.add(backWall);

    // Majestic Rose Window (8m Diameter Gothic Tracery)
    const roseGroup = new THREE.Group();
    roseGroup.position.set(0, 11.5, -16.6);

    const outerRim = new THREE.Mesh(new THREE.TorusGeometry(4.2, 0.38, 16, 40), goldPBR);
    roseGroup.add(outerRim);

    // Stained Glass Translucent Sacred Plate
    this.stainedGlassMat = new THREE.MeshBasicMaterial({
      color: 0x2563eb,
      transparent: true,
      opacity: 0.75
    });
    const glassPlate = new THREE.Mesh(new THREE.CircleGeometry(4.0, 32), this.stainedGlassMat);
    roseGroup.add(glassPlate);

    // Gothic Petals / Spokes
    for (let i = 0; i < 12; i++) {
      const angle = (i / 12) * Math.PI * 2;
      const spoke = new THREE.Mesh(new THREE.BoxGeometry(0.14, 3.8, 0.15), goldPBR);
      spoke.position.set(Math.cos(angle) * 1.9, Math.sin(angle) * 1.9, 0.05);
      spoke.rotation.z = angle + Math.PI / 2;
      roseGroup.add(spoke);
    }

    this.archGroup.add(roseGroup);
  }

  buildImperialThrone() {
    this.throneGroup = new THREE.Group();
    this.throneGroup.position.set(0, 0, -14.2);

    const obsidianPBR = new THREE.MeshStandardMaterial({
      color: 0x090b10,
      roughness: 0.15,
      metalness: 0.92
    });

    const imperialGoldPBR = new THREE.MeshStandardMaterial({
      color: 0xf59e0b,
      roughness: 0.15,
      metalness: 0.98,
      emissive: 0xb45309,
      emissiveIntensity: 0.2
    });

    const rubyVelvetPBR = new THREE.MeshStandardMaterial({
      color: 0x881337,
      roughness: 0.65,
      metalness: 0.15,
      emissive: 0x4c0519,
      emissiveIntensity: 0.2
    });

    // --- 5-TIERED IMPERIAL DAIS (STEPS TO THE THRONE) ---
    const stepCount = 5;
    const maxW = 14;
    const maxD = 8;
    for (let s = 0; s < stepCount; s++) {
      const w = maxW - s * 1.8;
      const d = maxD - s * 1.1;
      const h = 0.38;
      const y = s * h + h / 2;
      const step = new THREE.Mesh(
        new THREE.BoxGeometry(w, h, d),
        obsidianPBR
      );
      step.position.set(0, y, -s * 0.2);
      step.receiveShadow = true;
      step.castShadow = true;
      this.throneGroup.add(step);

      // Gold step border trim
      const trim = new THREE.Mesh(new THREE.BoxGeometry(w + 0.1, 0.06, d + 0.1), imperialGoldPBR);
      trim.position.set(0, y + h / 2 + 0.02, -s * 0.2);
      this.throneGroup.add(trim);
    }

    const daisTopY = stepCount * 0.38; // ~ 1.9

    // --- MONUMENTAL IMPERIAL THRONE ---
    const seatBase = new THREE.Mesh(new THREE.BoxGeometry(3.6, 0.5, 2.8), obsidianPBR);
    seatBase.position.set(0, daisTopY + 0.25, 0);
    seatBase.castShadow = true;
    this.throneGroup.add(seatBase);

    // Ruby Velvet Cushions
    const seatCushion = new THREE.Mesh(new THREE.BoxGeometry(2.4, 0.35, 2.0), rubyVelvetPBR);
    seatCushion.position.set(0, daisTopY + 0.65, 0.15);
    const backCushion = new THREE.Mesh(new THREE.BoxGeometry(2.2, 3.2, 0.25), rubyVelvetPBR);
    backCushion.position.set(0, daisTopY + 2.3, -0.75);
    this.throneGroup.add(seatCushion, backCushion);

    // Sculpted Armrests with Golden Lions
    [-1.3, 1.3].forEach(x => {
      const arm = new THREE.Mesh(new THREE.BoxGeometry(0.42, 0.85, 2.1), obsidianPBR);
      arm.position.set(x, daisTopY + 0.85, 0.15);
      arm.castShadow = true;

      const lionCap = new THREE.Mesh(new THREE.SphereGeometry(0.28, 12, 12), imperialGoldPBR);
      lionCap.position.set(x, daisTopY + 1.3, 1.1);
      lionCap.scale.set(1, 1.2, 1.3);

      this.throneGroup.add(arm, lionCap);
    });

    // Massive Spiked Dragon-Wing Gothic Backrest
    const backPanel = new THREE.Mesh(new THREE.BoxGeometry(2.8, 4.4, 0.45), obsidianPBR);
    backPanel.position.set(0, daisTopY + 2.6, -0.9);
    backPanel.castShadow = true;
    this.throneGroup.add(backPanel);

    // Imperial Golden Crown & Dragon Fins on Crest
    const crownCrest = new THREE.Mesh(new THREE.ConeGeometry(0.65, 1.4, 6), imperialGoldPBR);
    crownCrest.position.set(0, daisTopY + 5.2, -0.9);
    
    // Glowing Imperial Ruby in Throne Crest
    const crownRuby = new THREE.Mesh(
      new THREE.SphereGeometry(0.25, 12, 12),
      new THREE.MeshStandardMaterial({
        color: 0xe11d48,
        emissive: 0xf43f5e,
        emissiveIntensity: 0.9,
        roughness: 0.1
      })
    );
    crownRuby.position.set(0, daisTopY + 4.6, -0.65);

    // Symmetrical Dragon Wings on Backrest
    const wingL = new THREE.Mesh(new THREE.ConeGeometry(0.25, 2.2, 4), imperialGoldPBR);
    wingL.position.set(-1.4, daisTopY + 4.2, -0.9);
    wingL.rotation.z = 0.35;
    const wingR = new THREE.Mesh(new THREE.ConeGeometry(0.25, 2.2, 4), imperialGoldPBR);
    wingR.position.set(1.4, daisTopY + 4.2, -0.9);
    wingR.rotation.z = -0.35;

    this.throneGroup.add(crownCrest, crownRuby, wingL, wingR);

    // Flanking Royal Fire Braziers on the Dais
    [-3.2, 3.2].forEach(bx => {
      const brazierBase = new THREE.Mesh(new THREE.CylinderGeometry(0.45, 0.6, 1.2, 8), obsidianPBR);
      brazierBase.position.set(bx, daisTopY + 0.6, 0.4);
      const brazierBowl = new THREE.Mesh(new THREE.CylinderGeometry(0.7, 0.35, 0.4, 8), imperialGoldPBR);
      brazierBowl.position.set(bx, daisTopY + 1.35, 0.4);

      const brazierLight = new THREE.PointLight(0xf59e0b, 2.2, 9, 1.5);
      brazierLight.position.set(bx, daisTopY + 1.7, 0.4);

      this.throneGroup.add(brazierBase, brazierBowl, brazierLight);
    });

    // Cyberpunk Neon Wing Strips (hidden in default)
    this.cyberThroneStripL = new THREE.Mesh(
      new THREE.BoxGeometry(0.08, 4.6, 0.5),
      new THREE.MeshBasicMaterial({ color: 0x00f0ff, visible: false })
    );
    this.cyberThroneStripL.position.set(-1.45, daisTopY + 2.6, -0.9);
    this.cyberThroneStripR = new THREE.Mesh(
      new THREE.BoxGeometry(0.08, 4.6, 0.5),
      new THREE.MeshBasicMaterial({ color: 0xd946ef, visible: false })
    );
    this.cyberThroneStripR.position.set(1.45, daisTopY + 2.6, -0.9);
    this.throneGroup.add(this.cyberThroneStripL, this.cyberThroneStripR);

    this.archGroup.add(this.throneGroup);
  }

  buildVolumetricGodRays() {
    // Additive blending cone simulating cinematic sun/moon beam through Rose Window
    const rayGeo = new THREE.CylinderGeometry(2.0, 7.5, 24, 24, 1, true);
    this.godRayMat = new THREE.MeshBasicMaterial({
      color: 0x93c5fd,
      transparent: true,
      opacity: 0.12,
      side: THREE.DoubleSide,
      blending: THREE.AdditiveBlending,
      depthWrite: false
    });
    this.godRayMesh = new THREE.Mesh(rayGeo, this.godRayMat);
    this.godRayMesh.position.set(0, 10, -5);
    this.godRayMesh.rotation.x = Math.PI / 3.4;
    this.scene.add(this.godRayMesh);
    this.godRays.push(this.godRayMesh);
  }

  buildAmbientDust() {
    // 650 floating sacred golden motes
    const count = 650;
    const geo = new THREE.BufferGeometry();
    const pos = new Float32Array(count * 3);
    const speeds = new Float32Array(count);

    for (let i = 0; i < count; i++) {
      pos[i * 3 + 0] = (Math.random() - 0.5) * 22; // X
      pos[i * 3 + 1] = Math.random() * 12 + 0.2;   // Y
      pos[i * 3 + 2] = (Math.random() - 0.5) * 36; // Z
      speeds[i] = Math.random() * 0.016 + 0.006;
    }

    geo.setAttribute('position', new THREE.BufferAttribute(pos, 3));
    this.particleSpeeds = speeds;

    this.dustMat = new THREE.PointsMaterial({
      color: 0xf59e0b,
      size: 0.14,
      transparent: true,
      opacity: 0.8,
      blending: THREE.AdditiveBlending
    });

    this.dustSystem = new THREE.Points(geo, this.dustMat);
    this.scene.add(this.dustSystem);
  }

  /**
   * Update 12 Pedestals in the Hall
   * Slots 1-6: Left Row (x = -4.5)
   * Slots 7-12: Right Row (x = 4.5)
   */
  updatePedestals(pedestalsData) {
    this.pedestalsData = pedestalsData;

    // Clear old
    this.pedestalMeshes.forEach(p => this.scene.remove(p.group));
    this.pedestalMeshes = [];
    this.trophyMeshes = [];

    const zRows = [8.5, 5.0, 1.5, -2.0, -5.5, -9.0];

    pedestalsData.forEach(pData => {
      const slot = pData.slot_index; // 1 to 12
      const isLeft = slot <= 6;
      const rowIndex = isLeft ? (slot - 1) : (slot - 7);
      const xPos = isLeft ? -4.5 : 4.5;
      const zPos = zRows[rowIndex];

      const pGroup = this.createArchitecturalPedestal(pData, xPos, zPos);
      this.scene.add(pGroup);

      this.pedestalMeshes.push({
        group: pGroup,
        data: pData,
        x: xPos,
        z: zPos,
        collider: pGroup.userData.collider,
        glowRing: pGroup.userData.glowRing,
        runicRing: pGroup.userData.runicRing
      });
    });
  }

  createArchitecturalPedestal(pData, x, z) {
    const group = new THREE.Group();
    group.position.set(x, 0, z);

    let stoneColor = 0x121724;
    let stoneRoughness = 0.32;
    let stoneMetalness = 0.45;
    let goldColor = 0xf59e0b;
    let goldEmissive = pData.is_unlocked ? 0x92400e : 0x221504;

    if (this.pedestalSkin === 'obsidian') {
      stoneColor = 0x060810;
      stoneRoughness = 0.12;
      stoneMetalness = 0.95;
      goldColor = 0xf43f5e;
      goldEmissive = 0x9f1239;
    } else if (this.pedestalSkin === 'neon') {
      stoneColor = 0x071b2e;
      stoneRoughness = 0.2;
      stoneMetalness = 0.8;
      goldColor = 0x38bdf8;
      goldEmissive = 0x0284c7;
    } else if (this.pedestalSkin === 'dragon') {
      stoneColor = 0x3a1403;
      stoneRoughness = 0.28;
      stoneMetalness = 0.85;
      goldColor = 0xf59e0b;
      goldEmissive = 0xd97706;
    }

    const stonePBR = new THREE.MeshStandardMaterial({
      color: stoneColor,
      roughness: stoneRoughness,
      metalness: stoneMetalness
    });

    const goldPBR = new THREE.MeshStandardMaterial({
      color: goldColor,
      roughness: 0.16,
      metalness: 0.98,
      emissive: goldEmissive,
      emissiveIntensity: pData.is_unlocked ? 0.65 : 0.15
    });

    // 1. Bottom Octagonal Plinth
    const plinth = new THREE.Mesh(new THREE.CylinderGeometry(1.25, 1.45, 0.45, 8), stonePBR);
    plinth.position.y = 0.225;
    plinth.receiveShadow = true;
    plinth.castShadow = true;
    group.add(plinth);

    // 2. Central Shaft & Skin-Specific Architectural Details
    if (this.pedestalSkin === 'neon') {
      // Levitating futuristic core + floating energy rings
      const baseRing = new THREE.Mesh(new THREE.TorusGeometry(1.18, 0.06, 10, 32), goldPBR);
      baseRing.rotation.x = Math.PI / 2;
      baseRing.position.y = 0.48;
      const energyBeam = new THREE.Mesh(
        new THREE.CylinderGeometry(0.45, 0.55, 1.05, 16, 1, true),
        new THREE.MeshBasicMaterial({ color: 0x5c85a6, transparent: true, opacity: 0.32, side: THREE.DoubleSide })
      );
      energyBeam.position.y = 1.0;
      const midRing = new THREE.Mesh(new THREE.TorusGeometry(0.88, 0.04, 8, 28), goldPBR);
      midRing.rotation.x = Math.PI / 2;
      midRing.position.y = 1.02;
      const topPlate = new THREE.Mesh(new THREE.CylinderGeometry(1.22, 1.05, 0.22, 16), stonePBR);
      topPlate.position.y = 1.66;
      group.add(baseRing, energyBeam, midRing, topPlate);
    } else {
      const shaft = new THREE.Mesh(new THREE.CylinderGeometry(0.95, 1.1, 1.1, 8), stonePBR);
      shaft.position.y = 0.95;
      shaft.receiveShadow = true;
      shaft.castShadow = true;
      group.add(shaft);

      const capital = new THREE.Mesh(new THREE.CylinderGeometry(1.18, 0.95, 0.35, 8), stonePBR);
      capital.position.y = 1.625;
      capital.receiveShadow = true;
      group.add(capital);

      if (this.pedestalSkin === 'obsidian') {
        // 4 angled obsidian crystal fins around the pedestal
        for (let i = 0; i < 4; i++) {
          const ang = (i / 4) * Math.PI * 2 + Math.PI / 4;
          const fin = new THREE.Mesh(new THREE.ConeGeometry(0.24, 1.35, 4), goldPBR);
          fin.position.set(Math.cos(ang) * 1.18, 0.92, Math.sin(ang) * 1.18);
          fin.rotation.z = -Math.cos(ang) * 0.2;
          fin.rotation.x = Math.sin(ang) * 0.2;
          group.add(fin);
        }
      } else if (this.pedestalSkin === 'dragon') {
        // 4 forged bronze corner pillars + glowing ember bowl on top
        for (let i = 0; i < 4; i++) {
          const ang = (i / 4) * Math.PI * 2;
          const col = new THREE.Mesh(new THREE.CylinderGeometry(0.11, 0.14, 1.25, 8), goldPBR);
          col.position.set(Math.cos(ang) * 1.08, 1.02, Math.sin(ang) * 1.08);
          group.add(col);
        }
        const emberBowl = new THREE.Mesh(
          new THREE.CylinderGeometry(0.95, 0.72, 0.16, 12),
          new THREE.MeshStandardMaterial({
            color: 0xc27a38,
            emissive: 0xa8551e,
            emissiveIntensity: 0.75,
            roughness: 0.3,
            metalness: 0.7
          })
        );
        emberBowl.position.y = 1.82;
        group.add(emberBowl);
      }
    }

    // 4. Magic Rotating Runic Ring
    const runeMat = new THREE.MeshStandardMaterial({
      color: pData.is_unlocked ? goldColor : 0x64748b,
      emissive: pData.is_unlocked ? goldColor : 0x334155,
      emissiveIntensity: pData.is_unlocked ? 1.2 : 0.25,
      metalness: 0.95,
      roughness: 0.15
    });
    const runicRing = new THREE.Mesh(new THREE.TorusGeometry(1.08, 0.05, 8, 24), runeMat);
    runicRing.rotation.x = Math.PI / 2;
    runicRing.position.y = 1.78;
    group.add(runicRing);

    // 5. Roman Numeral Badge on Pedestal Face
    const romanNumerals = ['I', 'II', 'III', 'IV', 'V', 'VI', 'VII', 'VIII', 'IX', 'X', 'XI', 'XII'];
    const plaqueMat = new THREE.MeshStandardMaterial({ color: 0x090d16, roughness: 0.4, metalness: 0.8 });
    const plaque = new THREE.Mesh(new THREE.BoxGeometry(0.65, 0.35, 0.08), plaqueMat);
    plaque.position.set(0, 0.95, 1.1);
    group.add(plaque);

    // Invisible Raycast Collider for smooth clicking
    const collider = new THREE.Mesh(
      new THREE.CylinderGeometry(1.35, 1.45, 3.6, 8),
      new THREE.MeshBasicMaterial({ visible: false })
    );
    collider.position.y = 1.8;
    collider.userData = { isPedestal: true, pedestalData: pData, group: group };
    group.add(collider);

    group.userData.collider = collider;
    group.userData.glowRing = runicRing;
    group.userData.runicRing = runicRing;

    // --- ARTIFACT OR SHROUDED VEIL ---
    if (pData.is_unlocked) {
      // Unlocked Gold PBR Artifact (prominently elevated & radiant)
      const artifact = this.createMasterpieceArtifact(pData.trophy.model_key);
      artifact.position.set(0, 2.35, 0);
      group.add(artifact);

      // Bright radiant point light for spectacular visibility
      const pLight = new THREE.PointLight(pData.trophy.tier === 'platinum' ? 0x67e8f9 : 0xfbbf24, 3.5, 9.0, 1.2);
      pLight.position.set(0, 3.2, 0);
      group.add(pLight);

      this.trophyMeshes.push({
        mesh: artifact,
        initialY: 2.35,
        rotSpeed: 0.014,
        floatSpeed: 1.7,
        runicRing: runicRing
      });
    } else {
      // Mystical Velvet Draped Shroud + Arcane Floating Padlock Rune
      const shroud = this.createDrapedSilkShroud();
      shroud.position.set(0, 1.75, 0);
      group.add(shroud);

      const lockRune = this.createArcaneLockRune();
      lockRune.position.set(0, 3.25, 0);
      group.add(lockRune);

      this.trophyMeshes.push({
        mesh: lockRune,
        initialY: 3.25,
        rotSpeed: 0.012,
        floatSpeed: 2.0,
        isMystery: true
      });
    }

    return group;
  }

  /**
   * Sculpted High-Detail PBR Trophy Artifacts
   */
  createMasterpieceArtifact(modelKey) {
    const artGroup = new THREE.Group();

    const goldPBR = new THREE.MeshStandardMaterial({
      color: 0xd4b075,
      metalness: 0.92,
      roughness: 0.18,
      envMapIntensity: 1.6
    });

    const steelPBR = new THREE.MeshStandardMaterial({
      color: 0xcbd5e1,
      metalness: 0.95,
      roughness: 0.22
    });

    const darkMetalPBR = new THREE.MeshStandardMaterial({
      color: 0x333c4d,
      metalness: 0.85,
      roughness: 0.32
    });

    const rubyPBR = new THREE.MeshStandardMaterial({
      color: 0xb5485d,
      metalness: 0.25,
      roughness: 0.12,
      emissive: 0x8f2d40,
      emissiveIntensity: 0.55
    });

    const sapphirePBR = new THREE.MeshStandardMaterial({
      color: 0x5c95b3,
      metalness: 0.3,
      roughness: 0.1,
      emissive: 0x3d7391,
      emissiveIntensity: 0.7
    });

    const emeraldPBR = new THREE.MeshStandardMaterial({
      color: 0x5d967e,
      metalness: 0.28,
      roughness: 0.12,
      emissive: 0x3b6e58,
      emissiveIntensity: 0.65
    });

    switch (modelKey) {
      case 'sword': {
        // Sculpted Runic Greatsword (steel beveled blade + golden fuller + winged guard)
        const blade = new THREE.Mesh(new THREE.BoxGeometry(0.16, 1.28, 0.035), steelPBR);
        blade.position.y = 0.52;
        const fuller = new THREE.Mesh(new THREE.BoxGeometry(0.045, 1.05, 0.046), goldPBR);
        fuller.position.y = 0.48;
        const tip = new THREE.Mesh(new THREE.ConeGeometry(0.115, 0.38, 4), steelPBR);
        tip.rotation.y = Math.PI / 4;
        tip.position.y = 1.35;

        // Curved winged crossguard
        const guardCenter = new THREE.Mesh(new THREE.BoxGeometry(0.32, 0.13, 0.14), goldPBR);
        guardCenter.position.y = -0.14;
        const wingL = new THREE.Mesh(new THREE.ConeGeometry(0.08, 0.42, 4), goldPBR);
        wingL.position.set(-0.34, -0.08, 0);
        wingL.rotation.z = 1.28;
        const wingR = new THREE.Mesh(new THREE.ConeGeometry(0.08, 0.42, 4), goldPBR);
        wingR.position.set(0.34, -0.08, 0);
        wingR.rotation.z = -1.28;

        const guardGem = new THREE.Mesh(new THREE.OctahedronGeometry(0.09, 0), rubyPBR);
        guardGem.position.set(0, -0.14, 0.08);

        // Leather-banded hilt & faceted pommel
        const grip = new THREE.Mesh(new THREE.CylinderGeometry(0.045, 0.052, 0.42, 10), darkMetalPBR);
        grip.position.y = -0.4;
        for (let i = 0; i < 3; i++) {
          const band = new THREE.Mesh(new THREE.TorusGeometry(0.053, 0.012, 6, 16), goldPBR);
          band.rotation.x = Math.PI / 2;
          band.position.y = -0.28 - i * 0.11;
          artGroup.add(band);
        }
        const pommel = new THREE.Mesh(new THREE.OctahedronGeometry(0.11, 0), goldPBR);
        pommel.position.y = -0.66;

        artGroup.add(blade, fuller, tip, guardCenter, wingL, wingR, guardGem, grip, pommel);
        artGroup.scale.set(1.12, 1.12, 1.12);
        break;
      }

      case 'crown': {
        // Sculpted Imperial Sovereign Crown
        const lowerRim = new THREE.Mesh(new THREE.TorusGeometry(0.5, 0.045, 10, 28), goldPBR);
        lowerRim.rotation.x = Math.PI / 2;
        lowerRim.position.y = -0.1;
        const band = new THREE.Mesh(new THREE.CylinderGeometry(0.54, 0.5, 0.24, 24, 1, true), goldPBR);
        band.position.y = 0.02;
        const upperRim = new THREE.Mesh(new THREE.TorusGeometry(0.54, 0.032, 8, 28), goldPBR);
        upperRim.rotation.x = Math.PI / 2;
        upperRim.position.y = 0.14;

        const velvetDome = new THREE.Mesh(
          new THREE.SphereGeometry(0.47, 16, 12, 0, Math.PI * 2, 0, Math.PI / 2),
          rubyPBR
        );
        velvetDome.position.y = 0.08;

        // Crossed crown arches + finial orb
        const arch1 = new THREE.Mesh(new THREE.TorusGeometry(0.49, 0.028, 8, 24, Math.PI), goldPBR);
        arch1.position.y = 0.12;
        const arch2 = new THREE.Mesh(new THREE.TorusGeometry(0.49, 0.028, 8, 24, Math.PI), goldPBR);
        arch2.rotation.y = Math.PI / 2;
        arch2.position.y = 0.12;
        const topOrb = new THREE.Mesh(new THREE.OctahedronGeometry(0.1, 1), sapphirePBR);
        topOrb.position.y = 0.68;

        artGroup.add(lowerRim, band, upperRim, velvetDome, arch1, arch2, topOrb);

        for (let i = 0; i < 8; i++) {
          const a = (i / 8) * Math.PI * 2;
          const isTall = i % 2 === 0;
          const spire = new THREE.Mesh(new THREE.ConeGeometry(isTall ? 0.085 : 0.06, isTall ? 0.36 : 0.22, 5), goldPBR);
          spire.position.set(Math.cos(a) * 0.53, 0.25 + (isTall ? 0.06 : 0), Math.sin(a) * 0.53);
          const pearl = new THREE.Mesh(new THREE.SphereGeometry(0.038, 8, 8), steelPBR);
          pearl.position.set(Math.cos(a) * 0.53, isTall ? 0.49 : 0.36, Math.sin(a) * 0.53);
          const gem = new THREE.Mesh(new THREE.OctahedronGeometry(0.055, 0), isTall ? rubyPBR : sapphirePBR);
          gem.position.set(Math.cos(a) * 0.55, 0.02, Math.sin(a) * 0.55);
          artGroup.add(spire, pearl, gem);
        }
        artGroup.scale.set(1.15, 1.15, 1.15);
        break;
      }

      case 'crystal': {
        // Enchanted Multi-Shard Crystal Cluster + Astrolabe Rings
        const mainShard = new THREE.Mesh(new THREE.CylinderGeometry(0.02, 0.32, 1.15, 6), sapphirePBR);
        mainShard.position.y = 0.25;
        const mainBase = new THREE.Mesh(new THREE.ConeGeometry(0.32, 0.45, 6), sapphirePBR);
        mainBase.rotation.x = Math.PI;
        mainBase.position.y = -0.55;
        artGroup.add(mainShard, mainBase);

        const shardOffsets = [
          { x: 0.32, z: 0.12, rz: -0.35, rx: 0.15, s: 0.62 },
          { x: -0.3, z: 0.16, rz: 0.38, rx: 0.18, s: 0.58 },
          { x: 0.05, z: -0.32, rz: 0.08, rx: -0.38, s: 0.55 },
          { x: -0.18, z: -0.22, rz: 0.28, rx: -0.22, s: 0.48 }
        ];
        shardOffsets.forEach(o => {
          const sh = new THREE.Mesh(new THREE.OctahedronGeometry(0.28 * o.s, 0), emeraldPBR);
          sh.scale.set(0.65, 2.2, 0.65);
          sh.position.set(o.x, -0.1, o.z);
          sh.rotation.set(o.rx, 0, o.rz);
          artGroup.add(sh);
        });

        const r1 = new THREE.Mesh(new THREE.TorusGeometry(0.82, 0.032, 10, 32), goldPBR);
        r1.rotation.set(Math.PI / 3, 0.2, 0);
        const r2 = new THREE.Mesh(new THREE.TorusGeometry(0.95, 0.026, 10, 32), goldPBR);
        r2.rotation.set(-Math.PI / 4, Math.PI / 3, 0);
        artGroup.add(r1, r2);
        break;
      }

      case 'grail': {
        // Sculpted Ceremonial Trophy Chalice (LatheGeometry silhouette + twin handles)
        const lathePoints = [
          new THREE.Vector2(0.0, -0.52),
          new THREE.Vector2(0.42, -0.52),
          new THREE.Vector2(0.36, -0.4),
          new THREE.Vector2(0.11, -0.32),
          new THREE.Vector2(0.08, -0.05),
          new THREE.Vector2(0.16, 0.05),
          new THREE.Vector2(0.34, 0.24),
          new THREE.Vector2(0.48, 0.56),
          new THREE.Vector2(0.52, 0.68),
          new THREE.Vector2(0.45, 0.68),
          new THREE.Vector2(0.32, 0.28)
        ];
        const chalice = new THREE.Mesh(new THREE.LatheGeometry(lathePoints, 24), goldPBR);

        const handleL = new THREE.Mesh(new THREE.TorusGeometry(0.22, 0.035, 8, 20, Math.PI * 1.1), goldPBR);
        handleL.position.set(-0.42, 0.36, 0);
        handleL.rotation.z = Math.PI / 2;
        const handleR = new THREE.Mesh(new THREE.TorusGeometry(0.22, 0.035, 8, 20, Math.PI * 1.1), goldPBR);
        handleR.position.set(0.42, 0.36, 0);
        handleR.rotation.z = -Math.PI / 2;

        const stemGem = new THREE.Mesh(new THREE.TorusGeometry(0.15, 0.032, 8, 20), rubyPBR);
        stemGem.rotation.x = Math.PI / 2;
        stemGem.position.y = -0.18;

        const elixir = new THREE.Mesh(new THREE.CircleGeometry(0.43, 20), sapphirePBR);
        elixir.rotation.x = -Math.PI / 2;
        elixir.position.y = 0.62;

        artGroup.add(chalice, handleL, handleR, stemGem, elixir);
        break;
      }

      case 'shield': {
        // Layered Heraldic Knight Shield with Embossed Rim & Central Boss
        const shieldShape = new THREE.Shape();
        shieldShape.moveTo(0, -0.62);
        shieldShape.quadraticCurveTo(0.44, -0.32, 0.46, 0.28);
        shieldShape.lineTo(0.42, 0.54);
        shieldShape.quadraticCurveTo(0, 0.62, -0.42, 0.54);
        shieldShape.lineTo(-0.46, 0.28);
        shieldShape.quadraticCurveTo(-0.44, -0.32, 0, -0.62);

        const plateGeo = new THREE.ExtrudeGeometry(shieldShape, {
          depth: 0.09,
          bevelEnabled: true,
          bevelThickness: 0.03,
          bevelSize: 0.03,
          bevelSegments: 2
        });
        plateGeo.center();
        const plate = new THREE.Mesh(plateGeo, darkMetalPBR);

        const rimGeo = new THREE.ExtrudeGeometry(shieldShape, {
          depth: 0.06,
          bevelEnabled: true,
          bevelThickness: 0.04,
          bevelSize: 0.055,
          bevelSegments: 2
        });
        rimGeo.center();
        const rim = new THREE.Mesh(rimGeo, goldPBR);
        rim.position.z = -0.025;

        const crestV = new THREE.Mesh(new THREE.BoxGeometry(0.12, 0.88, 0.06), goldPBR);
        crestV.position.set(0, 0.02, 0.07);
        const crestH = new THREE.Mesh(new THREE.BoxGeometry(0.68, 0.12, 0.06), goldPBR);
        crestH.position.set(0, 0.18, 0.07);
        const boss = new THREE.Mesh(new THREE.OctahedronGeometry(0.14, 1), rubyPBR);
        boss.position.set(0, 0.18, 0.11);

        artGroup.add(rim, plate, crestV, crestH, boss);
        artGroup.scale.set(1.15, 1.15, 1.15);
        artGroup.rotation.y = Math.PI / 8;
        break;
      }

      case 'ring': {
        // Elden Relic Interlocking Rings with Levitating Core Gem
        const mainBand = new THREE.Mesh(new THREE.TorusGeometry(0.58, 0.1, 14, 36), goldPBR);
        mainBand.rotation.x = Math.PI / 3.4;
        const innerRuneBand = new THREE.Mesh(new THREE.TorusGeometry(0.45, 0.035, 10, 32), sapphirePBR);
        innerRuneBand.rotation.set(Math.PI / 3.4, 0.4, 0.25);
        const outerArc = new THREE.Mesh(new THREE.TorusGeometry(0.74, 0.03, 10, 36), goldPBR);
        outerArc.rotation.set(-Math.PI / 3, Math.PI / 5, 0);
        const coreGem = new THREE.Mesh(new THREE.OctahedronGeometry(0.22, 0), rubyPBR);
        artGroup.add(mainBand, innerRuneBand, outerArc, coreGem);
        break;
      }

      case 'orb': {
        // Arcane Gyroscope Astrolabe Orb
        const core = new THREE.Mesh(new THREE.IcosahedronGeometry(0.34, 1), sapphirePBR);
        const cage = new THREE.Mesh(
          new THREE.IcosahedronGeometry(0.46, 0),
          new THREE.MeshStandardMaterial({ color: 0xd4b075, wireframe: true, metalness: 0.9, roughness: 0.2 })
        );
        const r1 = new THREE.Mesh(new THREE.TorusGeometry(0.62, 0.032, 10, 32), goldPBR);
        r1.rotation.x = Math.PI / 3;
        const r2 = new THREE.Mesh(new THREE.TorusGeometry(0.75, 0.028, 10, 32), goldPBR);
        r2.rotation.y = Math.PI / 2.5;
        const r3 = new THREE.Mesh(new THREE.TorusGeometry(0.86, 0.022, 8, 32), steelPBR);
        r3.rotation.set(Math.PI / 2.2, 0.4, 0.3);
        const moon = new THREE.Mesh(new THREE.SphereGeometry(0.07, 10, 10), rubyPBR);
        moon.position.set(0.62, 0, 0);
        r1.add(moon);
        artGroup.add(core, cage, r1, r2, r3);
        break;
      }

      case 'hammer': {
        // Runic Battle Warhammer
        const headCore = new THREE.Mesh(new THREE.BoxGeometry(0.86, 0.42, 0.42), darkMetalPBR);
        headCore.position.y = 0.44;
        const faceL = new THREE.Mesh(new THREE.CylinderGeometry(0.24, 0.28, 0.14, 8), goldPBR);
        faceL.rotation.z = Math.PI / 2;
        faceL.position.set(-0.46, 0.44, 0);
        const faceR = new THREE.Mesh(new THREE.CylinderGeometry(0.24, 0.28, 0.14, 8), goldPBR);
        faceR.rotation.z = -Math.PI / 2;
        faceR.position.set(0.46, 0.44, 0);
        const runeStripe = new THREE.Mesh(new THREE.BoxGeometry(0.68, 0.1, 0.45), sapphirePBR);
        runeStripe.position.y = 0.44;
        const topSpike = new THREE.Mesh(new THREE.ConeGeometry(0.11, 0.34, 4), goldPBR);
        topSpike.position.y = 0.8;

        const handle = new THREE.Mesh(new THREE.CylinderGeometry(0.065, 0.075, 1.35, 10), darkMetalPBR);
        handle.position.y = -0.18;
        const collar = new THREE.Mesh(new THREE.CylinderGeometry(0.12, 0.1, 0.16, 8), goldPBR);
        collar.position.y = 0.18;
        const pommel = new THREE.Mesh(new THREE.OctahedronGeometry(0.13, 0), goldPBR);
        pommel.position.y = -0.88;

        artGroup.add(headCore, faceL, faceR, runeStripe, topSpike, handle, collar, pommel);
        artGroup.rotation.z = -Math.PI / 7;
        break;
      }

      case 'dragon_egg': {
        // Sculpted Scaled Dragon Egg with Molten Bands
        const egg = new THREE.Mesh(new THREE.IcosahedronGeometry(0.46, 2), goldPBR);
        egg.scale.set(1, 1.42, 1);
        for (let i = -1; i <= 1; i++) {
          const band = new THREE.Mesh(new THREE.TorusGeometry(0.44 - Math.abs(i) * 0.06, 0.04, 8, 24), rubyPBR);
          band.rotation.x = Math.PI / 2 + i * 0.18;
          band.position.y = i * 0.22;
          artGroup.add(band);
        }
        artGroup.add(egg);
        break;
      }

      case 'tome': {
        // Sculpted Arcane Grimoire with Floating Sigil
        const coverTop = new THREE.Mesh(new THREE.BoxGeometry(0.84, 0.05, 0.64), rubyPBR);
        coverTop.position.y = 0.09;
        const coverBot = new THREE.Mesh(new THREE.BoxGeometry(0.84, 0.05, 0.64), rubyPBR);
        coverBot.position.y = -0.09;
        const spine = new THREE.Mesh(new THREE.CylinderGeometry(0.11, 0.11, 0.64, 12), goldPBR);
        spine.rotation.x = Math.PI / 2;
        spine.position.x = -0.4;
        const pages = new THREE.Mesh(new THREE.BoxGeometry(0.76, 0.14, 0.58), steelPBR);
        const clasp = new THREE.Mesh(new THREE.BoxGeometry(0.12, 0.18, 0.14), goldPBR);
        clasp.position.x = 0.42;
        const rune = new THREE.Mesh(new THREE.TorusGeometry(0.24, 0.03, 8, 24), sapphirePBR);
        rune.position.y = 0.32;
        rune.rotation.x = Math.PI / 2;
        artGroup.add(coverTop, coverBot, spine, pages, clasp, rune);
        artGroup.rotation.set(0.22, Math.PI / 4, 0);
        break;
      }

      case 'helm': {
        // Sculpted Crested Paladin / Tactical Vanguard Helmet
        const dome = new THREE.Mesh(new THREE.SphereGeometry(0.42, 20, 16), steelPBR);
        dome.scale.set(0.96, 1.08, 1.05);
        const cheekL = new THREE.Mesh(new THREE.BoxGeometry(0.14, 0.44, 0.36), darkMetalPBR);
        cheekL.position.set(-0.34, -0.18, 0.12);
        const cheekR = new THREE.Mesh(new THREE.BoxGeometry(0.14, 0.44, 0.36), darkMetalPBR);
        cheekR.position.set(0.34, -0.18, 0.12);
        const brow = new THREE.Mesh(new THREE.TorusGeometry(0.41, 0.045, 8, 24, Math.PI), goldPBR);
        brow.rotation.x = Math.PI / 2;
        brow.position.set(0, 0.08, 0.04);
        const visor = new THREE.Mesh(new THREE.BoxGeometry(0.56, 0.11, 0.24), sapphirePBR);
        visor.position.set(0, -0.02, 0.32);

        // Sweeping crest plume
        const crestBase = new THREE.Mesh(new THREE.TorusGeometry(0.46, 0.06, 8, 20, Math.PI * 0.85), goldPBR);
        crestBase.rotation.y = Math.PI / 2;
        crestBase.rotation.z = 0.2;
        crestBase.position.y = 0.06;
        const plume = new THREE.Mesh(new THREE.TorusGeometry(0.54, 0.075, 8, 20, Math.PI * 0.78), rubyPBR);
        plume.rotation.y = Math.PI / 2;
        plume.rotation.z = 0.25;
        plume.position.y = 0.08;

        artGroup.add(dome, cheekL, cheekR, brow, visor, crestBase, plume);
        break;
      }

      case 'reel':
      default: {
        // Sculpted Cinema Golden Reel
        const flangeTop = new THREE.Mesh(new THREE.CylinderGeometry(0.54, 0.54, 0.04, 24), goldPBR);
        flangeTop.position.y = 0.12;
        const flangeBot = new THREE.Mesh(new THREE.CylinderGeometry(0.54, 0.54, 0.04, 24), goldPBR);
        flangeBot.position.y = -0.12;
        const filmCore = new THREE.Mesh(new THREE.CylinderGeometry(0.38, 0.38, 0.22, 24), darkMetalPBR);
        const hub = new THREE.Mesh(new THREE.TorusGeometry(0.22, 0.04, 8, 20), rubyPBR);
        hub.rotation.x = Math.PI / 2;
        hub.position.y = 0.15;
        artGroup.add(flangeTop, flangeBot, filmCore, hub);
        artGroup.rotation.x = Math.PI / 3.5;
        break;
      }
    }

    // Scale up artifact for clean presence
    artGroup.scale.multiplyScalar(1.48);

    // Subtle warm aura ring under trophy
    const aura = new THREE.Mesh(
      new THREE.TorusGeometry(0.72, 0.026, 8, 32),
      new THREE.MeshBasicMaterial({ color: 0xc4a77d, transparent: true, opacity: 0.65 })
    );
    aura.rotation.x = Math.PI / 2;
    aura.position.y = -0.05;
    artGroup.add(aura);

    return artGroup;
  }

  /**
   * Velvet Draped Shroud for Locked Pedestals
   */
  createDrapedSilkShroud() {
    const geo = new THREE.ConeGeometry(0.85, 1.55, 16, 8);
    const pos = geo.attributes.position;

    for (let i = 0; i < pos.count; i++) {
      const y = pos.getY(i);
      const fold = (1.55 - y) * 0.14;
      const nx = Math.sin(y * 7.0 + i) * fold;
      const nz = Math.cos(y * 7.0 + i) * fold;
      pos.setX(i, pos.getX(i) + nx);
      pos.setZ(i, pos.getZ(i) + nz);
    }
    geo.computeVertexNormals();

    const shroudMat = new THREE.MeshStandardMaterial({
      color: 0x161a24,
      roughness: 0.92,
      metalness: 0.12,
      flatShading: true
    });

    const mesh = new THREE.Mesh(geo, shroudMat);
    mesh.position.y = 0.775;
    mesh.castShadow = true;
    mesh.receiveShadow = true;
    return mesh;
  }

  /**
   * Floating Arcane Padlock Rune
   */
  createArcaneLockRune() {
    const lockGroup = new THREE.Group();

    const lockMat = new THREE.MeshStandardMaterial({
      color: 0x94a3b8,
      emissive: 0x64748b,
      emissiveIntensity: 0.55,
      roughness: 0.25,
      metalness: 0.75
    });

    // Padlock body
    const body = new THREE.Mesh(new THREE.BoxGeometry(0.38, 0.32, 0.14), lockMat);
    // Padlock shackle
    const shackle = new THREE.Mesh(new THREE.TorusGeometry(0.14, 0.04, 8, 16, Math.PI), lockMat);
    shackle.position.set(0, 0.16, 0);

    // Keyhole
    const keyhole = new THREE.Mesh(
      new THREE.SphereGeometry(0.04, 8, 8),
      new THREE.MeshBasicMaterial({ color: 0x0f172a })
    );
    keyhole.position.set(0, 0, 0.08);

    lockGroup.add(body, shackle, keyhole);
    lockGroup.scale.set(1.2, 1.2, 1.2);
    return lockGroup;
  }

  /**
   * Theme Switcher: 'gothic', 'celestial', 'cyberpunk', 'imperial'
   */
  setTheme(themeName) {
    this.theme = themeName || 'gothic';
    const isCyber = this.theme === 'cyberpunk';
    const isCelestial = this.theme === 'celestial';
    const isImperial = this.theme === 'imperial';

    if (isCyber) {
      this.scene.background.setHex(0x11131e);
      this.scene.fog.color.setHex(0x141726);
      this.scene.fog.density = 0.009;

      this.floorMat.color.setHex(0x5c85a6);
      this.floorMat.metalness = 0.82;
      this.floorMat.roughness = 0.14;

      this.carpetMat.color.setHex(0x181c2b);
      this.carpetMat.emissive.setHex(0x7e6396);
      this.carpetMat.emissiveIntensity = 0.35;

      this.ambientLight.color.setHex(0x3a2e52);
      this.ambientLight.intensity = 1.05;

      this.moonLight.color.setHex(0x79a1bf);
      this.throneSpot.color.setHex(0xa385b8);

      this.stainedGlassMat.color.setHex(0x6389a8);
      this.godRayMat.color.setHex(0x79a1bf);

      this.cyberThroneStripL.material.visible = true;
      this.cyberThroneStripR.material.visible = true;
      this.neonElements.forEach(el => el.material.visible = true);

      this.torches.forEach(t => {
        const c = t.posX < 0 ? 0x6a9ab8 : 0x9b7eb3;
        t.light.color.setHex(c);
        t.mesh.material.color.setHex(c);
      });
    } else if (isCelestial) {
      // Celestial Starlit Hall
      this.scene.background.setHex(0x101624);
      this.scene.fog.color.setHex(0x131b2c);
      this.scene.fog.density = 0.008;

      this.floorMat.color.setHex(0x4b6b94);
      this.floorMat.metalness = 0.72;
      this.floorMat.roughness = 0.18;

      this.carpetMat.color.setHex(0x162033);
      this.carpetMat.emissive.setHex(0x487499);
      this.carpetMat.emissiveIntensity = 0.3;

      this.ambientLight.color.setHex(0x283e63);
      this.ambientLight.intensity = 1.0;

      this.moonLight.color.setHex(0x9ebdd4);
      this.throneSpot.color.setHex(0x79a1bf);

      this.stainedGlassMat.color.setHex(0x5c85a6);
      this.godRayMat.color.setHex(0x79a1bf);

      this.cyberThroneStripL.material.visible = false;
      this.cyberThroneStripR.material.visible = false;
      this.neonElements.forEach(el => el.material.visible = false);

      this.torches.forEach(t => {
        t.light.color.setHex(0x79a1bf);
        t.mesh.material.color.setHex(0x9ebdd4);
      });
    } else if (isImperial) {
      // Imperial White Marble & Pure Gold
      this.scene.background.setHex(0x120f0a);
      this.scene.fog.color.setHex(0x1c1710);
      this.scene.fog.density = 0.007;

      this.floorMat.color.setHex(0xfef08a);
      this.floorMat.metalness = 0.75;
      this.floorMat.roughness = 0.12;

      this.carpetMat.color.setHex(0x854d0e);
      this.carpetMat.emissive.setHex(0xeab308);
      this.carpetMat.emissiveIntensity = 0.35;

      this.ambientLight.color.setHex(0x451a03);
      this.ambientLight.intensity = 1.2;

      this.moonLight.color.setHex(0xfef08a);
      this.throneSpot.color.setHex(0xfbbf24);

      this.stainedGlassMat.color.setHex(0xf59e0b);
      this.godRayMat.color.setHex(0xfde047);
      this.dustMat.color.setHex(0xfde047);

      this.cyberThroneStripL.material.visible = false;
      this.cyberThroneStripR.material.visible = false;
      this.neonElements.forEach(el => el.material.visible = false);

      this.torches.forEach(t => {
        t.light.color.setHex(0xfbbf24);
        t.mesh.material.color.setHex(0xfef08a);
      });
    } else {
      // Classic Gothic Hall (Soft Twilight Slate & Warm Champagne)
      this.scene.background.setHex(0x141924);
      this.scene.fog.color.setHex(0x161c28);
      this.scene.fog.density = 0.008;

      this.floorMat.color.setHex(0xc8d5ea);
      this.floorMat.metalness = 0.55;
      this.floorMat.roughness = 0.24;

      this.carpetMat.color.setHex(0x3b1f2b);
      this.carpetMat.emissive.setHex(0x54283a);
      this.carpetMat.emissiveIntensity = 0.1;

      this.ambientLight.color.setHex(0x263147);
      this.ambientLight.intensity = 0.95;

      this.moonLight.color.setHex(0xaec4e8);
      this.throneSpot.color.setHex(0xd4b083);

      this.stainedGlassMat.color.setHex(0x4b749f);
      this.godRayMat.color.setHex(0x93b4db);
      this.dustMat.color.setHex(0xd4b083);

      this.cyberThroneStripL.material.visible = false;
      this.cyberThroneStripR.material.visible = false;
      this.neonElements.forEach(el => el.material.visible = false);

      this.torches.forEach(t => {
        t.light.color.setHex(0xd9a773);
        t.mesh.material.color.setHex(0xebd5b3);
      });
    }

    if (this.particlesSkin) {
      this.setParticlesSkin(this.particlesSkin);
    }
  }

  setPedestalSkin(skinKey) {
    this.pedestalSkin = skinKey || 'classic';
    if (this.pedestalsData && this.pedestalsData.length > 0) {
      this.updatePedestals(this.pedestalsData);
    }
  }

  setParticlesSkin(skinKey) {
    this.particlesSkin = skinKey || 'gold';
    if (!this.dustMat) return;
    if (skinKey === 'soul_flame') {
      this.dustMat.color.setHex(0x38bdf8);
    } else if (skinKey === 'cyber_matrix') {
      this.dustMat.color.setHex(0x10b981);
    } else {
      this.dustMat.color.setHex(0xf59e0b);
    }
  }

  focusPedestalBySlot(slotIndex) {
    const target = this.pedestalMeshes.find(p => p.data && p.data.slot_index === slotIndex);
    if (!target) return;
    this.animatingCamera = true;
    const isLeft = target.x < 0;
    this.targetCameraPos = new THREE.Vector3(isLeft ? target.x + 2.8 : target.x - 2.8, 2.7, target.z + 1.2);
    this.targetControlsTarget = new THREE.Vector3(target.x, 2.35, target.z);
  }

  toggleAllUnlocked(forceAll = true) {
    this.showAllUnlocked = Boolean(forceAll);
    const modified = this.pedestalsData.map(p => ({
      ...p,
      is_unlocked: this.showAllUnlocked ? true : p.is_unlocked
    }));
    this.updatePedestals(modified);
    return this.showAllUnlocked;
  }

  /**
   * Raycasting & Interactivity
   */
  onPointerMove(event) {
    if (this.isCinematicTour) return;

    const rect = this.renderer.domElement.getBoundingClientRect();
    this.mouse.x = ((event.clientX - rect.left) / rect.width) * 2 - 1;
    this.mouse.y = -((event.clientY - rect.top) / rect.height) * 2 + 1;

    this.raycaster.setFromCamera(this.mouse, this.camera);
    const colliders = this.pedestalMeshes.map(p => p.collider);
    const intersects = this.raycaster.intersectObjects(colliders, false);

    if (intersects.length > 0) {
      const hitCollider = intersects[0].object;
      const hitPedestal = this.pedestalMeshes.find(p => p.collider === hitCollider);

      if (hitPedestal !== this.hoveredPedestal) {
        if (this.hoveredPedestal) {
          this.hoveredPedestal.glowRing.scale.set(1, 1, 1);
        }
        this.hoveredPedestal = hitPedestal;
        this.hoveredPedestal.glowRing.scale.set(1.2, 1.2, 1.2);
        this.renderer.domElement.style.cursor = 'pointer';
      }
    } else {
      if (this.hoveredPedestal) {
        this.hoveredPedestal.glowRing.scale.set(1, 1, 1);
        this.hoveredPedestal = null;
        this.renderer.domElement.style.cursor = 'default';
      }
    }
  }

  onClick(event) {
    if (this.isCinematicTour) {
      this.isCinematicTour = false;
    }

    const rect = this.renderer.domElement.getBoundingClientRect();
    this.mouse.x = ((event.clientX - rect.left) / rect.width) * 2 - 1;
    this.mouse.y = -((event.clientY - rect.top) / rect.height) * 2 + 1;

    this.raycaster.setFromCamera(this.mouse, this.camera);
    const colliders = this.pedestalMeshes.map(p => p.collider);
    const intersects = this.raycaster.intersectObjects(colliders, false);

    if (intersects.length > 0) {
      const hitCollider = intersects[0].object;
      const hitPedestal = this.pedestalMeshes.find(p => p.collider === hitCollider);
      if (hitPedestal) {
        this.focusPedestal(hitPedestal);
        this.onPedestalClick(hitPedestal.data);
      }
    }
  }

  focusPedestal(pedestal) {
    const isLeft = pedestal.x < 0;
    const targetCamX = isLeft ? pedestal.x + 2.4 : pedestal.x - 2.4;
    const targetCamY = 2.6;
    const targetCamZ = pedestal.z + 2.2;

    this.targetCameraPos = new THREE.Vector3(targetCamX, targetCamY, targetCamZ);
    this.targetControlsTarget = new THREE.Vector3(pedestal.x, 2.2, pedestal.z);
    this.animatingCamera = true;
  }

  // Camera Presets
  resetOverview() {
    this.isCinematicTour = false;
    this.targetCameraPos = new THREE.Vector3(0, 5.0, 16);
    this.targetControlsTarget = new THREE.Vector3(0, 2.5, -2);
    this.animatingCamera = true;
  }

  focusThrone() {
    this.isCinematicTour = false;
    this.targetCameraPos = new THREE.Vector3(0, 3.4, -7.5);
    this.targetControlsTarget = new THREE.Vector3(0, 3.2, -14.2);
    this.animatingCamera = true;
  }

  focusLeftWing() {
    this.isCinematicTour = false;
    this.targetCameraPos = new THREE.Vector3(-1.4, 3.5, 3.5);
    this.targetControlsTarget = new THREE.Vector3(-4.5, 2.0, 0.0);
    this.animatingCamera = true;
  }

  focusRightWing() {
    this.isCinematicTour = false;
    this.targetCameraPos = new THREE.Vector3(1.4, 3.5, 3.5);
    this.targetControlsTarget = new THREE.Vector3(4.5, 2.0, 0.0);
    this.animatingCamera = true;
  }

  startCinematicTour() {
    this.isCinematicTour = !this.isCinematicTour;
    this.tourProgress = 0;
    if (!this.isCinematicTour) {
      this.resetOverview();
    }
  }

  onWindowResize() {
    if (!this.container) return;
    const width = this.container.clientWidth;
    const height = this.container.clientHeight;
    this.camera.aspect = width / height;
    this.camera.updateProjectionMatrix();
    this.renderer.setSize(width, height);
  }

  animate() {
    requestAnimationFrame(this.animate.bind(this));
    const delta = this.clock.getDelta();
    const time = this.clock.getElapsedTime();

    // 1. Cinematic Tour Mode
    if (this.isCinematicTour) {
      this.tourProgress += delta * 0.15;
      const angle = this.tourProgress;
      const camX = Math.sin(angle) * 7.5;
      const camZ = Math.cos(angle * 0.7) * 12 - 2;
      const camY = 3.8 + Math.sin(angle * 1.5) * 1.2;

      this.camera.position.set(camX, camY, camZ);
      this.controls.target.set(0, 2.8, -8);
    } else if (this.animatingCamera && this.targetCameraPos && this.targetControlsTarget) {
      this.camera.position.lerp(this.targetCameraPos, this.cameraLerpSpeed);
      this.controls.target.lerp(this.targetControlsTarget, this.cameraLerpSpeed);
      if (this.camera.position.distanceTo(this.targetCameraPos) < 0.04) {
        this.animatingCamera = false;
      }
    }

    this.controls.update();

    // 2. Animate Artifacts & Runic Rings
    this.trophyMeshes.forEach((t, idx) => {
      t.mesh.rotation.y += t.rotSpeed;
      t.mesh.position.y = t.initialY + Math.sin(time * t.floatSpeed + idx) * 0.09;

      if (t.runicRing) {
        t.runicRing.rotation.z -= 0.01;
      }

      if (t.isMystery) {
        const pulse = 0.4 + Math.sin(time * 3.5 + idx) * 0.3;
        t.mesh.children.forEach(c => {
          if (c.material && c.material.emissiveIntensity !== undefined) {
            c.material.emissiveIntensity = pulse;
          }
        });
      }
    });

    // 3. Torch Flicker Noise
    this.torches.forEach((torch, idx) => {
      torch.light.intensity = 1.6 + Math.sin(time * 7 + idx * 2.3) * 0.3;
    });

    // 4. Ambient Dust motes float
    if (this.dustSystem) {
      const pos = this.dustSystem.geometry.attributes.position;
      const count = pos.count;
      for (let i = 0; i < count; i++) {
        let y = pos.getY(i) + this.particleSpeeds[i];
        if (y > 13.0) y = 0.2;
        pos.setY(i, y);

        const x = pos.getX(i) + Math.sin(time * 0.4 + i) * 0.003;
        pos.setX(i, x);
      }
      pos.needsUpdate = true;
    }

    // 5. God-rays gentle breathing
    if (this.godRayMesh) {
      this.godRayMesh.material.opacity = 0.11 + Math.sin(time * 1.5) * 0.03;
    }

    this.renderer.render(this.scene, this.camera);
  }
}

window.ThroneHallEngine = ThroneHallEngine;
