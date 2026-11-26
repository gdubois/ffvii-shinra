/* fixedc - recompute EDC/ECC of every sector of a MODE2/2352 .bin, in place.
**
** EDC/ECC engine derived from UNECM v1.0 (Error Code Modeler),
** Copyright (C) 2002 Neill Corlett, GNU GPL v2+ (docs/gpl.txt alongside
** sources in ecm_tools/). Geometry (EDC over sector[16:2072], P=172B @2076,
** Q=104B @2248, address bytes zeroed for ECC) matches tools/iso_pack.py
** fixup_sector, which is golden-verified byte-for-byte against retail FF7
** sectors (test_iso_pack.py). ~100x faster than the Python `iso_pack edc`.
**
** build:  gcc -O2 -o tools/fixedc tools/fixedc.c
** usage:  tools/fixedc image.bin [image2.bin ...]
*/
#include <stdio.h>
#include <string.h>

static unsigned char ecc_f_lut[256], ecc_b_lut[256];
static unsigned edc_lut[256];

static void eccedc_init(void) {
  unsigned i, j, edc;
  for (i = 0; i < 256; i++) {
    j = (i << 1) ^ (i & 0x80 ? 0x11D : 0);
    ecc_f_lut[i] = j;
    ecc_b_lut[i ^ j] = i;
    edc = i;
    for (j = 0; j < 8; j++) edc = (edc >> 1) ^ (edc & 1 ? 0xD8018001 : 0);
    edc_lut[i] = edc;
  }
}

static void ecc_computeblock(unsigned char *src, unsigned major_count,
                             unsigned minor_count, unsigned major_mult,
                             unsigned minor_inc, unsigned char *dest) {
  unsigned size = major_count * minor_count, major, minor;
  for (major = 0; major < major_count; major++) {
    unsigned index = (major >> 1) * major_mult + (major & 1);
    unsigned char a = 0, b = 0;
    for (minor = 0; minor < minor_count; minor++) {
      unsigned char temp = src[index];
      index += minor_inc;
      if (index >= size) index -= size;
      a ^= temp;
      b ^= temp;
      a = ecc_f_lut[a];
    }
    a = ecc_b_lut[ecc_f_lut[a] ^ b];
    dest[major] = a;
    dest[major + major_count] = a ^ b;
  }
}

static void fixup(unsigned char *sector) {
  unsigned i, edc = 0;
  unsigned char addr[4];
  /* EDC first: the P block samples the EDC field itself. */
  for (i = 16; i < 0x818; i++)
    edc = (edc >> 8) ^ edc_lut[(edc ^ sector[i]) & 0xFF];
  sector[0x818] = edc;       sector[0x819] = edc >> 8;
  sector[0x81A] = edc >> 16; sector[0x81B] = edc >> 24;
  for (i = 0; i < 4; i++) addr[i] = sector[12 + i];
  memset(sector + 12, 0, 4); /* address excluded from ECC, like the masters */
  ecc_computeblock(sector + 0xC, 86, 24, 2, 86, sector + 0x81C);
  ecc_computeblock(sector + 0xC, 52, 43, 86, 88, sector + 0x8C8); /* Q samples P */
  memcpy(sector + 12, addr, 4);
}

int main(int argc, char **argv) {
  eccedc_init();
  while (--argc) {
    FILE *f = fopen(*++argv, "r+b");
    unsigned char sector[2352];
    unsigned long n = 0, fixed = 0;
    if (!f) { fprintf(stderr, "fixedc: cannot open %s\n", *argv); return 1; }
    while (fread(sector, 1, 2352, f) == 2352) {
      if (sector[18] & 0x40) { n++; continue; } /* form2/XA: live payload at 2072+ */
      unsigned char orig[280];
      memcpy(orig, sector + 2072, 280);
      fixup(sector);
      if (memcmp(orig, sector + 2072, 280)) {
        fseek(f, -2352L, SEEK_CUR);
        fwrite(sector, 1, 2352, f);
        fixed++;
      }
      n++;
    }
    fclose(f);
    printf("%s: %lu/%lu sectors fixed\n", *argv, fixed, n);
  }
  return 0;
}
