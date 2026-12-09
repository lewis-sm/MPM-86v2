"""Extract files from an ImageDisk (.IMD) CP/M disk.
Usage: imd_extract.py disk.imd outdir [--first-data-track N] [--block 2048] [--dir-entries 128]
Defaults describe the CompuPro MP/M-86 2.1 disks: track 0 is 26x128 single density, tracks 1-76
are 8x1024 sectors, tracks 0-1 reserved, 2K blocks with 16-bit block pointers, physical sector order."""
import sys, os, argparse

def read_imd(path):
    d = open(path, 'rb').read()
    if not d.startswith(b'IMD '):
        sys.exit('%s is not an ImageDisk (.IMD) file. For a plain sector image try tools/cpmdisk.py, or '
                 'tools/victor_extract.py for a Victor 9000 disk.' % path)
    i = d.index(b'\x1a') + 1
    tracks = {}
    while i < len(d):
        mode, cyl, head, nsec, ssz = d[i:i+5]; i += 5
        smap = list(d[i:i+nsec]); i += nsec
        if head & 0x80: i += nsec
        if head & 0x40: i += nsec
        size = 128 << ssz
        for s in smap:
            t = d[i]; i += 1
            if t == 0: continue
            if t in (1, 3, 5, 7):
                tracks[(cyl, s)] = d[i:i+size]; i += size
            else:
                tracks[(cyl, s)] = bytes([d[i]]) * size; i += 1
    return tracks

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('img'); ap.add_argument('out')
    ap.add_argument('--first-data-track', type=int, default=2)
    ap.add_argument('--block', type=int, default=2048)
    ap.add_argument('--dir-entries', type=int, default=128)
    a = ap.parse_args()
    t = read_imd(a.img)
    data = bytearray()
    for trk in range(a.first_data_track, 77):
        for s in range(1, 9):
            data += t.get((trk, s), b'\xe5' * 1024)
    wide = a.block >= 2048   # 16-bit block pointers when more than 255 blocks
    files = {}
    for e in range(a.dir_entries):
        ent = data[e*32:(e+1)*32]
        if ent[0] > 15: continue
        if any(b < 0x20 or b == 0x7f for b in (x & 0x7f for x in ent[1:12])): continue
        name = bytes(b & 0x7f for b in ent[1:9]).decode('ascii', 'replace').strip()
        ext = bytes(b & 0x7f for b in ent[9:12]).decode('ascii', 'replace').strip()
        ex = ent[12] + 32 * ent[14]
        if wide:
            blocks = [ent[16+2*k] | ent[17+2*k] << 8 for k in range(8)]
        else:
            blocks = list(ent[16:32])
        files.setdefault((ent[0], f"{name}.{ext}" if ext else name), []).append((ex, ent[15], blocks))
    os.makedirs(a.out, exist_ok=True)
    for (user, name), exts in sorted(files.items()):
        buf = bytearray()
        for ex, rc, blocks in sorted(exts):
            chunk = bytearray()
            for b in blocks:
                if b: chunk += data[b*a.block:(b+1)*a.block]
            buf += chunk[:rc*128]
        d = os.path.join(a.out, f"u{user}"); os.makedirs(d, exist_ok=True)
        open(os.path.join(d, name), 'wb').write(bytes(buf))
        print(f"u{user} {name:14s} {len(buf)}")
    print(len(files), 'files')
main()
