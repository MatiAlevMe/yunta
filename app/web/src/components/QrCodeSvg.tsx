import { useMemo } from 'react';

/**
 * Generador QR ISO/IEC 18004 (Byte mode, Nivel L, versiones 1–6) en TypeScript puro sin dependencias externas.
 * Soporta hasta 134 bytes (suficiente para códigos Yunta Proof y URLs de Pasaporte compartido).
 */

const GF_EXP = new Uint8Array(512);
const GF_LOG = new Uint8Array(256);
(() => {
  let x = 1;
  for (let i = 0; i < 255; i++) {
    GF_EXP[i] = x;
    GF_LOG[x] = i;
    x <<= 1;
    if (x & 0x100) x ^= 0x11d;
  }
  for (let i = 255; i < 512; i++) GF_EXP[i] = GF_EXP[i - 255];
})();

function gfMul(a: number, b: number): number {
  if (a === 0 || b === 0) return 0;
  return GF_EXP[GF_LOG[a] + GF_LOG[b]];
}

function rsGeneratorPoly(degree: number): Uint8Array {
  let poly = new Uint8Array([1]);
  for (let i = 0; i < degree; i++) {
    const next = new Uint8Array(poly.length + 1);
    const factor = GF_EXP[i];
    for (let j = 0; j < poly.length; j++) {
      next[j] ^= poly[j];
      next[j + 1] ^= gfMul(poly[j], factor);
    }
    poly = next;
  }
  return poly;
}

function rsComputeEcc(data: Uint8Array, eccLen: number): Uint8Array {
  const gen = rsGeneratorPoly(eccLen);
  const rem = new Uint8Array(eccLen);
  for (let i = 0; i < data.length; i++) {
    const factor = data[i] ^ rem[0];
    rem.copyWithin(0, 1);
    rem[eccLen - 1] = 0;
    for (let j = 0; j < eccLen; j++) {
      rem[j] ^= gfMul(gen[j + 1], factor);
    }
  }
  return rem;
}

interface VersionSpec {
  version: number;
  size: number;
  dataCodewords: number;
  eccCodewords: number;
  blocks: number;
  align: number[];
}

// Specs Nivel L (single/dual blocks, versiones 1..6)
const SPECS: VersionSpec[] = [
  { version: 1, size: 21, dataCodewords: 19, eccCodewords: 7, blocks: 1, align: [] },
  { version: 2, size: 25, dataCodewords: 34, eccCodewords: 10, blocks: 1, align: [6, 18] },
  { version: 3, size: 29, dataCodewords: 55, eccCodewords: 15, blocks: 1, align: [6, 22] },
  { version: 4, size: 33, dataCodewords: 80, eccCodewords: 20, blocks: 1, align: [6, 26] },
  { version: 5, size: 37, dataCodewords: 108, eccCodewords: 26, blocks: 1, align: [6, 30] },
  { version: 6, size: 41, dataCodewords: 136, eccCodewords: 18, blocks: 2, align: [6, 34] },
];

function encodeQrMatrix(text: string): boolean[][] | null {
  const bytes = new TextEncoder().encode(text);
  const spec = SPECS.find((s) => bytes.length + 2 <= s.dataCodewords);
  if (!spec) return null;

  // Build bit stream: mode 0100 (byte), 8-bit length, payload, terminator, pad bytes
  const bits: number[] = [];
  const pushBits = (val: number, len: number) => {
    for (let i = len - 1; i >= 0; i--) bits.push((val >> i) & 1);
  };
  pushBits(0b0100, 4);
  pushBits(bytes.length, 8);
  for (const b of bytes) pushBits(b, 8);
  const maxBits = spec.dataCodewords * 8;
  for (let i = 0; i < 4 && bits.length < maxBits; i++) bits.push(0);
  while (bits.length % 8 !== 0) bits.push(0);
  const pads = [0xec, 0x11];
  let padIdx = 0;
  while (bits.length < maxBits) {
    pushBits(pads[padIdx % 2], 8);
    padIdx++;
  }

  const dataBytes = new Uint8Array(spec.dataCodewords);
  for (let i = 0; i < spec.dataCodewords; i++) {
    let val = 0;
    for (let b = 0; b < 8; b++) val = (val << 1) | bits[i * 8 + b];
    dataBytes[i] = val;
  }

  // Interleave blocks + ECC
  const blockSize = spec.dataCodewords / spec.blocks;
  const dataBlocks: Uint8Array[] = [];
  const eccBlocks: Uint8Array[] = [];
  for (let b = 0; b < spec.blocks; b++) {
    const slice = dataBytes.subarray(b * blockSize, (b + 1) * blockSize);
    dataBlocks.push(slice);
    eccBlocks.push(rsComputeEcc(slice, spec.eccCodewords));
  }
  const finalBytes: number[] = [];
  for (let i = 0; i < blockSize; i++) {
    for (let b = 0; b < spec.blocks; b++) finalBytes.push(dataBlocks[b][i]);
  }
  for (let i = 0; i < spec.eccCodewords; i++) {
    for (let b = 0; b < spec.blocks; b++) finalBytes.push(eccBlocks[b][i]);
  }

  const n = spec.size;
  const grid: boolean[][] = Array.from({ length: n }, () => Array(n).fill(false));
  const reserved: boolean[][] = Array.from({ length: n }, () => Array(n).fill(false));

  const setModule = (r: number, c: number, dark: boolean, isFunc = true) => {
    if (r < 0 || r >= n || c < 0 || c >= n) return;
    grid[r][c] = dark;
    if (isFunc) reserved[r][c] = true;
  };

  const drawFinder = (top: number, left: number) => {
    for (let dr = -1; dr <= 7; dr++) {
      for (let dc = -1; dc <= 7; dc++) {
        const r = top + dr;
        const c = left + dc;
        if (r < 0 || r >= n || c < 0 || c >= n) continue;
        const inOuter = dr >= 0 && dr <= 6 && dc >= 0 && dc <= 6;
        const onBorder = dr === 0 || dr === 6 || dc === 0 || dc === 6;
        const inCenter = dr >= 2 && dr <= 4 && dc >= 2 && dc <= 4;
        setModule(r, c, inOuter && (onBorder || inCenter), true);
      }
    }
  };
  drawFinder(0, 0);
  drawFinder(0, n - 7);
  drawFinder(n - 7, 0);

  // Timing patterns
  for (let i = 8; i < n - 8; i++) {
    setModule(6, i, i % 2 === 0, true);
    setModule(i, 6, i % 2 === 0, true);
  }

  // Alignment pattern
  if (spec.align.length > 0) {
    for (const rCenter of spec.align) {
      for (const cCenter of spec.align) {
        if (reserved[rCenter][cCenter]) continue;
        for (let dr = -2; dr <= 2; dr++) {
          for (let dc = -2; dc <= 2; dc++) {
            const dist = Math.max(Math.abs(dr), Math.abs(dc));
            setModule(rCenter + dr, cCenter + dc, dist !== 1, true);
          }
        }
      }
    }
  }

  // Reserve format info + dark module
  for (let i = 0; i < 9; i++) {
    reserved[8][i] = true;
    reserved[i][8] = true;
  }
  for (let i = 0; i < 8; i++) {
    reserved[8][n - 1 - i] = true;
    reserved[n - 1 - i][8] = true;
  }
  setModule(n - 8, 8, true, true);

  // Place data bits with mask 0 ((r + c) % 2 === 0)
  const bitStream: number[] = [];
  for (const byte of finalBytes) {
    for (let b = 7; b >= 0; b--) bitStream.push((byte >> b) & 1);
  }
  let bitIdx = 0;
  let upward = true;
  for (let right = n - 1; right >= 1; right -= 2) {
    if (right === 6) right = 5;
    for (let step = 0; step < n; step++) {
      const r = upward ? n - 1 - step : step;
      for (let j = 0; j < 2; j++) {
        const c = right - j;
        if (reserved[r][c]) continue;
        const bit = bitIdx < bitStream.length ? bitStream[bitIdx++] : 0;
        const masked = (r + c) % 2 === 0 ? bit ^ 1 : bit;
        grid[r][c] = masked === 1;
      }
    }
    upward = !upward;
  }

  // Format info for EC Level L (01) + Mask 0 (000) => BCH+XOR = 0b111011111000100 (0x77c4)
  const formatBits = 0x77c4;
  const fBit = (i: number) => ((formatBits >> i) & 1) === 1;
  for (let i = 0; i <= 5; i++) grid[8][i] = fBit(14 - i);
  grid[8][7] = fBit(8);
  grid[8][8] = fBit(7);
  grid[7][8] = fBit(6);
  for (let i = 0; i <= 5; i++) grid[5 - i][8] = fBit(5 - i);
  for (let i = 0; i < 8; i++) grid[8][n - 1 - i] = fBit(i);
  for (let i = 0; i < 7; i++) grid[n - 1 - i][8] = fBit(14 - i);

  return grid;
}

interface QrCodeSvgProps {
  value: string;
  size?: number;
  label?: string;
}

export function QrCodeSvg({ value, size = 148, label = 'Código QR operacional' }: QrCodeSvgProps) {
  const matrix = useMemo(() => encodeQrMatrix(value), [value]);
  if (!matrix) {
    return (
      <div className="rounded border border-slate-300 bg-slate-50 p-2 text-xs text-slate-600">
        Código demasiado largo para QR compacto: <code className="break-all">{value}</code>
      </div>
    );
  }
  const quiet = 2;
  const total = matrix.length + quiet * 2;
  return (
    <svg
      role="img"
      aria-label={label}
      width={size}
      height={size}
      viewBox={`0 0 ${total} ${total}`}
      className="rounded-lg border border-slate-300 bg-white p-1"
    >
      <rect x={0} y={0} width={total} height={total} fill="#ffffff" />
      {matrix.map((row, r) =>
        row.map((dark, c) =>
          dark ? <rect key={`${r}-${c}`} x={c + quiet} y={r + quiet} width={1} height={1} fill="#0f172a" /> : null,
        ),
      )}
    </svg>
  );
}
