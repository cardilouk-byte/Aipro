/**
 * Construction de la tête robotique (Partie 2.1).
 *
 * Le modèle est généré procéduralement (géométries paramétriques + matériaux
 * PBR métalliques) : aucune image ni aucun modèle protégé n'est utilisé, et
 * l'identité visuelle est originale. Le résultat est un « rig » : chaque
 * partie mobile (mâchoire, paupières, sourcils, cou, yeux) est référencée
 * pour être animée par engine.ts.
 */

import * as THREE from "three";

export interface EyeRig {
  group: THREE.Group;
  iris: THREE.Mesh;
  upperLid: THREE.Mesh;
  lowerLid: THREE.Mesh;
}

export interface RobotRig {
  root: THREE.Group;
  head: THREE.Group;
  neck: THREE.Group;
  eyes: { left: EyeRig; right: EyeRig };
  brows: { left: THREE.Mesh; right: THREE.Mesh };
  jaw: THREE.Group;
  mouth: THREE.Mesh;
  crest: THREE.Mesh;
  pods: [THREE.Mesh, THREE.Mesh];
  emissives: THREE.MeshStandardMaterial[];
}

export interface HeadOptions {
  metalColor?: number;
  accentColor?: number;
}

const CHROME = { metalness: 0.95, roughness: 0.28 };
const MATTE = { metalness: 0.6, roughness: 0.5 };

export function buildRobotHead(options: HeadOptions = {}): RobotRig {
  const metalColor = options.metalColor ?? 0x8fa3ba;
  const accentColor = options.accentColor ?? 0x00e5ff;

  const shellMaterial = new THREE.MeshStandardMaterial({ color: metalColor, ...CHROME });
  const darkMaterial = new THREE.MeshStandardMaterial({ color: 0x14181f, ...MATTE });
  const accentMaterial = new THREE.MeshStandardMaterial({
    color: accentColor,
    emissive: accentColor,
    emissiveIntensity: 1.6,
    metalness: 0.2,
    roughness: 0.3,
  });

  const root = new THREE.Group();

  // ---- Cou segmenté ----
  const neck = new THREE.Group();
  const neckGeometry = new THREE.CylinderGeometry(0.28, 0.34, 0.5, 20, 1, true);
  const neckMesh = new THREE.Mesh(neckGeometry, darkMaterial);
  neckMesh.position.y = -0.85;
  neck.add(neckMesh);
  for (let i = 0; i < 3; i++) {
    const ring = new THREE.Mesh(
      new THREE.TorusGeometry(0.3 - i * 0.015, 0.035, 10, 28),
      shellMaterial
    );
    ring.rotation.x = Math.PI / 2;
    ring.position.y = -1.0 + i * 0.14;
    neck.add(ring);
  }
  root.add(neck);

  // ---- Tête ----
  const head = new THREE.Group();
  head.position.y = 0.1;

  const skull = new THREE.Mesh(new THREE.SphereGeometry(1, 48, 40), shellMaterial);
  skull.scale.set(0.92, 1.05, 0.95);
  head.add(skull);

  const faceplate = new THREE.Mesh(new THREE.SphereGeometry(0.97, 48, 32, -Math.PI / 2.6, Math.PI / 1.3, Math.PI / 3.2, Math.PI / 2.4), darkMaterial);
  faceplate.position.z = 0.06;
  head.add(faceplate);

  // Crête centrale (identité originale, éclairée)
  const crest = new THREE.Mesh(
    new THREE.BoxGeometry(0.08, 0.5, 0.9),
    accentMaterial
  );
  crest.position.set(0, 0.72, 0.12);
  crest.rotation.x = -0.35;
  head.add(crest);

  // Pods auditifs latéraux
  const podGeometry = new THREE.CylinderGeometry(0.24, 0.24, 0.22, 24);
  const podLeft = new THREE.Mesh(podGeometry, shellMaterial);
  podLeft.rotation.z = Math.PI / 2;
  podLeft.position.set(-0.98, 0.1, 0);
  const podRight = podLeft.clone();
  podRight.position.x = 0.98;
  const podGlowGeometry = new THREE.TorusGeometry(0.24, 0.03, 10, 32);
  const podGlowLeft = new THREE.Mesh(podGlowGeometry, accentMaterial);
  podGlowLeft.rotation.y = Math.PI / 2;
  podGlowLeft.position.set(-1.06, 0.1, 0);
  const podGlowRight = podGlowLeft.clone();
  podGlowRight.position.x = 1.06;
  head.add(podLeft, podRight, podGlowLeft, podGlowRight);

  // ---- Yeux ----
  const eyes = {
    left: buildEye(darkMaterial, accentMaterial, -0.38),
    right: buildEye(darkMaterial, accentMaterial, 0.38),
  };
  head.add(eyes.left.group, eyes.right.group);

  // ---- Sourcils mécaniques ----
  const browGeometry = new THREE.BoxGeometry(0.4, 0.06, 0.1);
  const browMaterial = new THREE.MeshStandardMaterial({ color: 0x2b323d, metalness: 0.9, roughness: 0.35 });
  const browLeft = new THREE.Mesh(browGeometry, browMaterial);
  browLeft.position.set(-0.38, 0.34, 0.78);
  browLeft.rotation.z = 0.1;
  const browRight = new THREE.Mesh(browGeometry, browMaterial);
  browRight.position.set(0.38, 0.34, 0.78);
  browRight.rotation.z = -0.1;
  head.add(browLeft, browRight);

  // ---- Mâchoire (pivot au niveau des oreilles) ----
  const jaw = new THREE.Group();
  jaw.position.set(0, -0.15, 0);
  const chin = new THREE.Mesh(new THREE.SphereGeometry(0.72, 32, 24, Math.PI / 4, Math.PI / 2, Math.PI / 2, Math.PI / 2.2), shellMaterial);
  chin.scale.set(1, 0.55, 0.95);
  chin.position.set(0, -0.32, 0.12);
  jaw.add(chin);

  const mouth = new THREE.Mesh(
    new THREE.BoxGeometry(0.52, 0.1, 0.08),
    new THREE.MeshStandardMaterial({
      color: accentColor,
      emissive: accentColor,
      emissiveIntensity: 1.2,
      metalness: 0.1,
      roughness: 0.4,
    })
  );
  mouth.position.set(0, -0.18, 0.82);
  jaw.add(mouth);
  head.add(jaw);

  neck.add(head);
  root.add(neck);

  return {
    root,
    head,
    neck,
    eyes,
    brows: { left: browLeft, right: browRight },
    jaw,
    mouth,
    crest,
    pods: [podGlowLeft, podGlowRight],
    emissives: [accentMaterial],
  };
}

function buildEye(
  darkMaterial: THREE.MeshStandardMaterial,
  accentMaterial: THREE.MeshStandardMaterial,
  x: number
): EyeRig {
  const group = new THREE.Group();
  group.position.set(x, 0.08, 0.74);

  const socket = new THREE.Mesh(new THREE.SphereGeometry(0.26, 24, 20), darkMaterial);
  group.add(socket);

  const eyeball = new THREE.Group();
  const iris = new THREE.Mesh(new THREE.SphereGeometry(0.15, 24, 20), accentMaterial);
  iris.position.z = 0.12;
  iris.scale.z = 0.55;
  eyeball.add(iris);
  const pupil = new THREE.Mesh(new THREE.SphereGeometry(0.07, 18, 14), new THREE.MeshStandardMaterial({ color: 0x02040a, roughness: 0.2 }));
  pupil.position.z = 0.2;
  pupil.scale.z = 0.4;
  eyeball.add(pupil);
  group.add(eyeball);
  group.userData.eyeball = eyeball;

  // Paupières : calottes sphériques qui se ferment par rotation
  const lidGeometry = new THREE.SphereGeometry(
    0.27,
    24,
    12,
    0,
    Math.PI * 2,
    0,
    Math.PI / 2.4
  );
  const lidMaterial = new THREE.MeshStandardMaterial({ color: 0x232a34, metalness: 0.85, roughness: 0.4 });
  const upperLid = new THREE.Mesh(lidGeometry, lidMaterial);
  upperLid.rotation.x = 0;
  const lowerLid = new THREE.Mesh(lidGeometry, lidMaterial);
  lowerLid.rotation.x = Math.PI;
  group.add(upperLid, lowerLid);

  return { group, iris, upperLid, lowerLid };
}

export type { THREE };
