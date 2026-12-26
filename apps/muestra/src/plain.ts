import { BufferAttribute, BufferGeometry, DataTexture, DoubleSide, FloatType, Mesh, MeshStandardMaterial, RGBAFormat } from 'three';

const SIZE = 128;
/** Cambian con la luz del día o van con imagen en otro sitio: siguen con material propio. */
const OWN = /^(estor|cristal_farola|esfera|luz_noria|vidrio|agua.*|asfalto|losa|granito_claro|tactil|pintura.*|grava|cesped|follaje)$/;

/**
 * Todos los materiales lisos en uno. Color, rugosidad y metal salen de una paleta de una fila, y cada pieza lleva
 * en sus UV la casilla que le toca: se ve igual y se dibuja con una orden en vez de una por material.
 */
export class Plain {
  readonly material: MeshStandardMaterial;
  readonly #slots = new Map<string, number>();
  readonly #color = new Float32Array(SIZE * 4).fill(1);
  readonly #surface = new Float32Array(SIZE * 4).fill(1);
  readonly #done = new WeakSet<BufferGeometry>();

  constructor(materials: Iterable<MeshStandardMaterial>) {
    for (const m of materials) {
      if (OWN.test(m.name) || m.map || m.normalMap || m.transparent || m.alphaTest || m.side !== DoubleSide || !m.vertexColors || m.emissive.getHex()) continue;
      const i = this.#slots.size;
      if (i === SIZE) throw new Error('la paleta de materiales lisos está llena');
      this.#slots.set(m.name, i);
      this.#color.set(m.color.toArray(), i * 4);
      this.#surface.set([1, m.roughness, m.metalness], i * 4);
    }
    const strip = (data: Float32Array<ArrayBuffer>): DataTexture => {
      const texture = new DataTexture(data, SIZE, 1, RGBAFormat, FloatType); // sin filtro: cada casilla, exacta
      texture.needsUpdate = true;
      return texture;
    };
    const surface = strip(this.#surface);
    this.material = new MeshStandardMaterial({ name: 'liso', side: DoubleSide, vertexColors: true, map: strip(this.#color), roughnessMap: surface, metalnessMap: surface, roughness: 1, metalness: 1 });
  }

  /** Pasa la malla al material común si el suyo es liso. Devuelve si lo ha hecho. */
  adopt(mesh: Mesh): boolean {
    const slot = this.#slots.get((mesh.material as MeshStandardMaterial).name);
    const geometry = mesh.geometry as BufferGeometry;
    if (slot === undefined || !geometry.attributes['color']) return false;
    // dos materiales pueden compartir forma: cada uno necesita la suya
    if (this.#done.has(geometry)) mesh.geometry = new BufferGeometry().copy(geometry);
    const own = mesh.geometry as BufferGeometry;
    const uv = new Uint16Array(own.attributes['position']!.count * 2);
    const u = Math.round(((slot + 0.5) / SIZE) * 65535);
    for (let i = 0; i < uv.length; i += 2) uv[i] = u;
    own.setAttribute('uv', new BufferAttribute(uv, 2, true));
    this.#done.add(own);
    mesh.material = this.material;
    return true;
  }
}
